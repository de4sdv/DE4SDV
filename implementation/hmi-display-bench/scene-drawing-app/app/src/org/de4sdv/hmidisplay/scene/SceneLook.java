// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The look of the scene, a start setting of the app (sceneLook = plan, road, strip or chase). The look is out of
// the model's scope (hmi_display_system.sysml, HmiDisplaySystem); no model element names these four.
package org.de4sdv.hmidisplay.scene;

public enum SceneLook {
    PLAN,
    ROAD,
    STRIP,
    CHASE;

    /** The look of the start setting sceneLook: "plan", "road", "strip" or "chase", verbatim. */
    public static SceneLook fromSetting(String value) {
        if ("plan".equals(value)) {
            return PLAN;
        }
        if ("road".equals(value)) {
            return ROAD;
        }
        if ("strip".equals(value)) {
            return STRIP;
        }
        if ("chase".equals(value)) {
            return CHASE;
        }
        throw new IllegalArgumentException("sceneLook must be plan, road, strip or chase, got "
                + (value == null ? "none" : "\"" + value + "\""));
    }
}
