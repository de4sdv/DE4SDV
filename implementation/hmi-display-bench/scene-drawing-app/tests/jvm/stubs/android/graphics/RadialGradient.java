// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

public class RadialGradient extends Shader {
    private final String description;

    public RadialGradient(float centerX, float centerY, float radius, int[] colors, float[] stops,
            Shader.TileMode tileMode) {
        description = "radial " + centerX + " " + centerY + " " + radius + " " + colours(colors, stops) + " "
                + tileMode;
    }

    @Override
    public String describe() {
        return description;
    }
}
