// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// One scene as it reaches the scene drawing app, DisplaySceneMessage of the realization with the fields it
// inherits from DisplaySceneInput: the capture time, the lane points and the path points in their order, the
// objects, and, when the scene has an object that the system acts on, its distance and the speed of the
// closest object.
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public final class DisplayScene {

    /** The object that the system acts on lies below 150 m; a scene whose closest object lies at 150 m has none. */
    public static final double ACTED_ON_DISTANCE_LIMIT_M = 150.0;

    private final double captureTime;
    private final List<ScenePoint> lanePoints;
    private final List<ScenePoint> pathPoints;
    private final List<SceneObject> sceneObjects;
    private final Double actedOnObjectDistance;
    private final Double actedOnObjectSpeed;

    public DisplayScene(double captureTime, List<ScenePoint> lanePoints, List<ScenePoint> pathPoints,
            List<SceneObject> sceneObjects, Double actedOnObjectDistance, Double actedOnObjectSpeed) {
        if ((actedOnObjectDistance == null) != (actedOnObjectSpeed == null)) {
            throw new IllegalArgumentException("the acted-on distance and speed come together or not at all");
        }
        if (actedOnObjectDistance != null
                && !(actedOnObjectDistance >= 0.0 && actedOnObjectDistance < ACTED_ON_DISTANCE_LIMIT_M)) {
            throw new IllegalArgumentException("the acted-on distance must be at least 0 m and below 150 m, got "
                    + actedOnObjectDistance);
        }
        this.captureTime = captureTime;
        this.lanePoints = Collections.unmodifiableList(new ArrayList<>(lanePoints));
        this.pathPoints = Collections.unmodifiableList(new ArrayList<>(pathPoints));
        this.sceneObjects = Collections.unmodifiableList(new ArrayList<>(sceneObjects));
        this.actedOnObjectDistance = actedOnObjectDistance;
        this.actedOnObjectSpeed = actedOnObjectSpeed;
    }

    public double captureTime() {
        return captureTime;
    }

    public List<ScenePoint> lanePoints() {
        return lanePoints;
    }

    public List<ScenePoint> pathPoints() {
        return pathPoints;
    }

    public List<SceneObject> sceneObjects() {
        return sceneObjects;
    }

    public Double actedOnObjectDistance() {
        return actedOnObjectDistance;
    }

    public Double actedOnObjectSpeed() {
        return actedOnObjectSpeed;
    }

    public boolean hasActedOnObject() {
        return actedOnObjectDistance != null;
    }
}
