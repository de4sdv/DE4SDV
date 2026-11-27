// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The layout of the chase look: the scene seen from behind and above the own vehicle, in perspective
// (SceneMapping). It draws only what the scene gives, plus two marks of the look's own that are never values: the
// background and one mark of the own vehicle as the view's anchor. In draw order:
// - the background, a vertical gradient, as one BACKGROUND band per run of rows of one colour;
// - the path as one translucent band of one nominal width (PATH_WIDTH_M) through its points in their order, cut
//   where it crosses 0 m ahead; its points are the band's left edge forward, then its right edge back;
// - each lane point as a mark of its own, never joined: a small elongated dot along the ahead direction, from
//   LANE_MARK_HALF_M before the point to LANE_MARK_HALF_M beyond it, finer than a painted marking so that dense
//   lane points stay apart, drawn above the path band so that a lane point that lies on the path stays visible; a
//   lane point behind 0 m is left out;
// - the objects and the acted-on bar, far to near, so that a nearer block covers a farther one; the bar comes
//   before the blocks at its own distance. Each object is one block of one nominal size (BLOCK_WIDTH_M x
//   BLOCK_HEIGHT_M), sized only by perspective, standing on its position: the scene gives no type and no size of an
//   object. Its points are its centre, its top left and its bottom right corner; its colour is its level's, with a
//   darker upper band. An object outside the range is an OBJECT_OUTSIDE_RANGE block at the range's nearest point.
//   The bar lies across the path band at ahead = the scene's distance, BAR_HALF_LENGTH_M to either side of the own
//   vehicle's line ahead, BAR_WIDTH_M wide in perspective within its px bounds, apart from every block: the scene
//   names no object as the one the system acts on;
// - the own vehicle's mark at the bottom centre, just below 0 m ahead; its points are a probe point inside its body
//   and its top left and bottom right corners;
// - last, the label of the acted-on bar in a pill beside the bar's right end, kept inside the area; its points are
//   the text's anchor (centre, baseline) and the pill's corners.
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.List;

final class ChaseLayout {

    static final double PATH_WIDTH_M = 2.0;
    static final double LANE_MARK_HALF_M = 0.03;
    static final double LANE_MARK_WIDTH_M = 0.05;
    static final double LANE_MARK_MIN_PX = 1.2;
    static final double LANE_MARK_MAX_PX = 1.6;
    static final double BLOCK_WIDTH_M = 1.8;
    static final double BLOCK_HEIGHT_M = 1.5;
    static final double BAR_HALF_LENGTH_M = 1.5;
    static final double BAR_WIDTH_M = 0.25;
    static final double BAR_MIN_PX = 2.5;
    static final double BAR_WIDTH = 0.008;
    static final double OWN_HALF_WIDTH = 0.11;
    static final double OWN_HEIGHT = 0.16;
    static final double OWN_BOTTOM_GAP = 0.015;
    static final double OWN_PROBE = 0.15;
    static final double LABEL_TEXT = 0.032;
    static final double LABEL_HEIGHT = 1.6;
    static final double LABEL_CHAR_WIDTH = 0.56;
    static final double LABEL_PADDING = 1.2;
    static final double LABEL_GAP = 0.02;
    static final double LABEL_MARGIN = 0.02;
    static final double LABEL_BASELINE = 0.35;

    private ChaseLayout() {}

    static DrawList layout(DisplayScene scene, ChasePalette palette, SceneMapping mapping, int widthPx,
            int heightPx) {
        final double unit = Math.min(widthPx, heightPx);
        final List<Primitive> out = new ArrayList<>();
        int top = 0;
        while (top < heightPx) {
            final int color = palette.backgroundAt(top, heightPx);
            int bottom = top + 1;
            while (bottom < heightPx && palette.backgroundAt(bottom, heightPx) == color) {
                bottom++;
            }
            out.add(new Primitive(PrimitiveKind.BACKGROUND, color, new double[] {0.0, top, widthPx, bottom}, 0, "",
                    0.0, 0));
            top = bottom;
        }
        for (List<ScenePoint> part : pathParts(scene.pathPoints())) {
            out.add(new Primitive(PrimitiveKind.PATH, palette.pathBand(), band(part, mapping), 0, "", 0.0, 0));
        }
        for (ScenePoint point : scene.lanePoints()) {
            if (point.ahead() < 0.0) {
                continue; // behind the own vehicle's front, under its mark
            }
            final PixelPoint near = mapping.toPixel(new ScenePoint(point.ahead() - LANE_MARK_HALF_M, point.left()));
            final PixelPoint far = mapping.toPixel(new ScenePoint(point.ahead() + LANE_MARK_HALF_M, point.left()));
            final double width = Math.max(LANE_MARK_MIN_PX, Math.min(LANE_MARK_MAX_PX,
                    LANE_MARK_WIDTH_M * mapping.chasePxPerMetre(point.ahead())));
            out.add(new Primitive(PrimitiveKind.LANE_POINT, palette.lanePoint(),
                    new double[] {near.x(), near.y(), far.x(), far.y()}, 0, "", width, 0));
        }
        // far to near: the entries sorted by their distance ahead, the bar before the blocks at its distance
        final List<double[]> keys = new ArrayList<>();
        final List<Primitive> items = new ArrayList<>();
        Primitive bar = null;
        if (scene.hasActedOnObject()) {
            final ScenePoint given = new ScenePoint(scene.actedOnObjectDistance(), 0.0);
            final boolean inRange = mapping.inRange(given);
            final ScenePoint at = inRange ? given : mapping.clampToRange(given);
            final PixelPoint from = mapping.toPixel(new ScenePoint(at.ahead(), BAR_HALF_LENGTH_M));
            final PixelPoint to = mapping.toPixel(new ScenePoint(at.ahead(), -BAR_HALF_LENGTH_M));
            bar = new Primitive(inRange ? PrimitiveKind.ACTED_ON_BAR : PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE,
                    palette.actedOn(), new double[] {from.x(), from.y(), to.x(), to.y()}, 0, "", Math.max(BAR_MIN_PX,
                            Math.min(BAR_WIDTH * unit, BAR_WIDTH_M * mapping.chasePxPerMetre(at.ahead()))), 0);
            keys.add(new double[] {at.ahead(), 0, items.size()});
            items.add(bar);
        }
        for (SceneObject object : scene.sceneObjects()) {
            final ScenePoint position = object.objectPosition();
            final boolean inRange = mapping.inRange(position);
            final ScenePoint at = inRange ? position : mapping.clampToRange(position);
            final PixelPoint foot = mapping.toPixel(at);
            final double perMetre = mapping.chasePxPerMetre(at.ahead());
            final double half = BLOCK_WIDTH_M / 2.0 * perMetre;
            final double height = BLOCK_HEIGHT_M * perMetre;
            final int level = object.level();
            keys.add(new double[] {at.ahead(), 1, items.size()});
            items.add(new Primitive(inRange ? PrimitiveKind.OBJECT : PrimitiveKind.OBJECT_OUTSIDE_RANGE,
                    palette.forLevel(level), new double[] {foot.x(), foot.y() - height / 2.0, foot.x() - half,
                        foot.y() - height, foot.x() + half, foot.y()}, level,
                    level == 1 || level == 2 ? "" : Integer.toString(level), half, palette.levelBand(level)));
        }
        keys.sort((a, b) -> a[0] != b[0] ? Double.compare(b[0], a[0])
                : a[1] != b[1] ? Double.compare(a[1], b[1]) : Double.compare(a[2], b[2]));
        for (double[] key : keys) {
            out.add(items.get((int) key[2]));
        }
        final double ownHalf = OWN_HALF_WIDTH * unit;
        final double ownBottom = heightPx - OWN_BOTTOM_GAP * unit;
        final double ownTop = ownBottom - OWN_HEIGHT * unit;
        out.add(new Primitive(PrimitiveKind.OWN_VEHICLE, palette.ownVehicle(), new double[] {widthPx / 2.0,
            ownBottom - OWN_PROBE * OWN_HEIGHT * unit, widthPx / 2.0 - ownHalf, ownTop, widthPx / 2.0 + ownHalf,
            ownBottom}, 0, "", ownHalf, palette.ownVehicleAccent()));
        if (bar != null) {
            final String text = ActedOnLabel.distanceText(scene.actedOnObjectDistance()) + "  "
                    + ActedOnLabel.speedText(scene.actedOnObjectSpeed());
            final double size = LABEL_TEXT * unit;
            final double pillHeight = LABEL_HEIGHT * size;
            final double pillWidth = (LABEL_CHAR_WIDTH * text.length() + LABEL_PADDING) * size;
            final double left = clamp(bar.x(1) + LABEL_GAP * unit, LABEL_MARGIN * widthPx,
                    widthPx - LABEL_MARGIN * widthPx - pillWidth);
            final double pillTop = clamp(bar.y(1) - pillHeight / 2.0, LABEL_MARGIN * heightPx,
                    heightPx - LABEL_MARGIN * heightPx - pillHeight);
            out.add(new Primitive(PrimitiveKind.ACTED_ON_LABEL, palette.actedOn(), new double[] {
                left + pillWidth / 2.0, pillTop + pillHeight / 2.0 + LABEL_BASELINE * size, left, pillTop,
                left + pillWidth, pillTop + pillHeight}, 0, text, size, palette.labelText()));
        }
        return new DrawList(out);
    }

    // The band's left edge forward, then its right edge back: each path point shifted by half the band's width to
    // either side, square to the path's direction there (the direction from the point before to the point after).
    private static double[] band(List<ScenePoint> part, SceneMapping mapping) {
        final int n = part.size();
        final double[] xy = new double[4 * n];
        for (int i = 0; i < n; i++) {
            final ScenePoint before = part.get(Math.max(0, i - 1));
            final ScenePoint after = part.get(Math.min(n - 1, i + 1));
            double da = after.ahead() - before.ahead();
            double dl = after.left() - before.left();
            final double length = Math.hypot(da, dl);
            if (length == 0.0) {
                da = 1.0;
                dl = 0.0;
            } else {
                da /= length;
                dl /= length;
            }
            final double half = PATH_WIDTH_M / 2.0;
            final ScenePoint point = part.get(i);
            final PixelPoint left = mapping.toPixel(new ScenePoint(point.ahead() - half * dl,
                    point.left() + half * da));
            final PixelPoint right = mapping.toPixel(new ScenePoint(point.ahead() + half * dl,
                    point.left() - half * da));
            xy[2 * i] = left.x();
            xy[2 * i + 1] = left.y();
            xy[4 * n - 2 - 2 * i] = right.x();
            xy[4 * n - 1 - 2 * i] = right.y();
        }
        return xy;
    }

    // The path in its order from 0 m ahead on: a part that crosses 0 m is cut there, on the segment between two of
    // its points, so a path that runs behind the own vehicle's front and comes back is drawn in parts.
    private static List<List<ScenePoint>> pathParts(List<ScenePoint> points) {
        final List<List<ScenePoint>> parts = new ArrayList<>();
        List<ScenePoint> part = null;
        ScenePoint previous = null;
        for (ScenePoint point : points) {
            if (point.ahead() >= 0.0) {
                if (part == null) {
                    part = new ArrayList<>();
                    if (previous != null) {
                        part.add(atZero(previous, point));
                    }
                }
                part.add(point);
            } else if (part != null) {
                part.add(atZero(previous, point));
                parts.add(part);
                part = null;
            }
            previous = point;
        }
        if (part != null) {
            parts.add(part);
        }
        return parts;
    }

    private static ScenePoint atZero(ScenePoint from, ScenePoint to) {
        final double share = -from.ahead() / (to.ahead() - from.ahead());
        return new ScenePoint(0.0, from.left() + share * (to.left() - from.left()));
    }

    private static double clamp(double value, double low, double high) {
        return Math.max(low, Math.min(high, value));
    }
}
