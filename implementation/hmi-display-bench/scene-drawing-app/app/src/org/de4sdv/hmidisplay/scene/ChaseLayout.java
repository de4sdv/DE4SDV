// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The layout of the chase look, redrawn to the lead's chase2 mockups (render.js, renderChase2, without its caption
// band and mockup tag, which the render harness owns): the scene seen from behind and above the own car, through the
// camera of SceneMapping. Its sizes in px scale with the area's height, s = H / 720. In draw order, with each kind's
// points, size and numbers (aux):
// - BACKGROUND: the sky and the ground. Points (0, 0), (W, H) and (W / 2, the horizon row); colour the sky's top,
//   accent the horizon's colour.
// - SCALE_TICK at 10 m to 80 m, each followed at 10 m to 50 m by its SCALE_LABEL ("10 m"): a tick runs across the
//   ground from 4.2 m left to 4.2 m right, 1 s px wide, its colour the grid's at 0.9 (1 - fog); a label sits 4 s px
//   right of left -4.5 m, 12 s px, in the center colour at 0.7 (1 - fog). fog(a) = clamp((a - 20) / 140, 0, 0.8).
//   Look marks of a nominal scale, never values of the scene.
// - PATH, exactly when the scene has two path points or more: the path points sorted by their distance ahead,
//   PATH_WIDTH_M wide; size the edges' width 1.8 s px; colour the path's, accent its edges'.
// - LANE_POINT, one per lane point in the scene, sorted by distance ahead: projected onto the ground at its perceived
//   position (0.02 m up), with perspective radius clamped to [1.4 s, 4.2 s] px and faded into fog; no nominal lane
//   width or outer lane lines are fabricated around the centerline waypoints.
// - OBJECT, one per object in range, far to near: a drawn car of one nominal size (CAR_LENGTH_M, CAR_WIDTH_M,
//   CAR_HEIGHT_M), its rear centre at the object's position. Points: the rear centre on the ground, the box's top
//   left and its bottom right (the box from the rear's bottom corners to the roof's far end, render.js car); size
//   the box's width; colour its level's; aux: its fog, and 1 for the object the system acts on (else 0). An object
//   outside the range is an OBJECT_OUTSIDE_RANGE at the range's nearest point, drawn open.
// - ACTED_ON_BAR, when the scene has the pair and no object in range lies within ACTED_ON_MATCH_M of its distance
//   ahead: a bar BAR_LENGTH_M long across the path at that distance, centred on the path's lateral position there
//   (render.js pathLeftAt), max(4 s, 0.32 F / depth) px wide.
// - ACTED_ON_LABEL, exactly when the scene has the pair: anchored 4 s px above the point 0.55 m over the acted-on
//   car's roof, 0.5 m beyond its rear, or 0.9 m over the bar's centre. Its text: the distance and the speed by
//   ActedOnLabel's rounding, two spaces apart, the speed's minus sign U+2212; size s; colour the accent, accent the
//   pill's text colour.
// - OWN_VEHICLE: the own car, the same drawn car with its rear at -CAR_LENGTH_M; colour the own car's.
// - VIGNETTE: points (W / 2, 0.55 H); size its outer radius 0.85 H; aux its inner radius 0.35 H; colour its outer
//   colour.
// The scene gives the lane points, the path, the objects' positions and levels and the acted-on pair; the look adds
// the cars' nominal size, the own car, the ticks and the background (never fabricated side lane lines). ChasePainter
// turns this list into the paint operations of render.js.
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

final class ChaseLayout {

    static final double PATH_WIDTH_M = 1.9;
    static final double LANE_POINT_WORLD_RADIUS_M = 0.11;
    static final double LANE_POINT_MIN_PX = 1.4;
    static final double LANE_POINT_MAX_PX = 4.2;
    static final double CAR_LENGTH_M = SceneMapping.CHASE_CAR_LENGTH_M;
    static final double CAR_WIDTH_M = 1.86;
    static final double CAR_HEIGHT_M = 1.45;
    static final double ACTED_ON_MATCH_M = 0.6;
    static final double BAR_LENGTH_M = 2.5;
    static final double TICK_HALF_M = 4.2;
    static final double TICK_LABEL_LEFT_M = -4.5;
    /** Soft visual horizon framing: 1:1 perspective up to 50 m, smoothly compressed toward 70 m beyond. */
    static final double CHASE_HORIZON_KNEE_M = 50.0;
    static final double CHASE_HORIZON_MAX_M = 70.0;
    static final double CHASE_HORIZON_DECAY_M = 35.0;

    private ChaseLayout() {}

    /** Soft visual distance ahead for chase projection: exact up to 50 m, smoothly framed into 50..70 m beyond. */
    static double visualAhead(double ahead) {
        if (ahead <= CHASE_HORIZON_KNEE_M) {
            return ahead;
        }
        final double span = CHASE_HORIZON_MAX_M - CHASE_HORIZON_KNEE_M;
        return CHASE_HORIZON_KNEE_M
                + span * (1.0 - Math.exp(-(ahead - CHASE_HORIZON_KNEE_M) / CHASE_HORIZON_DECAY_M));
    }

    /** render.js fogT: the share of the fog colour at a distance ahead. */
    static double fog(double ahead) {
        return Math.max(0.0, Math.min(0.8, (ahead - 20.0) / 140.0));
    }

    /** The colour with an alpha of round(alpha x 255). */
    static int withAlpha(int argb, double alpha) {
        final long a = Math.round(Math.max(0.0, Math.min(1.0, alpha)) * 255.0);
        return (int) (a << 24) | (argb & 0x00FFFFFF);
    }

    static DrawList layout(DisplayScene scene, ChasePalette palette, SceneMapping mapping, int widthPx,
            int heightPx) {
        final double s = heightPx / 720.0;
        final List<Primitive> out = new ArrayList<>();
        out.add(new Primitive(PrimitiveKind.BACKGROUND, palette.skyTop(), new double[] {0.0, 0.0, widthPx, heightPx,
            widthPx / 2.0, mapping.chaseHorizonRow()}, 0, "", 0.0, palette.horizon()));
        for (int a = 10; a <= 80; a += 10) {
            final double t = fog(a);
            final double va = visualAhead(a);
            final double[] p1 = mapping.chaseProject(va, TICK_HALF_M, 0.0);
            final double[] p2 = mapping.chaseProject(va, -TICK_HALF_M, 0.0);
            out.add(new Primitive(PrimitiveKind.SCALE_TICK, withAlpha(palette.grid(), 0.9 * (1.0 - t)),
                    new double[] {p1[0], p1[1], p2[0], p2[1]}, 0, "", s));
            if (a <= 50) {
                final double[] lp = mapping.chaseProject(a, TICK_LABEL_LEFT_M, 0.0);
                out.add(new Primitive(PrimitiveKind.SCALE_LABEL, withAlpha(palette.center(), 0.7 * (1.0 - t)),
                        new double[] {lp[0] + 4.0 * s, lp[1]}, 0, a + " m", 12.0 * s));
            }
        }
        final List<ScenePoint> path = sorted(scene.pathPoints());
        if (path.size() > 1) {
            out.add(ribbon(PrimitiveKind.PATH, path, PATH_WIDTH_M, mapping, palette.path(), palette.pathEdge(),
                    1.8 * s));
        }
        final List<ScenePoint> lane = sorted(scene.lanePoints());
        for (ScenePoint pt : lane) {
            final double[] proj = mapping.chaseProject(visualAhead(pt.ahead()), pt.left(), 0.02);
            if (proj[2] <= 0.0) {
                continue;
            }
            final double radius = Math.max(LANE_POINT_MIN_PX * s,
                    Math.min(LANE_POINT_MAX_PX * s, LANE_POINT_WORLD_RADIUS_M * mapping.chaseFocalPx() / proj[2]));
            final int color = withAlpha(palette.center(), 0.85 * (1.0 - fog(pt.ahead())));
            out.add(new Primitive(PrimitiveKind.LANE_POINT, color, new double[] {proj[0], proj[1]}, 0, "", radius));
        }
        // the object the system acts on: the placed object in range nearest the scene's distance, within 0.6 m
        final Double distance = scene.actedOnObjectDistance();
        SceneObject acted = null;
        if (distance != null) {
            double best = Double.MAX_VALUE;
            for (SceneObject object : scene.sceneObjects()) {
                final double off = Math.abs(object.objectPosition().ahead() - distance);
                if (mapping.inRange(object.objectPosition()) && off < ACTED_ON_MATCH_M && off < best) {
                    best = off;
                    acted = object;
                }
            }
        }
        final List<SceneObject> farToNear = new ArrayList<>(scene.sceneObjects());
        farToNear.sort(Comparator.comparingDouble((SceneObject o) -> -o.objectPosition().ahead()));
        for (SceneObject object : farToNear) {
            final boolean inRange = mapping.inRange(object.objectPosition());
            final ScenePoint at = inRange ? object.objectPosition() : mapping.clampToRange(object.objectPosition());
            out.add(car(inRange ? PrimitiveKind.OBJECT : PrimitiveKind.OBJECT_OUTSIDE_RANGE, at,
                    palette.forLevel(object.level()), object.level(), mapping, fog(at.ahead()), object == acted));
        }
        if (distance != null) {
            final double[] anchor;
            if (acted == null) {
                final double vd = visualAhead(distance);
                final double lateral = pathLeftAt(path, distance);
                final double[] p1 = mapping.chaseProject(vd, lateral + BAR_LENGTH_M / 2.0, 0.02);
                final double[] p2 = mapping.chaseProject(vd, lateral - BAR_LENGTH_M / 2.0, 0.02);
                out.add(new Primitive(PrimitiveKind.ACTED_ON_BAR, palette.accent(), new double[] {p1[0], p1[1],
                    p2[0], p2[1]}, 0, "", Math.max(4.0 * s, 0.32 * mapping.chaseFocalPx() / p1[2])));
                anchor = mapping.chaseProject(vd, lateral, 0.9);
            } else {
                anchor = mapping.chaseProject(visualAhead(acted.objectPosition().ahead()) + 0.5,
                        acted.objectPosition().left(), CAR_HEIGHT_M + 0.55);
            }
            final String text = ActedOnLabel.distanceText(distance) + "  "
                    + ActedOnLabel.speedText(scene.actedOnObjectSpeed()).replace('-', '\u2212');
            out.add(new Primitive(PrimitiveKind.ACTED_ON_LABEL, palette.accent(), new double[] {anchor[0],
                anchor[1] - 4.0 * s}, 0, text, s, palette.pillText()));
        }
        out.add(car(PrimitiveKind.OWN_VEHICLE, new ScenePoint(-CAR_LENGTH_M, 0.0), palette.ego(), 0, mapping, 0.0,
                false));
        out.add(new Primitive(PrimitiveKind.VIGNETTE, palette.vignette(), new double[] {widthPx / 2.0,
            0.55 * heightPx}, 0, "", 0.85 * heightPx, 0, new double[] {0.35 * heightPx}));
        return new DrawList(out);
    }

    private static List<ScenePoint> sorted(List<ScenePoint> points) {
        final List<ScenePoint> out = new ArrayList<>(points);
        out.sort(Comparator.comparingDouble(ScenePoint::ahead));
        return out;
    }

    // render.js ribbon's geometry: offsets() of the sorted points, the fill at 0.01 m up and the edges at 0.02 m up.
    private static Primitive ribbon(PrimitiveKind kind, List<ScenePoint> pts, double width, SceneMapping mapping,
            int color, int edgeColor, double edgeWidth) {
        final int n = pts.size();
        final double[] xy = new double[8 * n];
        for (int i = 0; i < n; i++) {
            final ScenePoint p = pts.get(i);
            final ScenePoint q = pts.get(Math.min(i + 1, n - 1));
            final ScenePoint o = pts.get(Math.max(i - 1, 0));
            double ta = q.ahead() - o.ahead();
            double tl = q.left() - o.left();
            double norm = Math.hypot(ta, tl);
            if (norm == 0.0) {
                norm = 1.0;
            }
            ta /= norm;
            tl /= norm;
            final double la = visualAhead(p.ahead() - tl * width / 2.0);
            final double ll = p.left() + ta * width / 2.0;
            final double ra = visualAhead(p.ahead() + tl * width / 2.0);
            final double rl = p.left() - ta * width / 2.0;
            final double[] fillLeft = mapping.chaseProject(la, ll, 0.01);
            final double[] fillRight = mapping.chaseProject(ra, rl, 0.01);
            final double[] edgeLeft = mapping.chaseProject(la, ll, 0.02);
            final double[] edgeRight = mapping.chaseProject(ra, rl, 0.02);
            put(xy, i, fillLeft);
            put(xy, 2 * n - 1 - i, fillRight);
            put(xy, 2 * n + i, edgeLeft);
            put(xy, 3 * n + i, edgeRight);
        }
        final double near = mapping.chaseProject(visualAhead(pts.get(0).ahead()), 0.0, 0.0)[1];
        final double far = mapping.chaseProject(visualAhead(pts.get(n - 1).ahead()), 0.0, 0.0)[1];
        final double span = pts.get(n - 1).ahead() - pts.get(0).ahead();
        return new Primitive(kind, color, xy, 0, "", edgeWidth, edgeColor, new double[] {near, far,
            Math.min(0.25, 3.0 / Math.max(1e-3, span) * 1.5)});
    }

    private static void put(double[] xy, int index, double[] point) {
        xy[2 * index] = point[0];
        xy[2 * index + 1] = point[1];
    }

    // render.js pathLeftAt over the sorted path: the path's lateral position at a distance ahead, 0 without a path.
    static double pathLeftAt(List<ScenePoint> path, double ahead) {
        if (path.isEmpty()) {
            return 0.0;
        }
        if (ahead <= path.get(0).ahead()) {
            return path.get(0).left();
        }
        for (int i = 1; i < path.size(); i++) {
            if (path.get(i).ahead() >= ahead) {
                final ScenePoint p = path.get(i - 1);
                final ScenePoint q = path.get(i);
                final double t = (ahead - p.ahead()) / (q.ahead() - p.ahead());
                return p.left() + t * (q.left() - p.left());
            }
        }
        return path.get(path.size() - 1).left();
    }

    // render.js car's box: the rear's bottom corners, the roof's far end at 0.78 of the length and the bonnet's front
    // at 0.75 m up; the box's top is the higher of the two.
    private static Primitive car(PrimitiveKind kind, ScenePoint rear, int color, int level, SceneMapping mapping,
            double fog, boolean acted) {
        final double a = visualAhead(rear.ahead());
        final double l = rear.left();
        final double half = CAR_WIDTH_M / 2.0;
        final double[] rb = mapping.chaseProject(a, l, 0.0);
        final double[] rbLeft = mapping.chaseProject(a, l + half, 0.0);
        final double[] rbRight = mapping.chaseProject(a, l - half, 0.0);
        final double[] top = mapping.chaseProject(a + CAR_LENGTH_M * 0.78, l, CAR_HEIGHT_M);
        final double[] front = mapping.chaseProject(a + CAR_LENGTH_M, l, 0.75);
        final double w = Math.abs(rbRight[0] - rbLeft[0]);
        final double yt = Math.min(top[1], front[1]);
        return new Primitive(kind, color, new double[] {rb[0], rb[1], rb[0] - w / 2.0, yt, rb[0] + w / 2.0, rb[1]},
                level, "", w, 0, new double[] {fog, acted ? 1.0 : 0.0});
    }
}
