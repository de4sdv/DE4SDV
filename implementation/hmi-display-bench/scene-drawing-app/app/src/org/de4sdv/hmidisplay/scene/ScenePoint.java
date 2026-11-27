// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// A position in the scene, DisplayScenePoint of the realization: its distance ahead of the vehicle and
// its distance to the left of the vehicle, in m.
package org.de4sdv.hmidisplay.scene;

public final class ScenePoint {

    private final double ahead;
    private final double left;

    public ScenePoint(double ahead, double left) {
        this.ahead = ahead;
        this.left = left;
    }

    public double ahead() {
        return ahead;
    }

    public double left() {
        return left;
    }
}
