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
//   HARNESS CHASE_CASES <n> MISMATCHES <m>  the same for the chase look in both palettes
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

    private static String roundRect(float l, float t, float r, float b, float radius, String style) {
        return "roundrect " + l + " " + t + " " + r + " " + b + " " + radius + " " + radius + " | " + style;
    }

    // The chase look's drawing rule per kind (sizes in px from the primitive): BACKGROUND a filled rectangle between
    // its two points; PATH a filled closed path through its points; LANE_POINT and ACTED_ON_BAR a line of its width
    // with round caps; ACTED_ON_BAR_OUTSIDE_RANGE dashed as in the other looks; OBJECT a filled rounded rectangle
    // between its corners (radius 0.3 x its size), then its upper band in its accent colour (0.78 x its size to
    // either side, from 0.08 to 0.32 of its height, radius 0.15 x its size), then its number to its right;
    // OBJECT_OUTSIDE_RANGE the same rounded rectangle open (stroke a quarter of its size, at least 1.5 px), then the
    // number; OWN_VEHICLE a body (from 0.42 of its height down, radius 0.2 of its height) and a cabin (0.74 x its
    // size to either side, down to 0.62 of its height, radius 0.22 of its height) in its colour and a window (0.6 x
    // its size to either side, from 0.09 to 0.40 of its height, radius 0.12 of its height) in its accent colour;
    // ACTED_ON_LABEL a filled pill between its corners, then its text centred at its anchor in its accent colour.
    static List<String> expectedChaseCalls(DrawList list) {
        final List<String> out = new ArrayList<>();
        for (Primitive primitive : list.primitives()) {
            final float size = (float) primitive.size();
            final int color = primitive.color();
            switch (primitive.kind()) {
                case BACKGROUND:
                    out.add("rect " + (float) primitive.x(0) + " " + (float) primitive.y(0) + " "
                            + (float) primitive.x(1) + " " + (float) primitive.y(1) + " | " + fill(color));
                    break;
                case PATH: {
                    final StringBuilder ops = new StringBuilder("M " + (float) primitive.x(0) + " "
                            + (float) primitive.y(0));
                    for (int i = 1; i < primitive.pointCount(); i++) {
                        ops.append(" L ").append((float) primitive.x(i)).append(' ').append((float) primitive.y(i));
                    }
                    out.add("path " + ops + " Z | " + fill(color));
                    break;
                }
                case LANE_POINT:
                case ACTED_ON_BAR:
                    out.add(line((float) primitive.x(0), (float) primitive.y(0), (float) primitive.x(1),
                            (float) primitive.y(1), color, size) + " cap=ROUND");
                    break;
                case ACTED_ON_BAR_OUTSIDE_RANGE: {
                    final float x = (float) primitive.x(0);
                    final float y = (float) primitive.y(0);
                    final float x1 = (float) primitive.x(1);
                    final float y1 = (float) primitive.y(1);
                    final float length = (float) Math.hypot(x1 - x, y1 - y);
                    final float period = (DASH_LENGTH + DASH_GAP) * size;
                    for (int i = 0; i * period < length; i++) {
                        final float from = i * period / length;
                        final float to = Math.min(i * period + DASH_LENGTH * size, length) / length;
                        out.add(line(x + from * (x1 - x), y + from * (y1 - y), x + to * (x1 - x), y + to * (y1 - y),
                                color, size));
                    }
                    break;
                }
                case OBJECT:
                case OBJECT_OUTSIDE_RANGE: {
                    final float x = (float) primitive.x(0);
                    final float y = (float) primitive.y(0);
                    final float left = (float) primitive.x(1);
                    final float top = (float) primitive.y(1);
                    final float right = (float) primitive.x(2);
                    final float bottom = (float) primitive.y(2);
                    final float corner = 0.3f * size;
                    if (primitive.kind() == PrimitiveKind.OBJECT) {
                        out.add(roundRect(left, top, right, bottom, corner, fill(color)));
                        final float height = bottom - top;
                        out.add(roundRect(x - 0.78f * size, top + 0.08f * height, x + 0.78f * size,
                                top + 0.32f * height, 0.15f * size, fill(primitive.accent())));
                    } else {
                        out.add(roundRect(left, top, right, bottom, corner, stroke(color, Math.max(1.5f, size / 4f))));
                    }
                    if (!primitive.text().isEmpty()) {
                        final float textSize = Math.max(11f, 1.1f * size);
                        out.add(text(primitive.text(), right + 0.25f * size + 2f, y + 0.35f * textSize, color,
                                textSize, "LEFT"));
                    }
                    break;
                }
                case OWN_VEHICLE: {
                    final float x = (float) primitive.x(0);
                    final float left = (float) primitive.x(1);
                    final float top = (float) primitive.y(1);
                    final float right = (float) primitive.x(2);
                    final float bottom = (float) primitive.y(2);
                    final float height = bottom - top;
                    out.add(roundRect(left, top + 0.42f * height, right, bottom, 0.2f * height, fill(color)));
                    out.add(roundRect(x - 0.74f * size, top, x + 0.74f * size, top + 0.62f * height,
                            0.22f * height, fill(color)));
                    out.add(roundRect(x - 0.6f * size, top + 0.09f * height, x + 0.6f * size, top + 0.40f * height,
                            0.12f * height, fill(primitive.accent())));
                    break;
                }
                case ACTED_ON_LABEL: {
                    final float top = (float) primitive.y(1);
                    final float bottom = (float) primitive.y(2);
                    out.add(roundRect((float) primitive.x(1), top, (float) primitive.x(2), bottom, (bottom - top) / 2f,
                            fill(color)));
                    out.add(text(primitive.text(), (float) primitive.x(0), (float) primitive.y(0), primitive.accent(),
                            size, "CENTER"));
                    break;
                }
                default:
                    throw new IllegalStateException("no chase drawing rule for " + primitive.kind());
            }
        }
        return out;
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
                            palette, size[0], size[1]));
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
