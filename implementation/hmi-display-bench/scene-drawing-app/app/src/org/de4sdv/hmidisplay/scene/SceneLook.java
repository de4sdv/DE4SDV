// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The look of the scene, a start setting of the app (sceneLook = plan, road or strip). The look is out of the
// model's scope (hmi_display_framing.sysml:228-233); no model element names these three.
package org.de4sdv.hmidisplay.scene;

public enum SceneLook {
    PLAN,
    ROAD,
    STRIP;

    public static SceneLook fromSetting(String value) {
        return PLAN;
    }
}
