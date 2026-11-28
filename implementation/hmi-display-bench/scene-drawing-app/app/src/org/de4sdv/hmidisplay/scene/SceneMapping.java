// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The mapping of one look between the scene (m) and the scene area (px), with its inverse and its range. The
// drawing constants are the view's own: they say nothing of a camera, the candidate's or the simulator's.
//
// PLAN: top-down; ahead upwards from the bottom edge (ahead 0) to the top edge (160 m), left to the left of the
// centre line, -12 m on the right edge to +12 m on the left edge; both scales linear.
//
// ROAD: the ground plane in perspective, seen from an eye 3 m above the vehicle's origin, with the horizon row at a
// quarter of the height and a focal length that puts 5 m ahead, the near limit, on the bottom edge:
// f = 0.75 x height x 5 / 3 px; y = horizon row + f x 3 / ahead; x = width / 2 - f x left / ahead. Its range runs
// from the near limit to 160 m ahead, and to either side as far as the area's edges reach at that distance.
//
// STRIP: a lane strip across the area; ahead along it from 5 % (0 m) to 95 % (160 m) of the width, left compressed
// linearly to the strip, +12 m on its top edge at 30 % of the height to -12 m on its bottom edge at 70 %.
//
// CHASE: the ground plane seen from a camera CHASE_BEHIND_M behind the vehicle's front (ahead 0) and CHASE_HEIGHT_M
// above the ground, pitched down by t = tan(pitch) = CHASE_PITCH_TAN, focal length f = CHASE_FOCAL x height px,
// its axis through the area's centre. With D = ahead + 12 m: y = H / 2 + f (5 - t D) / (D + 5 t) and
// x = W / 2 - f sqrt(1 + t^2) left / (D + 5 t). Its range runs from 0 m to 160 m ahead, and to either side as far as
// the area's edges reach at that distance.
package org.de4sdv.hmidisplay.scene;

public final class SceneMapping {

    /** The far end of every look's range, in m ahead. */
    public static final double AHEAD_MAX_M = 160.0;
    /** The lateral end of the plan and strip looks' range, in m to either side. */
    public static final double LEFT_MAX_M = 12.0;
    /** The road look's near limit, in m ahead: nearer ground lies below the area's bottom edge. */
    public static final double ROAD_NEAR_M = 5.0;
    /** The road look's eye height above the ground, in m. */
    public static final double ROAD_EYE_HEIGHT_M = 3.0;
    /** The road look's horizon row, as a fraction of the area's height from its top edge. */
    public static final double ROAD_HORIZON_ROW = 0.25;
    /** The strip look's start (0 m) and end (160 m), as fractions of the area's width. */
    public static final double STRIP_START = 0.05;
    public static final double STRIP_END = 0.95;
    /** The strip look's top edge (+12 m) and bottom edge (-12 m), as fractions of the area's height. */
    public static final double STRIP_TOP = 0.3;
    public static final double STRIP_BOTTOM = 0.7;
    /** The chase look's camera: its distance behind the vehicle's front (ahead 0) and its height, in m. */
    public static final double CHASE_BEHIND_M = 12.0;
    public static final double CHASE_HEIGHT_M = 5.0;
    /** The tangent of the chase camera's pitch down from the horizontal. */
    public static final double CHASE_PITCH_TAN = 0.2;
    /** The chase camera's focal length, as a fraction of the area's height. */
    public static final double CHASE_FOCAL = 1.5;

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
        if (look == SceneLook.ROAD) {
            final double focal = roadFocalLengthPx();
            return new PixelPoint(width / 2.0 - focal * point.left() / point.ahead(),
                    ROAD_HORIZON_ROW * height + focal * ROAD_EYE_HEIGHT_M / point.ahead());
        }
        if (look == SceneLook.CHASE) {
            final double depth = chaseDepth(point.ahead());
            return new PixelPoint(width / 2.0 - chaseFocalPx() * chaseSecant() * point.left() / depth,
                    height / 2.0 + chaseFocalPx() * (CHASE_HEIGHT_M - (point.ahead() + CHASE_BEHIND_M)
                            * CHASE_PITCH_TAN) / depth);
        }
        return new PixelPoint(STRIP_START * width + point.ahead() * stripPxPerMetreAhead(),
                stripCentreRow() - point.left() * stripPxPerMetreLeft());
    }

    public ScenePoint toScene(double x, double y) {
        if (look == SceneLook.PLAN) {
            return new ScenePoint((height - y) * AHEAD_MAX_M / height, (width / 2.0 - x) * 2.0 * LEFT_MAX_M / width);
        }
        if (look == SceneLook.ROAD) {
            final double focal = roadFocalLengthPx();
            final double ahead = focal * ROAD_EYE_HEIGHT_M / (y - ROAD_HORIZON_ROW * height);
            return new ScenePoint(ahead, (width / 2.0 - x) * ahead / focal);
        }
        if (look == SceneLook.CHASE) {
            final double u = (y - height / 2.0) / chaseFocalPx();
            final double behind = CHASE_HEIGHT_M * (1.0 - u * CHASE_PITCH_TAN) / (u + CHASE_PITCH_TAN);
            final double ahead = behind - CHASE_BEHIND_M;
            return new ScenePoint(ahead, (width / 2.0 - x) / chasePxPerMetre(ahead));
        }
        return new ScenePoint((x - STRIP_START * width) / stripPxPerMetreAhead(),
                (stripCentreRow() - y) / stripPxPerMetreLeft());
    }

    private double stripPxPerMetreAhead() {
        return (STRIP_END - STRIP_START) * width / AHEAD_MAX_M;
    }

    private double stripPxPerMetreLeft() {
        return (STRIP_BOTTOM - STRIP_TOP) * height / (2.0 * LEFT_MAX_M);
    }

    private double stripCentreRow() {
        return (STRIP_TOP + STRIP_BOTTOM) / 2.0 * height;
    }

    /** The road look's focal length in px: 5 m ahead lies on the bottom edge. */
    public double roadFocalLengthPx() {
        return (1.0 - ROAD_HORIZON_ROW) * height * ROAD_NEAR_M / ROAD_EYE_HEIGHT_M;
    }

    public double chaseFocalPx() {
        return CHASE_FOCAL * height;
    }

    /** Skeleton: the ground projection of the current camera, {x, y, depth}; the height above ground is ignored. */
    public double[] chaseProject(double ahead, double left, double up) {
        final PixelPoint pixel = toPixel(new ScenePoint(ahead, left));
        return new double[] {pixel.x(), pixel.y(), chaseDepth(ahead)};
    }

    // 1 / cos(pitch)
    private static double chaseSecant() {
        return Math.sqrt(1.0 + CHASE_PITCH_TAN * CHASE_PITCH_TAN);
    }

    // The depth of a ground point ahead, along the camera's axis, times 1 / cos(pitch): D + h x tan(pitch)
    private static double chaseDepth(double ahead) {
        return ahead + CHASE_BEHIND_M + CHASE_HEIGHT_M * CHASE_PITCH_TAN;
    }

    /** The chase look's horizon row: H / 2 - f x tan(pitch). */
    public double chaseHorizonRow() {
        return height / 2.0 - chaseFocalPx() * CHASE_PITCH_TAN;
    }

    /** The chase look's scale across at a distance ahead, in px per m: f / cos(pitch) / (D + h x tan(pitch)). */
    public double chasePxPerMetre(double ahead) {
        return chaseFocalPx() * chaseSecant() / chaseDepth(ahead);
    }

    public boolean inRange(ScenePoint point) {
        if (look == SceneLook.CHASE) {
            if (!(point.ahead() >= 0.0 && point.ahead() <= AHEAD_MAX_M)) {
                return false;
            }
            final double halfWidth = width / 2.0 / chasePxPerMetre(point.ahead());
            return point.left() >= -halfWidth && point.left() <= halfWidth;
        }
        if (look == SceneLook.ROAD) {
            final double halfWidth = roadHalfWidthM(point.ahead());
            return point.ahead() >= ROAD_NEAR_M && point.ahead() <= AHEAD_MAX_M
                    && point.left() >= -halfWidth && point.left() <= halfWidth;
        }
        return point.ahead() >= 0.0 && point.ahead() <= AHEAD_MAX_M
                && point.left() >= -LEFT_MAX_M && point.left() <= LEFT_MAX_M;
    }

    /** The point of the range nearest to the point, for the open mark of an object outside the range. */
    public ScenePoint clampToRange(ScenePoint point) {
        if (look == SceneLook.CHASE) {
            final double ahead = clamp(point.ahead(), 0.0, AHEAD_MAX_M);
            final double halfWidth = width / 2.0 / chasePxPerMetre(ahead);
            return new ScenePoint(ahead, clamp(point.left(), -halfWidth, halfWidth));
        }
        if (look == SceneLook.ROAD) {
            final double ahead = clamp(point.ahead(), ROAD_NEAR_M, AHEAD_MAX_M);
            final double halfWidth = roadHalfWidthM(ahead);
            return new ScenePoint(ahead, clamp(point.left(), -halfWidth, halfWidth));
        }
        return new ScenePoint(clamp(point.ahead(), 0.0, AHEAD_MAX_M), clamp(point.left(), -LEFT_MAX_M, LEFT_MAX_M));
    }

    private double roadHalfWidthM(double ahead) {
        return width / 2.0 * ahead / roadFocalLengthPx();
    }

    private static double clamp(double value, double low, double high) {
        return Math.max(low, Math.min(high, value));
    }
}
