// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

public class LinearGradient extends Shader {
    private final String description;

    public LinearGradient(float x0, float y0, float x1, float y1, int[] colors, float[] positions,
            Shader.TileMode tile) {
        description = "linear " + x0 + " " + y0 + " " + x1 + " " + y1 + " " + colours(colors, positions) + " " + tile;
    }

    @Override
    public String describe() {
        return description;
    }
}
