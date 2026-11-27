// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The mapping of one look between the scene (m) and the scene area (px), with its inverse and its range.
package org.de4sdv.hmidisplay.scene;

public final class SceneMapping {

    private SceneMapping() {}

    public static SceneMapping of(SceneLook look, int widthPx, int heightPx) {
        return new SceneMapping();
    }

    public PixelPoint toPixel(ScenePoint point) {
        return new PixelPoint(0.0, 0.0);
    }

    public ScenePoint toScene(double x, double y) {
        return new ScenePoint(0.0, 0.0);
    }

    public boolean inRange(ScenePoint point) {
        return false;
    }

    public ScenePoint clampToRange(ScenePoint point) {
        return point;
    }
}
