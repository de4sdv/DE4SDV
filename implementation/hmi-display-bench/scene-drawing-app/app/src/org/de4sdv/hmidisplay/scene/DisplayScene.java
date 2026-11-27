// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// One scene as it reaches the scene drawing app, DisplaySceneMessage of the realization with the fields it
// inherits from DisplaySceneInput: the capture time, the lane points and the path points in their order, the
// objects, and, when the scene has an object that the system acts on, its distance and the speed of the
// closest object.
package org.de4sdv.hmidisplay.scene;

import java.util.Collections;
import java.util.List;

public final class DisplayScene {

    public DisplayScene(double captureTime, List<ScenePoint> lanePoints, List<ScenePoint> pathPoints,
            List<SceneObject> sceneObjects, Double actedOnObjectDistance, Double actedOnObjectSpeed) {
    }

    public double captureTime() {
        return 0.0;
    }

    public List<ScenePoint> lanePoints() {
        return Collections.emptyList();
    }

    public List<ScenePoint> pathPoints() {
        return Collections.emptyList();
    }

    public List<SceneObject> sceneObjects() {
        return Collections.emptyList();
    }

    public Double actedOnObjectDistance() {
        return null;
    }

    public Double actedOnObjectSpeed() {
        return null;
    }

    public boolean hasActedOnObject() {
        return false;
    }
}
