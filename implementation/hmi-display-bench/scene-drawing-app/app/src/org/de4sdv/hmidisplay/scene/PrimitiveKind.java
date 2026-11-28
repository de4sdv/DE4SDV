// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The closed list of what the scene view draws. There is no kind for a vehicle speed, a warning, a symbol or a time:
// the drawing core has no way to draw them. The chase look draws one look mark of the own vehicle (OWN_VEHICLE) and
// its background rows (BACKGROUND), never a value; the other looks draw neither.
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
