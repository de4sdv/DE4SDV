// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

public class Path {
    private final StringBuilder ops = new StringBuilder();

    public void moveTo(float x, float y) {
        ops.append(ops.length() == 0 ? "" : " ").append("M ").append(x).append(' ').append(y);
    }

    public void lineTo(float x, float y) {
        ops.append(" L ").append(x).append(' ').append(y);
    }

    public void close() {
        ops.append(" Z");
    }

    /** Not a platform method: the recording canvas reads the path's operations. */
    public String recordedOps() {
        return ops.toString();
    }
}
