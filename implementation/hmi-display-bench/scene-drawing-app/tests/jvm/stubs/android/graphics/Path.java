// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

public class Path {
    public enum Direction { CW, CCW }

    private final StringBuilder ops = new StringBuilder();

    public void moveTo(float x, float y) {
        ops.append(ops.length() == 0 ? "" : " ").append("M ").append(x).append(' ').append(y);
    }

    public void lineTo(float x, float y) {
        ops.append(" L ").append(x).append(' ').append(y);
    }

    public void quadTo(float x1, float y1, float x2, float y2) {
        ops.append(" Q ").append(x1).append(' ').append(y1).append(' ').append(x2).append(' ').append(y2);
    }

    public void cubicTo(float x1, float y1, float x2, float y2, float x3, float y3) {
        ops.append(" C ").append(x1).append(' ').append(y1).append(' ').append(x2).append(' ').append(y2)
                .append(' ').append(x3).append(' ').append(y3);
    }

    public void addOval(float left, float top, float right, float bottom, Direction dir) {
        ops.append(ops.length() == 0 ? "" : " ").append("O ").append(left).append(' ').append(top).append(' ')
                .append(right).append(' ').append(bottom).append(' ').append(dir);
    }

    public void addRoundRect(float left, float top, float right, float bottom, float rx, float ry, Direction dir) {
        ops.append(ops.length() == 0 ? "" : " ").append("R ").append(left).append(' ').append(top).append(' ')
                .append(right).append(' ').append(bottom).append(' ').append(rx).append(' ').append(ry).append(' ')
                .append(dir);
    }

    public void close() {
        ops.append(" Z");
    }

    /** Not a platform method: the recording canvas reads the path's operations. */
    public String recordedOps() {
        return ops.toString();
    }
}
