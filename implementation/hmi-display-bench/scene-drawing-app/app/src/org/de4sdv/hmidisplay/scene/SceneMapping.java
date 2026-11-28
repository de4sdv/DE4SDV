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
// CHASE: the camera of the lead's chase2 mockups (render.js, proj): CHASE_BEHIND_M behind the own car's rear, which
// lies CHASE_CAR_LENGTH_M behind its front (ahead 0), CHASE_HEIGHT_M above the ground, pitched down by
// CHASE_PITCH_DEG, with the focal length F = CHASE_FOCAL x H px and the principal point (W / 2, CHASE_CENTRE_ROW x H).
// A point (ahead a, left l, up z): d = a + 24.5 m, h = z - 9 m, depth = d cos(pitch) - h sin(pitch),
// up = d sin(pitch) + h cos(pitch), x = W / 2 - F l / depth, y = cy - F up / depth. Its range runs from 0 m to 160 m
// ahead, and to either side as far as the area's edges reach at that distance.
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
    /** The chase look's own car: its nominal length, in m; its rear lies that far behind ahead 0. */
    public static final double CHASE_CAR_LENGTH_M = 4.5;
    /** The chase camera: its distance behind the own car's rear and its height above the ground, in m. */
    public static final double CHASE_BEHIND_M = 20.0;
    public static final double CHASE_HEIGHT_M = 9.0;
    /** The chase camera's pitch down from the horizontal, in degrees. */
    public static final double CHASE_PITCH_DEG = 22.0;
    /** The chase camera's focal length and principal point's row, as fractions of the area's height: 1500 px and
     *  row 596 at 720 px. */
    public static final double CHASE_FOCAL = 1500.0 / 720.0;
    public static final double CHASE_CENTRE_ROW = 596.0 / 720.0;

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
            final double[] p = chaseProject(point.ahead(), point.left(), 0.0);
            return new PixelPoint(p[0], p[1]);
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
            // a ground point: u = (cy - y) / F = (d sin - H cos) / (d cos + H sin), so d = H (cos + u sin) / (sin - u cos)
            final double u = (CHASE_CENTRE_ROW * height - y) / chaseFocalPx();
            final double d = CHASE_HEIGHT_M * (COS + u * SIN) / (SIN - u * COS);
            final double depth = d * COS + CHASE_HEIGHT_M * SIN;
            return new ScenePoint(d - CHASE_CAR_LENGTH_M - CHASE_BEHIND_M, (width / 2.0 - x) * depth / chaseFocalPx());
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

    private static final double SIN = Math.sin(Math.toRadians(CHASE_PITCH_DEG));
    private static final double COS = Math.cos(Math.toRadians(CHASE_PITCH_DEG));

    /** The chase camera's focal length in px: 1500 px at a height of 720 px. */
    public double chaseFocalPx() {
        return CHASE_FOCAL * height;
    }

    /**
     * The chase camera's projection of a point ahead, to the left and up from the ground, in m: {x, y, depth}, x and
     * y in px of the area, the depth along the camera's axis in m (render.js, proj).
     */
    public double[] chaseProject(double ahead, double left, double up) {
        final double d = ahead + CHASE_CAR_LENGTH_M + CHASE_BEHIND_M;
        final double h = up - CHASE_HEIGHT_M;
        final double depth = d * COS - h * SIN;
        final double rise = d * SIN + h * COS;
        return new double[] {width / 2.0 - chaseFocalPx() * left / depth,
            CHASE_CENTRE_ROW * height - chaseFocalPx() * rise / depth, depth};
    }

    /** The chase look's horizon row: cy - F tan(pitch); above the area's top edge at this camera. */
    public double chaseHorizonRow() {
        return CHASE_CENTRE_ROW * height - chaseFocalPx() * SIN / COS;
    }

    /** The chase look's scale across at a ground point ahead, in px per m: F / depth. */
    public double chasePxPerMetre(double ahead) {
        return chaseFocalPx() / chaseProject(ahead, 0.0, 0.0)[2];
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
