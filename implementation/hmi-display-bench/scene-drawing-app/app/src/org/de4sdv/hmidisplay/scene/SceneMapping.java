// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The mapping of one look between the scene (m) and the scene area (px), with its inverse and its range. The
// drawing constants are the view's own: they say nothing of a camera, the candidate's or the simulator's.
//
// PLAN: top-down; ahead upwards from the bottom edge (ahead 0) to the top edge (160 m), left to the left of the
// centre line, -12 m on the right edge to +12 m on the left edge; both scales linear.
package org.de4sdv.hmidisplay.scene;

public final class SceneMapping {

    /** The far end of every look's range, in m ahead. */
    public static final double AHEAD_MAX_M = 160.0;
    /** The lateral end of the plan and strip looks' range, in m to either side. */
    public static final double LEFT_MAX_M = 12.0;

    private final SceneLook look;
    private final double width;
    private final double height;

    private SceneMapping(SceneLook look, int widthPx, int heightPx) {
        this.look = look;
        this.width = widthPx;
        this.height = heightPx;
    }

    public static SceneMapping of(SceneLook look, int widthPx, int heightPx) {
        if (look == null) {
            throw new IllegalArgumentException("no look");
        }
        if (widthPx <= 0 || heightPx <= 0) {
            throw new IllegalArgumentException("a scene area of " + widthPx + " x " + heightPx + " px has no pixels");
        }
        return new SceneMapping(look, widthPx, heightPx);
    }

    public SceneLook look() {
        return look;
    }

    public PixelPoint toPixel(ScenePoint point) {
        if (look == SceneLook.PLAN) {
            return new PixelPoint(width / 2.0 - point.left() * width / (2.0 * LEFT_MAX_M),
                    height - point.ahead() * height / AHEAD_MAX_M);
        }
        return new PixelPoint(0.0, 0.0);
    }

    public ScenePoint toScene(double x, double y) {
        if (look == SceneLook.PLAN) {
            return new ScenePoint((height - y) * AHEAD_MAX_M / height, (width / 2.0 - x) * 2.0 * LEFT_MAX_M / width);
        }
        return new ScenePoint(0.0, 0.0);
    }

    public boolean inRange(ScenePoint point) {
        return point.ahead() >= 0.0 && point.ahead() <= AHEAD_MAX_M
                && point.left() >= -LEFT_MAX_M && point.left() <= LEFT_MAX_M;
    }

    /** The point of the range nearest to the point, for the open mark of an object outside the range. */
    public ScenePoint clampToRange(ScenePoint point) {
        return new ScenePoint(clamp(point.ahead(), 0.0, AHEAD_MAX_M), clamp(point.left(), -LEFT_MAX_M, LEFT_MAX_M));
    }

    private static double clamp(double value, double low, double high) {
        return Math.max(low, Math.min(high, value));
    }
}
