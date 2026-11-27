// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// One element of a draw list.
package org.de4sdv.hmidisplay.scene;

public final class Primitive {

    Primitive(PrimitiveKind kind, int color, double[] xy, int level, String text, double size) {
    }

    public PrimitiveKind kind() {
        return null;
    }

    public int color() {
        return 0;
    }

    public int pointCount() {
        return 0;
    }

    public double x(int index) {
        return 0.0;
    }

    public double y(int index) {
        return 0.0;
    }

    public int level() {
        return 0;
    }

    public String text() {
        return "";
    }

    public double size() {
        return 0.0;
    }
}
