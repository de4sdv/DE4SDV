// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The start setting sceneLook: plan, road or strip, verbatim; any other value is refused, so a start with a
// mistyped setting never draws in a look that nobody chose.
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.fail;

import org.junit.Test;

public class SceneLookTest {

    @Test
    public void theThreeSettingsReadVerbatim() {
        assertEquals(SceneLook.PLAN, SceneLook.fromSetting("plan"));
        assertEquals(SceneLook.ROAD, SceneLook.fromSetting("road"));
        assertEquals(SceneLook.STRIP, SceneLook.fromSetting("strip"));
    }

    @Test
    public void anyOtherSettingIsRefused() {
        final String[] bad = {"PLAN", "Plan", " plan", "plan ", "", "top", "plan-view", null};
        for (String value : bad) {
            try {
                SceneLook.fromSetting(value);
                fail("expected a refusal of " + (value == null ? "null" : "\"" + value + "\""));
            } catch (IllegalArgumentException expected) {
                // refused
            }
        }
    }
}
