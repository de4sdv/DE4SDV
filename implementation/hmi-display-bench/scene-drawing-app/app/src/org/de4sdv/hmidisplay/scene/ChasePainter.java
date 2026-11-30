// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The paint operations of the chase look: ChaseLayout's draw list turned into the drawing of the lead's chase2
// mockups (render.js, renderChase2), operation by operation, so that SceneView only hands them on. Ported from
// render.js: the sky and ground gradients; the ticks' faded lines and labels; ribbon() for the lane (variant road's
// arguments) and the path, with the fade-in at the near end; car() for every car and the own car, with its shadow,
// the ring of the acted-on car, its body, flank shading, glass, roof, light bar and bumper; the bar's glow; pill();
// and the vignette. A canvas shadow (shadowBlur B) becomes a blurred copy drawn first, with sigma B / 2, and a canvas
// blur filter (blur(N px)) a blur of sigma N; fonts, line widths and blurs given in px scale with s = H / 720. The
// text widths come from the platform through TextWidth. Android-free.
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.List;

public final class ChasePainter {

    /** The width in px of a text in the view's font, bold or not, at a size in px. */
    public interface TextWidth {
        double width(String text, double size, boolean bold);
    }

    /** render.js: the ring's fill, rgba(59,139,255,0.12), in both palettes. */
    static final int RING_FILL = 0x1F3B8BFF;
    /** render.js: the flank shading, rgba(0,0,0,0.28), the bumper, rgba(0,0,0,0.25), the pill's shadow, 0.35. */
    static final int FLANK = 0x47000000;
    static final int BUMPER = 0x40000000;
    static final int PILL_SHADOW = 0x59000000;
    /** The offset of the middle of a text's em box below which its baseline lies, as a share of its size. */
    static final double MIDDLE_TO_BASELINE = 0.35;
    /** Clearance in px at H = 720 between the distance pill and any drawn car box, and from the area edges. */
    static final double PILL_GAP = 4.0;
    static final double PILL_EDGE = 8.0;
    private static final double PILL_EPS = 1e-9;

    private ChasePainter() {}

    public static List<PaintOp> ops(DrawList list, ChasePalette palette, int widthPx, int heightPx,
            TextWidth measure) {
        final double s = heightPx / 720.0;
        final List<double[]> carBoxes = collectCarBoxes(list);
        final List<PaintOp> out = new ArrayList<>();
        for (Primitive p : list.primitives()) {
            switch (p.kind()) {
                case BACKGROUND:
                    background(out, p, palette, widthPx, heightPx);
                    break;
                case SCALE_TICK:
                    out.add(PaintOp.of(PaintOp.Type.STROKE, "tick").moveTo(p.x(0), p.y(0)).lineTo(p.x(1), p.y(1))
                            .stroke(p.size(), false, false).linear(p.x(0), 0.0, p.x(1), 0.0, new int[] {
                                ChaseLayout.withAlpha(p.color(), 0.0), p.color(), ChaseLayout.withAlpha(p.color(),
                                0.0)}, new double[] {0.0, 0.5, 1.0}).build());
                    break;
                case SCALE_LABEL:
                    out.add(PaintOp.of(PaintOp.Type.TEXT, "tick-label").color(p.color()).text(p.text(), p.x(0),
                            p.y(0) + MIDDLE_TO_BASELINE * p.size(), p.size(), false).build());
                    break;
                case LANE_POINT: {
                    final double r = p.size();
                    out.add(PaintOp.of(PaintOp.Type.FILL, "lane-point")
                            .oval(p.x(0), p.y(0), r, r * 0.55)
                            .color(p.color())
                            .build());
                    break;
                }
                case LANE: {
                    final int road = p.color();
                    ribbon(out, "lane", p, ChaseLayout.withAlpha(mix(road, palette.fog(), 0.85), 0.0),
                            ChaseLayout.withAlpha(road, 0.55), ChaseLayout.withAlpha(p.accent(), 0.95));
                    break;
                }
                case PATH:
                    ribbon(out, "path", p, ChaseLayout.withAlpha(p.color(), 0.06),
                            ChaseLayout.withAlpha(p.color(), palette.pathAlpha()),
                            ChaseLayout.withAlpha(p.accent(), 0.75));
                    break;
                case OBJECT:
                case OBJECT_OUTSIDE_RANGE:
                case OWN_VEHICLE:
                    car(out, p, palette, s);
                    break;
                case ACTED_ON_BAR:
                    out.add(PaintOp.of(PaintOp.Type.STROKE, "bar-glow").moveTo(p.x(0), p.y(0)).lineTo(p.x(1), p.y(1))
                            .stroke(p.size(), true, false).color(p.color()).blur(7.0 * s).build());
                    out.add(PaintOp.of(PaintOp.Type.STROKE, "bar").moveTo(p.x(0), p.y(0)).lineTo(p.x(1), p.y(1))
                            .stroke(p.size(), true, false).color(p.color()).build());
                    break;
                case ACTED_ON_LABEL:
                    pill(out, p, widthPx, heightPx, measure, carBoxes);
                    break;
                case VIGNETTE: {
                    final int outer = p.color();
                    out.add(PaintOp.of(PaintOp.Type.FILL, "vignette").moveTo(0, 0).lineTo(widthPx, 0)
                            .lineTo(widthPx, heightPx).lineTo(0, heightPx).close().radial(p.x(0), p.y(0), p.size(),
                                    new int[] {outer & 0x00FFFFFF, outer}, new double[] {p.aux(0) / p.size(), 1.0})
                            .build());
                    break;
                }
                default:
                    throw new IllegalArgumentException("no chase painting for " + p.kind());
            }
        }
        return out;
    }

    // The sky from the top to the horizon (when the horizon lies inside the area), the ground from the horizon down.
    private static void background(List<PaintOp> out, Primitive p, ChasePalette palette, int w, int h) {
        final double horizon = p.y(2);
        if (horizon > 0.0) {
            final double bottom = Math.ceil(horizon) + 1.0;
            out.add(PaintOp.of(PaintOp.Type.FILL, "sky").moveTo(0, 0).lineTo(w, 0).lineTo(w, bottom)
                    .lineTo(0, bottom).close().linear(0.0, 0.0, 0.0, horizon, new int[] {palette.skyTop(),
                        palette.horizon()}, new double[] {0.0, 1.0}).build());
        }
        out.add(PaintOp.of(PaintOp.Type.FILL, "ground").moveTo(0, horizon).lineTo(w, horizon).lineTo(w, h)
                .lineTo(0, h).close().linear(0.0, horizon, 0.0, h, new int[] {palette.horizon(), palette.groundMid(),
                    palette.groundNear()}, new double[] {0.0, 0.35, 1.0}).build());
    }

    // render.js ribbon(): the fill between the two sides with the fade-in at the near end, then each side's line.
    private static void ribbon(List<PaintOp> out, String name, Primitive p, int fillTop, int fillBottom, int edge) {
        final int n = p.pointCount() / 4;
        final double near = p.aux(0);
        final double far = p.aux(1);
        final PaintOp.Builder fill = PaintOp.of(PaintOp.Type.FILL, name + "-fill").moveTo(p.x(0), p.y(0));
        for (int i = 1; i < 2 * n; i++) {
            fill.lineTo(p.x(i), p.y(i));
        }
        final double nearStop = Math.min(p.aux(2), 0.5);
        final int fillMid = ChaseLayout.withAlpha(fillBottom, ((fillBottom >>> 24) / 255.0) * 0.6);
        out.add(fill.close().linear(0.0, near, 0.0, far, new int[] {ChaseLayout.withAlpha(fillBottom, 0.0),
            fillBottom, fillMid, ChaseLayout.withAlpha(fillTop, 0.0)}, new double[] {0.0, nearStop, 0.72, 1.0})
                .build());
        for (int side = 0; side < 2; side++) {
            final int first = 2 * n + side * n;
            final PaintOp.Builder line = PaintOp.of(PaintOp.Type.STROKE, name + "-line").moveTo(p.x(first),
                    p.y(first));
            for (int i = 1; i < n; i++) {
                line.lineTo(p.x(first + i), p.y(first + i));
            }
            out.add(line.stroke(p.size(), false, true).linear(0.0, near, 0.0, far, new int[] {
                ChaseLayout.withAlpha(edge, 0.0), edge, ChaseLayout.withAlpha(edge, 0.55),
                ChaseLayout.withAlpha(edge, 0.0)}, new double[] {0.0, 0.15, 0.75, 1.0}).build());
        }
    }

    // render.js car(): a car of nominal size seen from behind, in the box of the primitive.
    private static void car(List<PaintOp> out, Primitive p, ChasePalette palette, double s) {
        final boolean ego = p.kind() == PrimitiveKind.OWN_VEHICLE;
        final double cx = p.x(0);
        final double yb = p.y(0);
        final double w = p.size();
        final double yt = p.y(1);
        final double h = yb - yt;
        if (w < 2.0 || h < 2.0) {
            return;
        }
        final double t = ego ? 0.0 : p.aux(0);
        final int base = p.color();
        final int glass = ego ? palette.egoGlass() : palette.glass();
        final int fog = palette.fog();
        final Box b = new Box(cx, yt, w, h);
        out.add(PaintOp.of(PaintOp.Type.FILL, "car-shadow").oval(cx, b.y(0.93), w * 0.62, h * 0.16 + w * 0.06)
                .color(palette.shadow()).blur(Math.max(1.5, w * 0.06)).build());
        if (p.kind() == PrimitiveKind.OBJECT_OUTSIDE_RANGE) {
            out.add(body(PaintOp.of(PaintOp.Type.STROKE, "car-outline"), b).stroke(Math.max(1.5 * s, w * 0.04),
                    false, true).color(tone(base, fog, t, 1.0, 0.0)).build());
            return;
        }
        if (p.auxCount() > 1 && p.aux(1) == 1.0) {
            final double rx = w * 0.78;
            final double ry = h * 0.2 + w * 0.08;
            final double width = Math.max(2.0 * s, w * 0.03);
            // the canvas draws each shape's shadow before it: the fill's, the fill, the stroke's, the stroke
            out.add(PaintOp.of(PaintOp.Type.FILL, "ring-fill-glow").oval(cx, b.y(0.9), rx, ry)
                    .color(ChaseLayout.withAlpha(palette.accent(), (RING_FILL >>> 24) / 255.0)).blur(10.0 * s).build());
            out.add(PaintOp.of(PaintOp.Type.FILL, "ring-fill").oval(cx, b.y(0.9), rx, ry).color(RING_FILL).build());
            out.add(PaintOp.of(PaintOp.Type.STROKE, "ring-glow").oval(cx, b.y(0.9), rx, ry).stroke(width, false,
                    false).color(palette.accent()).blur(10.0 * s).build());
            out.add(PaintOp.of(PaintOp.Type.STROKE, "ring").oval(cx, b.y(0.9), rx, ry).stroke(width, false, false)
                    .color(palette.accent()).build());
        }
        out.add(body(PaintOp.of(PaintOp.Type.FILL, "car-body"), b).linear(0.0, b.y(0), 0.0, b.y(1), new int[] {
            tone(base, fog, t, 1.08, 8), tone(base, fog, t, 1.0, 0), tone(base, fog, t, 0.9, 0),
            tone(base, fog, t, 0.72, 0)}, new double[] {0.0, 0.55, 0.78, 1.0}).build());
        out.add(body(PaintOp.of(PaintOp.Type.CLIP, "car-flank-clip"), b).build());
        out.add(PaintOp.of(PaintOp.Type.FILL, "car-flank").moveTo(b.x(-0.5), b.y(0)).lineTo(b.x(0.5), b.y(0))
                .lineTo(b.x(0.5), b.y(1)).lineTo(b.x(-0.5), b.y(1)).close().linear(b.x(-0.5), 0.0, b.x(0.5), 0.0,
                        new int[] {FLANK, 0, 0, FLANK}, new double[] {0.0, 0.14, 0.86, 1.0}).build());
        out.add(PaintOp.of(PaintOp.Type.RESTORE, "car-flank-restore").build());
        out.add(band(b, "car-windscreen", 0.25, 0.56, 0.36, 0.66).linear(0.0, b.y(0.25), 0.0, b.y(0.36), new int[] {
            glassTone(glass, fog, t, 1.5), glassTone(glass, fog, t, 1.0)}, new double[] {0.0, 1.0}).build());
        out.add(band(b, "car-windows", 0.36, 0.68, 0.58, 0.72).color(glassTone(glass, fog, t, 1.1)).build());
        out.add(band(b, "car-roof", 0.365, 0.56, 0.575, 0.6).linear(0.0, b.y(0.36), 0.0, b.y(0.58), new int[] {
            tone(base, fog, t, 1.12, 10), tone(base, fog, t, 1.02, 4)}, new double[] {0.0, 1.0}).build());
        out.add(band(b, "car-rear-window", 0.58, 0.72, 0.68, 0.8).linear(0.0, b.y(0.58), 0.0, b.y(0.68), new int[] {
            glassTone(glass, fog, t, 1.0), glassTone(glass, fog, t, 1.6)}, new double[] {0.0, 1.0}).build());
        final int tail = ChaseLayout.withAlpha(palette.tail(), (ego ? 1.0 : 0.8) * (1.0 - t * 0.9));
        final double barHeight = Math.max(1.5, h * 0.028);
        final double barRadius = Math.max(1.0, h * 0.014);
        out.add(PaintOp.of(PaintOp.Type.FILL, "light-glow").roundRect(b.x(-0.45), b.y(0.815), w * 0.9, barHeight,
                barRadius).color(tail).blur((ego ? 18.0 * s : Math.max(4.0 * s, w * 0.12)) / 2.0).build());
        out.add(PaintOp.of(PaintOp.Type.FILL, "light-bar").roundRect(b.x(-0.45), b.y(0.815), w * 0.9, barHeight,
                barRadius).color(tail).build());
        out.add(PaintOp.of(PaintOp.Type.FILL, "car-bumper").roundRect(b.x(-0.46), b.y(0.91), w * 0.92, h * 0.055,
                h * 0.025).color(BUMPER).build());
    }

    // The body: rounded, slightly narrower towards the far end (render.js car, its body path).
    private static PaintOp.Builder body(PaintOp.Builder op, Box b) {
        final double r = b.w * 0.16;
        return op.moveTo(b.x(-0.5), b.y(0.86))
                .cubicTo(b.x(-0.5), b.y(0.45), b.x(-0.46), b.y(0.12), b.x(-0.36), b.y(0.03))
                .quadTo(b.x(0), b.y(-0.02), b.x(0.36), b.y(0.03))
                .cubicTo(b.x(0.46), b.y(0.12), b.x(0.5), b.y(0.45), b.x(0.5), b.y(0.86))
                .quadTo(b.x(0.5), b.y(1.0), b.x(0.5) - r * 0.6, b.y(1.0))
                .lineTo(b.x(-0.5) + r * 0.6, b.y(1.0))
                .quadTo(b.x(-0.5), b.y(1.0), b.x(-0.5), b.y(0.86))
                .close();
    }

    private static PaintOp.Builder band(Box b, String role, double v0, double w0, double v1, double w1) {
        return PaintOp.of(PaintOp.Type.FILL, role).moveTo(b.x(-w0 / 2), b.y(v0)).lineTo(b.x(w0 / 2), b.y(v0))
                .lineTo(b.x(w1 / 2), b.y(v1)).lineTo(b.x(-w1 / 2), b.y(v1)).close();
    }

    // Every drawn car's screen box {left, top, right, bottom}, collected before the loop so OWN_VEHICLE is included.
    private static List<double[]> collectCarBoxes(DrawList list) {
        final List<double[]> boxes = new ArrayList<>();
        for (Primitive p : list.primitives()) {
            final PrimitiveKind k = p.kind();
            if (k == PrimitiveKind.OBJECT || k == PrimitiveKind.OBJECT_OUTSIDE_RANGE
                    || k == PrimitiveKind.OWN_VEHICLE) {
                final double w = p.size();
                final double h = p.y(0) - p.y(1);
                if (w >= 2.0 && h >= 2.0) {
                    boxes.add(new double[] {p.x(1), p.y(1), p.x(2), p.y(2)});
                }
            }
        }
        return boxes;
    }

    // render.js pill(): the distance in bold, then the speed, on a rounded pill in the accent colour with a soft
    // shadow, centred on the anchor, kept inside the area, and shifted only when needed to stay clear of drawn cars.
    private static void pill(List<PaintOp> out, Primitive p, int w, int h, TextWidth measure,
            List<double[]> carBoxes) {
        final double s = p.size();
        final String text = p.text();
        final int split = text.indexOf("  ");
        final String big = split < 0 ? text : text.substring(0, split);
        final String small = split < 0 ? "" : text.substring(split + 2);
        final double bigSize = 19.0 * s;
        final double smallSize = 15.0 * s;
        final double wb = measure.width(big, bigSize, true);
        final double ws = measure.width(small, smallSize, false);
        final double pw = 16.0 * s + wb + 10.0 * s + ws + 16.0 * s;
        final double ph = 32.0 * s;
        final double edge = PILL_EDGE * s;
        final double minX = edge;
        final double maxX = Math.max(edge, w - pw - edge);
        final double minY = edge;
        final double maxY = Math.max(edge, h - ph - edge);
        final double px0 = clamp(p.x(0) - pw / 2.0, minX, maxX);
        final double py0 = clamp(p.y(0) - ph, minY, maxY);
        final double[] pos = placePill(px0, py0, pw, ph, minX, maxX, minY, maxY, PILL_GAP * s, carBoxes);
        final double px = pos[0];
        final double py = pos[1];
        out.add(PaintOp.of(PaintOp.Type.FILL, "pill-shadow").roundRect(px, py + 2.0 * s, pw, ph, 16.0 * s)
                .color(PILL_SHADOW).blur(5.0 * s).build());
        out.add(PaintOp.of(PaintOp.Type.FILL, "pill").roundRect(px, py, pw, ph, 16.0 * s).color(p.color()).build());
        final double middle = py + ph / 2.0 + 1.0 * s;
        out.add(PaintOp.of(PaintOp.Type.TEXT, "label-distance").color(p.accent()).text(big, px + 16.0 * s,
                middle + MIDDLE_TO_BASELINE * bigSize, bigSize, true).build());
        out.add(PaintOp.of(PaintOp.Type.TEXT, "label-speed").color(ChaseLayout.withAlpha(p.accent(), 0.85))
                .text(small, px + 16.0 * s + wb + 10.0 * s, middle + MIDDLE_TO_BASELINE * smallSize, smallSize, false)
                .build());
    }

    private static double clamp(double value, double lo, double hi) {
        return Math.max(lo, Math.min(hi, value));
    }

    private static boolean collidesAny(double x, double y, double pw, double ph, double gap, List<double[]> boxes) {
        final double ax1 = x + pw;
        final double ay1 = y + ph;
        for (double[] b : boxes) {
            if (ax1 > b[0] - gap + PILL_EPS && x < b[2] + gap - PILL_EPS
                    && ay1 > b[1] - gap + PILL_EPS && y < b[3] + gap - PILL_EPS) {
                return true;
            }
        }
        return false;
    }

    private static double overlapArea(double x, double y, double pw, double ph, List<double[]> boxes) {
        double area = 0.0;
        final double ax1 = x + pw;
        final double ay1 = y + ph;
        for (double[] b : boxes) {
            final double ox = Math.min(ax1, b[2]) - Math.max(x, b[0]);
            final double oy = Math.min(ay1, b[3]) - Math.max(y, b[1]);
            if (ox > 0.0 && oy > 0.0) {
                area += ox * oy;
            }
        }
        return area;
    }

    private static double[] placePill(double px0, double py0, double pw, double ph, double minX, double maxX,
            double minY, double maxY, double gap, List<double[]> boxes) {
        if (!collidesAny(px0, py0, pw, ph, gap, boxes)) {
            return new double[] {px0, py0};
        }
        final int n = boxes.size();
        final double[] xs = new double[1 + 2 * n];
        final double[] ys = new double[1 + 2 * n];
        xs[0] = px0;
        ys[0] = py0;
        for (int i = 0; i < n; i++) {
            final double[] b = boxes.get(i);
            xs[1 + 2 * i] = clamp(b[0] - gap - pw, minX, maxX);
            xs[2 + 2 * i] = clamp(b[2] + gap, minX, maxX);
            ys[1 + 2 * i] = clamp(b[1] - gap - ph, minY, maxY);
            ys[2 + 2 * i] = clamp(b[3] + gap, minY, maxY);
        }
        // Prefer clear positions at or above the anchor (never snapping below a target car unless forced by top edge).
        boolean foundAbove = false;
        double aboveX = px0;
        double aboveY = py0;
        double aboveDist = Double.POSITIVE_INFINITY;
        boolean foundClear = false;
        double bestX = px0;
        double bestY = py0;
        double bestDist = Double.POSITIVE_INFINITY;
        double fallbackX = px0;
        double fallbackY = py0;
        double fallbackArea = Double.POSITIVE_INFINITY;
        double fallbackDist = Double.POSITIVE_INFINITY;
        for (double cx : xs) {
            for (double cy : ys) {
                final double dist = Math.hypot(cx - px0, cy - py0);
                if (!collidesAny(cx, cy, pw, ph, gap, boxes)) {
                    if (cy <= py0 + PILL_EPS
                            && (!foundAbove || isCloser(cx, cy, dist, aboveX, aboveY, aboveDist, px0))) {
                        foundAbove = true;
                        aboveX = cx;
                        aboveY = cy;
                        aboveDist = dist;
                    }
                    if (!foundClear || isCloser(cx, cy, dist, bestX, bestY, bestDist, px0)) {
                        foundClear = true;
                        bestX = cx;
                        bestY = cy;
                        bestDist = dist;
                    }
                } else if (!foundClear) {
                    final double area = overlapArea(cx, cy, pw, ph, boxes);
                    if (area < fallbackArea - PILL_EPS
                            || (Math.abs(area - fallbackArea) <= PILL_EPS
                                    && isCloser(cx, cy, dist, fallbackX, fallbackY, fallbackDist, px0))) {
                        fallbackArea = area;
                        fallbackX = cx;
                        fallbackY = cy;
                        fallbackDist = dist;
                    }
                }
            }
        }
        if (foundAbove) {
            return new double[] {aboveX, aboveY};
        }
        return foundClear ? new double[] {bestX, bestY} : new double[] {fallbackX, fallbackY};
    }

    private static boolean isCloser(double cx, double cy, double dist, double bx, double by, double bdist, double px0) {
        if (Math.abs(dist - bdist) > PILL_EPS) {
            return dist < bdist;
        }
        final double ddx = Math.abs(cx - px0) - Math.abs(bx - px0);
        if (Math.abs(ddx) > PILL_EPS) {
            return ddx < 0.0;
        }
        if (Math.abs(cy - by) > PILL_EPS) {
            return cy < by;
        }
        return cx > bx;
    }

    /** render.js C(k, add): each channel of the base times k plus add, clamped, mixed with the fog by t, truncated. */
    static int tone(int base, int fog, double t, double k, double add) {
        int out = 0xFF000000;
        for (int shift = 16; shift >= 0; shift -= 8) {
            final double v = Math.max(0.0, Math.min(255.0, ((base >>> shift) & 0xFF) * k + add));
            final double f = (fog >>> shift) & 0xFF;
            out |= ((int) (v + (f - v) * t)) << shift;
        }
        return out;
    }

    /** render.js G(k): each channel of the glass times k, at most 255, mixed with the fog by t, truncated. */
    static int glassTone(int glass, int fog, double t, double k) {
        int out = 0xFF000000;
        for (int shift = 16; shift >= 0; shift -= 8) {
            final double v = Math.min(255.0, ((glass >>> shift) & 0xFF) * k);
            final double f = (fog >>> shift) & 0xFF;
            out |= ((int) (v + (f - v) * t)) << shift;
        }
        return out;
    }

    /** render.js mix() of two opaque colours, truncated as rgba() does. */
    static int mix(int a, int b, double t) {
        int out = 0xFF000000;
        for (int shift = 16; shift >= 0; shift -= 8) {
            final double x = (a >>> shift) & 0xFF;
            final double y = (b >>> shift) & 0xFF;
            out |= ((int) (x + (y - x) * t)) << shift;
        }
        return out;
    }

    // The car's box: u from -0.5 to 0.5 across, v from 0 (the far end) to 1 (the rear's bottom).
    private static final class Box {
        private final double cx;
        private final double yt;
        private final double w;
        private final double h;

        Box(double cx, double yt, double w, double h) {
            this.cx = cx;
            this.yt = yt;
            this.w = w;
            this.h = h;
        }

        double x(double u) {
            return cx + u * w;
        }

        double y(double v) {
            return yt + v * h;
        }
    }
}
