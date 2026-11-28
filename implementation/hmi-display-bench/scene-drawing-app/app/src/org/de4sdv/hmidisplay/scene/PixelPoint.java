// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// A position in the scene area, in px from its top left corner.
package org.de4sdv.hmidisplay.scene;

public final class PixelPoint {

    private final double x;
    private final double y;

    public PixelPoint(double x, double y) {
        this.x = x;
        this.y = y;
    }

    public double x() {
        return x;
    }

    public double y() {
        return y;
    }
}
