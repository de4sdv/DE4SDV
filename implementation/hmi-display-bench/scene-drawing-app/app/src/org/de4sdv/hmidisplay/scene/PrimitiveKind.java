// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The closed list of what the scene view draws. There is no kind for a vehicle speed, a warning, a symbol or a time:
// the drawing core has no way to draw them. The chase look draws its own marks, never a value: the own car
// (OWN_VEHICLE), the sky and ground (BACKGROUND), the distance ticks (SCALE_TICK, SCALE_LABEL) and the vignette
// (VIGNETTE); and the lane around the scene's lane points (LANE). The other looks draw none of these but the strip
// look's scale.
package org.de4sdv.hmidisplay.scene;

public enum PrimitiveKind {
    LANE_POINT,
    PATH,
    OBJECT,
    ACTED_ON_BAR,
    ACTED_ON_LABEL,
    SCALE_TICK,
    SCALE_LABEL,
    OBJECT_OUTSIDE_RANGE,
    ACTED_ON_BAR_OUTSIDE_RANGE,
    OWN_VEHICLE,
    BACKGROUND,
    LANE,
    VIGNETTE
}
