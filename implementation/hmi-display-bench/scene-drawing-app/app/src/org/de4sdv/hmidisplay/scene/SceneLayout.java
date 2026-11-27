// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The layout of a scene: the draw list of one scene in one look for one size of the scene area. It draws only
// what the scene gives (REQ-HMI-001, REQ-HMI-002): each lane point as a point of its own, never joined; the path
// as one polyline through its points in their order; one mark per object at its position, in its level's style;
// and, exactly when the scene has an object that the system acts on, a bar across the scene at its distance and a
// label with its distance and the speed of the closest object. No mark is put on, around or in the colour of an
// object's mark for it: the scene names no object as that one. The objects come last, so no other primitive
// covers a mark. An object outside the look's range keeps its place in the list as an open mark at the range's
// edge (OBJECT_OUTSIDE_RANGE), never as a plain mark at a position its scene does not give. An acted-on distance
// outside the look's range, as below the road look's near limit, is treated the same way: one bar of its own kind
// (ACTED_ON_BAR_OUTSIDE_RANGE) at the range's nearest edge, with the label as usual, and no plain bar.
//
// Sizes are fractions of the shorter side of the area; a mark's size is a fixed symbol size that carries no
// meaning (no vehicle size, no box).
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.List;

public final class SceneLayout {

    static final double LANE_POINT_RADIUS = 0.005;
    static final double PATH_WIDTH = 0.005;
    static final double MARK_RADIUS = 0.014;
    static final double BAR_WIDTH = 0.006;
    static final double TEXT_SIZE = 0.04;
    static final double LABEL_GAP = 0.02;
    static final double LABEL_X = 0.8;
    static final double TICK_LENGTH = 0.03;
    static final double TICK_WIDTH = 0.003;
    /** The distances of the strip look's scale, in m. */
    static final double[] SCALE_M = {0.0, 50.0, 100.0, 150.0};

    private SceneLayout() {}

    /**
     * The draw list in a look with the palette of the start setting scenePalette: the chase look draws in it (and
     * refuses none); the plan, road and strip looks draw in ScenePalette's colours whatever it says.
     */
    public static DrawList layout(DisplayScene scene, SceneLook look, ChasePalette palette, int widthPx,
            int heightPx) {
        final SceneMapping mapping = SceneMapping.of(look, widthPx, heightPx);
        if (look != SceneLook.CHASE) {
            return layout(scene, look, widthPx, heightPx);
        }
        if (palette == null) {
            throw new IllegalArgumentException("the chase look draws in a palette (scenePalette): none given");
        }
        return ChaseLayout.layout(scene, palette, mapping, widthPx, heightPx);
    }

    public static DrawList layout(DisplayScene scene, SceneLook look, int widthPx, int heightPx) {
        final SceneMapping mapping = SceneMapping.of(look, widthPx, heightPx);
        if (look == SceneLook.CHASE) {
            throw new IllegalArgumentException("the chase look draws in a palette (scenePalette): none given");
        }
        final double unit = Math.min(widthPx, heightPx);
        final List<Primitive> out = new ArrayList<>();
        final boolean road = look == SceneLook.ROAD;
        for (ScenePoint point : scene.lanePoints()) {
            if (road && point.ahead() < SceneMapping.ROAD_NEAR_M) {
                continue; // below the bottom edge of the road look
            }
            out.add(new Primitive(PrimitiveKind.LANE_POINT, ScenePalette.LANE_POINT, xy(mapping.toPixel(point)), 0, "",
                    LANE_POINT_RADIUS * unit));
        }
        for (List<ScenePoint> part : pathParts(scene.pathPoints(), road)) {
            final double[] path = new double[2 * part.size()];
            int i = 0;
            for (ScenePoint point : part) {
                final PixelPoint pixel = mapping.toPixel(point);
                path[i++] = pixel.x();
                path[i++] = pixel.y();
            }
            out.add(new Primitive(PrimitiveKind.PATH, ScenePalette.PATH, path, 0, "", PATH_WIDTH * unit));
        }
        final boolean strip = look == SceneLook.STRIP;
        final double stripTop = SceneMapping.STRIP_TOP * heightPx;
        final double stripBottom = SceneMapping.STRIP_BOTTOM * heightPx;
        if (strip) {
            for (double metres : SCALE_M) {
                final double x = mapping.toPixel(new ScenePoint(metres, 0.0)).x();
                final double tickEnd = stripBottom + TICK_LENGTH * unit;
                out.add(new Primitive(PrimitiveKind.SCALE_TICK, ScenePalette.SCALE,
                        new double[] {x, stripBottom, x, tickEnd}, 0, "", TICK_WIDTH * unit));
                out.add(new Primitive(PrimitiveKind.SCALE_LABEL, ScenePalette.SCALE,
                        new double[] {x, tickEnd + TEXT_SIZE * unit}, 0, (long) metres + " m", TEXT_SIZE * unit));
            }
        }
        if (scene.hasActedOnObject()) {
            final double distance = scene.actedOnObjectDistance();
            final String text = ActedOnLabel.distanceText(distance) + "  "
                    + ActedOnLabel.speedText(scene.actedOnObjectSpeed());
            // A distance outside the look's range (the road look below its near limit) gets an outside-range bar
            // at the range's nearest edge, never a plain bar at a distance its scene does not give.
            final ScenePoint given = new ScenePoint(distance, 0.0);
            final boolean barInRange = mapping.inRange(given);
            final ScenePoint barAt = barInRange ? given : mapping.clampToRange(given);
            final PrimitiveKind barKind = barInRange ? PrimitiveKind.ACTED_ON_BAR
                    : PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE;
            final double[] label;
            if (strip) {
                final double x = mapping.toPixel(barAt).x();
                out.add(new Primitive(barKind, ScenePalette.ACTED_ON, new double[] {x, stripTop, x, stripBottom}, 0,
                        "", BAR_WIDTH * unit));
                label = new double[] {Math.max(0.2 * widthPx, Math.min(0.8 * widthPx, x)),
                    stripTop - LABEL_GAP * unit};
            } else {
                final double barY = mapping.toPixel(barAt).y();
                out.add(new Primitive(barKind, ScenePalette.ACTED_ON, new double[] {0.0, barY, widthPx, barY}, 0, "",
                        BAR_WIDTH * unit));
                label = new double[] {LABEL_X * widthPx, Math.min(barY, heightPx) - LABEL_GAP * unit};
            }
            out.add(new Primitive(PrimitiveKind.ACTED_ON_LABEL, ScenePalette.ACTED_ON, label, 0, text,
                    TEXT_SIZE * unit));
        }
        for (SceneObject object : scene.sceneObjects()) {
            final ScenePoint position = object.objectPosition();
            final boolean inRange = mapping.inRange(position);
            final ScenePoint at = inRange ? position : mapping.clampToRange(position);
            final int level = object.level();
            out.add(new Primitive(inRange ? PrimitiveKind.OBJECT : PrimitiveKind.OBJECT_OUTSIDE_RANGE,
                    ScenePalette.forLevel(level), xy(mapping.toPixel(at)), level,
                    level == 1 || level == 2 ? "" : Integer.toString(level), MARK_RADIUS * unit));
        }
        return new DrawList(out);
    }

    // The path in its order. The road look draws it from its near limit on: a part that crosses the near limit is
    // cut there, on the segment between two points of the path, so a path that leaves the ground plane and comes
    // back is drawn in parts.
    private static List<List<ScenePoint>> pathParts(List<ScenePoint> points, boolean road) {
        final List<List<ScenePoint>> parts = new ArrayList<>();
        if (!road) {
            if (!points.isEmpty()) {
                parts.add(points);
            }
            return parts;
        }
        List<ScenePoint> part = null;
        ScenePoint previous = null;
        for (ScenePoint point : points) {
            if (point.ahead() >= SceneMapping.ROAD_NEAR_M) {
                if (part == null) {
                    part = new ArrayList<>();
                    if (previous != null) {
                        part.add(atNearLimit(previous, point));
                    }
                }
                part.add(point);
            } else if (part != null) {
                part.add(atNearLimit(previous, point));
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

    private static ScenePoint atNearLimit(ScenePoint from, ScenePoint to) {
        final double share = (SceneMapping.ROAD_NEAR_M - from.ahead()) / (to.ahead() - from.ahead());
        return new ScenePoint(SceneMapping.ROAD_NEAR_M, from.left() + share * (to.left() - from.left()));
    }

    private static double[] xy(PixelPoint point) {
        return new double[] {point.x(), point.y()};
    }
}
