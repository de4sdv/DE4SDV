// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// An object of the scene, DisplaySceneObject of the realization: its position and its level, 1 for the
// same lane, 2 for the adjacent lane, and any other class as the scene gives it.
package org.de4sdv.hmidisplay.scene;

public final class SceneObject {

    private final ScenePoint objectPosition;
    private final int level;

    public SceneObject(ScenePoint objectPosition, int level) {
        this.objectPosition = objectPosition;
        this.level = level;
    }

    public ScenePoint objectPosition() {
        return objectPosition;
    }

    public int level() {
        return level;
    }
}
