// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The view harness of tests/test_scene_app_jvm.py: SceneView against the recording stand-ins, no Android. For
// each look, two sizes of the scene area and three scenes it builds the calls that the draw list asks for, by the
// drawing rule of each kind below, and compares them with the calls that SceneView.onDraw makes. It prints what
// the pytest asserts:
//   HARNESS CASES <n> MISMATCHES <m>        the cases whose calls differ from the draw list's
//   HARNESS CALLS <n>                       the draw calls of all cases
//   HARNESS DRAWN_BEFORE_SHOW <n>           draw calls of an onDraw before the first showScene, all cases
//   HARNESS SHOW <calls>                    what showScene does to the view
//   HARNESS BACKGROUND <calls>              what the constructor does to the view
//   HARNESS OUTSIDE_BARS <n>                the outside-range bars of all cases' draw lists
//   HARNESS DASHES <n>                      the dashes those bars ask for, all cases
//   HARNESS NULL_LOOK <refused|accepted>    what the constructor does with a null look
//   HARNESS CHASE_CASES <n> MISMATCHES <m>  the chase look in both palettes: the view's calls against the paint
//                                           operations of ChasePainter, one call per operation
//   HARNESS CHASE_CALLS <n>, CHASE_DRAWN_BEFORE_SHOW <n>, CHASE_BACKGROUND_<palette> <calls>
//   HARNESS CHASE_WITHOUT_PALETTE <refused|accepted>  the chase look without a palette, by either constructor
//
// The drawing rule per kind (sizes in px from the primitive): LANE_POINT a filled circle of its size; PATH one
// stroked path through its points in order, of its width; OBJECT a filled mark of its size, a circle for level 1,
// a diamond for level 2 and a triangle for any other level, then its number to its right; OBJECT_OUTSIDE_RANGE an
// open circle (stroke a third of its size), then the number for a level other than 1 and 2; ACTED_ON_BAR and
// SCALE_TICK a line of its width; ACTED_ON_BAR_OUTSIDE_RANGE a dashed line of its width, one line per dash, the
// dashes 3 widths long with gaps of 2 widths from its first point on, the last dash cut at its last point;
// ACTED_ON_LABEL and SCALE_LABEL a centred text of its size.
package org.de4sdv.hmidisplay.scene;

import android.content.Context;
import android.graphics.Canvas;
import de4sdv.teststubs.Calls;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

public final class SceneViewHarness {

    private static final float TRIANGLE_HALF_WIDTH = 0.8660254f;
    private static final float DASH_LENGTH = 3f;
    private static final float DASH_GAP = 2f;

    private static int outsideBars;
    private static int dashes;

    private SceneViewHarness() {}

    private static ScenePoint p(double ahead, double left) {
        return new ScenePoint(ahead, left);
    }

    private static List<DisplayScene> scenes() {
        final List<ScenePoint> lanes = Arrays.asList(p(10, 1.75), p(60, 1.75), p(150, 1.75), p(10, -1.75),
                p(60, -1.75), p(150, -1.75), p(3, 1.75));
        final List<ScenePoint> path = Arrays.asList(p(2, 0), p(20, 0.1), p(60, -0.3), p(100, 0.2));
        final List<SceneObject> objects = Arrays.asList(new SceneObject(p(18.4, 0.2), 1),
                new SceneObject(p(35.0, 3.5), 2), new SceneObject(p(60.0, -7.0), 3));
        final List<SceneObject> outside = Arrays.asList(new SceneObject(p(-1.0, 0.0), 1),
                new SceneObject(p(170.0, 2.0), 2), new SceneObject(p(50.0, 30.0), 4), new SceneObject(p(3.0, 0.0), 2));
        return Arrays.asList(
                new DisplayScene(100.0, lanes, path, objects, 18.4, -2.6),
                new DisplayScene(100.1, lanes, path, outside, 3.0, 1.3),
                new DisplayScene(100.2, lanes, Collections.<ScenePoint>emptyList(),
                        Collections.<SceneObject>emptyList(), null, null));
    }

    private static String fill(int color) {
        return String.format("c=%08x FILL", color);
    }

    private static String stroke(int color, float width) {
        return String.format("c=%08x STROKE w=", color) + width;
    }

    private static String text(String text, float x, float y, int color, float size, String align) {
        return "text '" + text + "' " + x + " " + y + " | " + fill(color) + " size=" + size + " " + align;
    }

    private static void number(List<String> out, Primitive mark, float x, float y, float r) {
        if (!mark.text().isEmpty()) {
            out.add(text(mark.text(), x + 1.5f * r, y + 0.7f * r, mark.color(), 2f * r, "LEFT"));
        }
    }

    private static String line(float x0, float y0, float x1, float y1, int color, float width) {
        return "line " + x0 + " " + y0 + " " + x1 + " " + y1 + " | " + String.format("c=%08x w=", color) + width;
    }

    /** The stand-in's text width (Paint.measureText of the stubs): 0.6 x the text size per character, in float. */
    static final ChasePainter.TextWidth STUB_WIDTH = (text, size, bold) -> (double) (0.6f * (float) size
            * text.length());

    // The chase look's rule: ChasePainter turns the draw list into paint operations, and the view makes exactly one
    // platform call per operation. The calls built here from the operations' fields, in this harness's own words:
    // FILL and STROKE a drawPath of the operation's path with its colour, its stroke width, round cap and join, its
    // linear or radial gradient and its blur; TEXT a drawText at its baseline, left-aligned, bold or not; CLIP a save
    // and a clipPath; RESTORE a restore.
    static List<String> expectedChaseCalls(DrawList list, ChasePalette palette, int width, int height) {
        final List<String> out = new ArrayList<>();
        for (PaintOp op : ChasePainter.ops(list, palette, width, height, STUB_WIDTH)) {
            switch (op.type()) {
                case FILL:
                case STROKE: {
                    final StringBuilder call = new StringBuilder("path ").append(pathOps(op)).append(" | ")
                            .append(String.format("c=%08x %s", op.color(), op.type() == PaintOp.Type.FILL ? "FILL"
                                    : "STROKE"));
                    if (op.type() == PaintOp.Type.STROKE) {
                        call.append(" w=").append((float) op.strokeWidth());
                        call.append(op.roundCap() ? " cap=ROUND" : "").append(op.roundJoin() ? " join=ROUND" : "");
                    }
                    if (op.shade() != PaintOp.Shade.NONE) {
                        final double[] g = op.shadeGeometry();
                        call.append(" shader=").append(op.shade() == PaintOp.Shade.LINEAR ? "linear " + (float) g[0]
                                + " " + (float) g[1] + " " + (float) g[2] + " " + (float) g[3]
                                : "radial " + (float) g[0] + " " + (float) g[1] + " " + (float) g[2]);
                        call.append(" [");
                        for (int i = 0; i < op.shadeColors().length; i++) {
                            call.append(i == 0 ? "" : " ").append(String.format("%08x", op.shadeColors()[i]));
                        }
                        call.append("] [");
                        for (int i = 0; i < op.shadeStops().length; i++) {
                            call.append(i == 0 ? "" : " ").append((float) op.shadeStops()[i]);
                        }
                        call.append("] CLAMP");
                    }
                    if (op.blurSigma() > 0) {
                        call.append(" mask=blur ").append(op.blurRadiusPx()).append(" NORMAL");
                    }
                    out.add(call.toString());
                    break;
                }
                case TEXT:
                    out.add("text '" + op.text() + "' " + (float) op.x() + " " + (float) op.y() + " | "
                            + String.format("c=%08x FILL size=", op.color()) + (float) op.textSize() + " LEFT"
                            + (op.bold() ? " font=DejaVuSans-Bold.ttf" : " font=DejaVuSans.ttf"));
                    break;
                case CLIP:
                    out.add("save");
                    out.add("clip " + pathOps(op));
                    break;
                default:
                    out.add("restore");
            }
        }
        return out;
    }

    // An operation's path as the stand-in Path records it.
    private static String pathOps(PaintOp op) {
        final StringBuilder ops = new StringBuilder();
        op.replay(new PaintOp.PathSink() {
            private void start(String code) {
                ops.append(ops.length() == 0 ? "" : " ").append(code);
            }

            @Override
            public void moveTo(double x, double y) {
                start("M " + (float) x + " " + (float) y);
            }

            @Override
            public void lineTo(double x, double y) {
                ops.append(" L ").append((float) x).append(' ').append((float) y);
            }

            @Override
            public void quadTo(double x1, double y1, double x, double y) {
                ops.append(" Q ").append((float) x1).append(' ').append((float) y1).append(' ').append((float) x)
                        .append(' ').append((float) y);
            }

            @Override
            public void cubicTo(double x1, double y1, double x2, double y2, double x, double y) {
                ops.append(" C ").append((float) x1).append(' ').append((float) y1).append(' ').append((float) x2)
                        .append(' ').append((float) y2).append(' ').append((float) x).append(' ').append((float) y);
            }

            @Override
            public void oval(double left, double top, double right, double bottom) {
                start("O " + (float) left + " " + (float) top + " " + (float) right + " " + (float) bottom + " CW");
            }

            @Override
            public void roundRect(double left, double top, double right, double bottom, double radius) {
                start("R " + (float) left + " " + (float) top + " " + (float) right + " " + (float) bottom + " "
                        + (float) radius + " " + (float) radius + " CW");
            }

            @Override
            public void close() {
                ops.append(" Z");
            }
        });
        return ops.toString();
    }

    static List<String> expectedCalls(DrawList list) {
        final List<String> out = new ArrayList<>();
        for (Primitive primitive : list.primitives()) {
            final float x = (float) primitive.x(0);
            final float y = (float) primitive.y(0);
            final float size = (float) primitive.size();
            final int color = primitive.color();
            switch (primitive.kind()) {
                case LANE_POINT:
                    out.add("circle " + x + " " + y + " " + size + " | " + fill(color));
                    break;
                case PATH: {
                    final StringBuilder ops = new StringBuilder("M " + x + " " + y);
                    for (int i = 1; i < primitive.pointCount(); i++) {
                        ops.append(" L ").append((float) primitive.x(i)).append(' ').append((float) primitive.y(i));
                    }
                    out.add("path " + ops + " | " + stroke(color, size));
                    break;
                }
                case OBJECT:
                    if (primitive.level() == 1) {
                        out.add("circle " + x + " " + y + " " + size + " | " + fill(color));
                    } else if (primitive.level() == 2) {
                        out.add("path M " + x + " " + (y - size) + " L " + (x + size) + " " + y + " L " + x + " "
                                + (y + size) + " L " + (x - size) + " " + y + " Z | " + fill(color));
                    } else {
                        final float half = TRIANGLE_HALF_WIDTH * size;
                        out.add("path M " + x + " " + (y - size) + " L " + (x + half) + " " + (y + 0.5f * size)
                                + " L " + (x - half) + " " + (y + 0.5f * size) + " Z | " + fill(color));
                    }
                    number(out, primitive, x, y, size);
                    break;
                case OBJECT_OUTSIDE_RANGE:
                    out.add("circle " + x + " " + y + " " + size + " | " + stroke(color, size / 3f));
                    number(out, primitive, x, y, size);
                    break;
                case ACTED_ON_BAR:
                case SCALE_TICK:
                    out.add("line " + x + " " + y + " " + (float) primitive.x(1) + " " + (float) primitive.y(1)
                            + " | " + String.format("c=%08x w=", color) + size);
                    break;
                case ACTED_ON_BAR_OUTSIDE_RANGE: {
                    outsideBars++;
                    final float x1 = (float) primitive.x(1);
                    final float y1 = (float) primitive.y(1);
                    final float length = (float) Math.hypot(x1 - x, y1 - y);
                    final float period = (DASH_LENGTH + DASH_GAP) * size;
                    for (int i = 0; i * period < length; i++) {
                        final float from = i * period / length;
                        final float to = Math.min(i * period + DASH_LENGTH * size, length) / length;
                        out.add(line(x + from * (x1 - x), y + from * (y1 - y), x + to * (x1 - x), y + to * (y1 - y),
                                color, size));
                        dashes++;
                    }
                    break;
                }
                case ACTED_ON_LABEL:
                case SCALE_LABEL:
                    out.add(text(primitive.text(), x, y, color, size, "CENTER"));
                    break;
                default:
                    throw new IllegalStateException("no drawing rule for " + primitive.kind());
            }
        }
        return out;
    }

    public static void main(String[] args) {
        final Context context = new Context() {};
        final int[][] sizes = {{800, 720}, {800, 480}};
        int cases = 0;
        int mismatches = 0;
        int calls = 0;
        int drawnBeforeShow = 0;
        List<String> show = null;
        List<String> background = null;
        for (SceneLook look : new SceneLook[] {SceneLook.PLAN, SceneLook.ROAD, SceneLook.STRIP}) {
            for (int[] size : sizes) {
                int index = 0;
                for (DisplayScene scene : scenes()) {
                    Calls.clear();
                    final SceneView view = new SceneView(context, look);
                    background = Calls.snapshot();
                    view.layout(0, 0, size[0], size[1]);
                    Calls.clear();
                    view.onDraw(new Canvas());
                    drawnBeforeShow += Calls.snapshot().size();
                    Calls.clear();
                    view.showScene(scene);
                    show = Calls.snapshot();
                    Calls.clear();
                    view.onDraw(new Canvas());
                    final List<String> actual = Calls.snapshot();
                    final List<String> expected = expectedCalls(SceneLayout.layout(scene, look, size[0], size[1]));
                    cases++;
                    calls += actual.size();
                    if (!actual.equals(expected)) {
                        mismatches++;
                        System.out.println("HARNESS MISMATCH " + look + " " + size[0] + "x" + size[1] + " scene "
                                + index + ": expected " + expected.size() + " calls, got " + actual.size());
                        for (int i = 0; i < Math.max(actual.size(), expected.size()); i++) {
                            final String e = i < expected.size() ? expected.get(i) : "(none)";
                            final String a = i < actual.size() ? actual.get(i) : "(none)";
                            if (!e.equals(a)) {
                                System.out.println("HARNESS   first difference at " + i + ": expected " + e
                                        + " got " + a);
                                break;
                            }
                        }
                    }
                    index++;
                }
            }
        }
        System.out.println("HARNESS CASES " + cases + " MISMATCHES " + mismatches);
        System.out.println("HARNESS CALLS " + calls);
        System.out.println("HARNESS DRAWN_BEFORE_SHOW " + drawnBeforeShow);
        System.out.println("HARNESS SHOW " + show);
        System.out.println("HARNESS BACKGROUND " + background);
        System.out.println("HARNESS OUTSIDE_BARS " + outsideBars);
        System.out.println("HARNESS DASHES " + dashes);
        String nullLook = "accepted";
        try {
            new SceneView(context, null);
        } catch (IllegalArgumentException expected) {
            nullLook = "refused";
        }
        System.out.println("HARNESS NULL_LOOK " + nullLook);
        chase(context, sizes);
    }

    // The chase look in both palettes, at both sizes, for the three scenes.
    private static void chase(Context context, int[][] sizes) {
        int cases = 0;
        int mismatches = 0;
        int calls = 0;
        int drawnBeforeShow = 0;
        for (ChasePalette palette : ChasePalette.values()) {
            List<String> background = null;
            for (int[] size : sizes) {
                int index = 0;
                for (DisplayScene scene : scenes()) {
                    Calls.clear();
                    final SceneView view = new SceneView(context, SceneLook.CHASE, palette);
                    background = Calls.snapshot();
                    view.layout(0, 0, size[0], size[1]);
                    Calls.clear();
                    view.onDraw(new Canvas());
                    drawnBeforeShow += Calls.snapshot().size();
                    view.showScene(scene);
                    Calls.clear();
                    view.onDraw(new Canvas());
                    final List<String> actual = Calls.snapshot();
                    final List<String> expected = expectedChaseCalls(SceneLayout.layout(scene, SceneLook.CHASE,
                            palette, size[0], size[1]), palette, size[0], size[1]);
                    cases++;
                    calls += actual.size();
                    if (!actual.equals(expected)) {
                        mismatches++;
                        System.out.println("HARNESS MISMATCH CHASE " + palette + " " + size[0] + "x" + size[1]
                                + " scene " + index + ": expected " + expected.size() + " calls, got " + actual.size());
                        for (int i = 0; i < Math.max(actual.size(), expected.size()); i++) {
                            final String e = i < expected.size() ? expected.get(i) : "(none)";
                            final String a = i < actual.size() ? actual.get(i) : "(none)";
                            if (!e.equals(a)) {
                                System.out.println("HARNESS   first difference at " + i + ": expected " + e
                                        + " got " + a);
                                break;
                            }
                        }
                    }
                    index++;
                }
            }
            System.out.println("HARNESS CHASE_BACKGROUND_" + palette + " " + background);
        }
        System.out.println("HARNESS CHASE_CASES " + cases + " MISMATCHES " + mismatches);
        System.out.println("HARNESS CHASE_CALLS " + calls);
        System.out.println("HARNESS CHASE_DRAWN_BEFORE_SHOW " + drawnBeforeShow);
        String withoutPalette = "refused";
        try {
            new SceneView(context, SceneLook.CHASE);
            withoutPalette = "accepted";
        } catch (IllegalArgumentException expected) {
            // refused
        }
        try {
            new SceneView(context, SceneLook.CHASE, null);
            withoutPalette = "accepted";
        } catch (IllegalArgumentException expected) {
            // refused
        }
        System.out.println("HARNESS CHASE_WITHOUT_PALETTE " + withoutPalette);
    }
}
