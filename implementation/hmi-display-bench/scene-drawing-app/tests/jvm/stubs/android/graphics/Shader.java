// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

public class Shader {
    public enum TileMode { CLAMP, REPEAT, MIRROR }

    /** Not a platform method: what the recording canvas writes for the shader. */
    public String describe() {
        return "shader";
    }

    static String colours(int[] colors, float[] positions) {
        final StringBuilder out = new StringBuilder("[");
        for (int i = 0; i < colors.length; i++) {
            out.append(i == 0 ? "" : " ").append(String.format("%08x", colors[i]));
        }
        out.append("] [");
        if (positions == null) {
            out.append("null");
        } else {
            for (int i = 0; i < positions.length; i++) {
                out.append(i == 0 ? "" : " ").append(positions[i]);
            }
        }
        return out.append(']').toString();
    }
}
