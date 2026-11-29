// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Android-free decoder and monotonicity reducer converting wire DisplaySceneMessage fields
// (de4sdv.hmi.v1.DisplaySceneMessage) into validated DisplayScene instances.
package org.de4sdv.hmidisplay.ivi;

import org.de4sdv.hmidisplay.scene.DisplayScene;
import org.de4sdv.hmidisplay.scene.SceneObject;
import org.de4sdv.hmidisplay.scene.ScenePoint;

import java.util.ArrayList;
import java.util.List;

public final class SceneMessageMapper {

    public static final int EXPECTED_SCHEMA_VERSION = 1;
    public static final int LANE_POINTS_MAX = 128;
    public static final int PATH_POINTS_MAX = 64;
    public static final int SCENE_OBJECTS_MAX = 32;

    private long lastAcceptedCaptureMs = -1L;
    private long lastAcceptedSequence = 0L;
    private long acceptedCount = 0L;
    private long refusedCount = 0L;

    public static final class Outcome {
        private final boolean accepted;
        private final DisplayScene scene;
        private final String refusalReason;
        private final long sequence;
        private final long captureTimeSimMs;

        private Outcome(boolean accepted, DisplayScene scene, String refusalReason,
                long sequence, long captureTimeSimMs) {
            this.accepted = accepted;
            this.scene = scene;
            this.refusalReason = refusalReason;
            this.sequence = sequence;
            this.captureTimeSimMs = captureTimeSimMs;
        }

        public boolean accepted() {
            return accepted;
        }

        public DisplayScene scene() {
            return scene;
        }

        public String refusalReason() {
            return refusalReason;
        }

        public long sequence() {
            return sequence;
        }

        public long captureTimeSimMs() {
            return captureTimeSimMs;
        }
    }

    public synchronized Outcome accept(
            int schemaVersion,
            long sequence,
            long captureTimeSimMs,
            List<Float> laneAheadM,
            List<Float> laneLeftM,
            List<Float> pathAheadM,
            List<Float> pathLeftM,
            List<Float> objectAheadM,
            List<Float> objectLeftM,
            List<Integer> objectLevel,
            int hasActedOn,
            float actedOnDistanceM,
            float actedOnSpeedMps) {
        if (schemaVersion != EXPECTED_SCHEMA_VERSION) {
            return refuse("unsupported schema_version " + schemaVersion, sequence, captureTimeSimMs);
        }
        if (sequence < 1L) {
            return refuse("sequence must be >= 1, got " + sequence, sequence, captureTimeSimMs);
        }
        if (captureTimeSimMs < 0L) {
            return refuse("negative capture_time_sim_ms " + captureTimeSimMs, sequence, captureTimeSimMs);
        }
        if (lastAcceptedCaptureMs >= 0L && captureTimeSimMs <= lastAcceptedCaptureMs) {
            return refuse("capture_time_sim_ms not strictly increasing: "
                    + captureTimeSimMs + " <= " + lastAcceptedCaptureMs, sequence, captureTimeSimMs);
        }
        if (laneAheadM == null || laneLeftM == null || laneAheadM.size() != laneLeftM.size()) {
            return refuse("lane array mismatch", sequence, captureTimeSimMs);
        }
        if (laneAheadM.size() > LANE_POINTS_MAX) {
            return refuse("lane point count exceeds " + LANE_POINTS_MAX, sequence, captureTimeSimMs);
        }
        if (pathAheadM == null || pathLeftM == null || pathAheadM.size() != pathLeftM.size()) {
            return refuse("path array mismatch", sequence, captureTimeSimMs);
        }
        if (pathAheadM.size() > PATH_POINTS_MAX) {
            return refuse("path point count exceeds " + PATH_POINTS_MAX, sequence, captureTimeSimMs);
        }
        if (objectAheadM == null || objectLeftM == null || objectLevel == null
                || objectAheadM.size() != objectLeftM.size()
                || objectAheadM.size() != objectLevel.size()) {
            return refuse("object array mismatch", sequence, captureTimeSimMs);
        }
        if (objectAheadM.size() > SCENE_OBJECTS_MAX) {
            return refuse("object count exceeds " + SCENE_OBJECTS_MAX, sequence, captureTimeSimMs);
        }
        if (hasActedOn != 0 && hasActedOn != 1) {
            return refuse("has_acted_on must be 0 or 1, got " + hasActedOn, sequence, captureTimeSimMs);
        }

        final List<ScenePoint> lanePoints = new ArrayList<>(laneAheadM.size());
        for (int i = 0; i < laneAheadM.size(); i++) {
            final Float a = laneAheadM.get(i);
            final Float l = laneLeftM.get(i);
            if (a == null || l == null || !Float.isFinite(a) || !Float.isFinite(l)) {
                return refuse("non-finite lane point at index " + i, sequence, captureTimeSimMs);
            }
            lanePoints.add(new ScenePoint(a.doubleValue(), l.doubleValue()));
        }

        final List<ScenePoint> pathPoints = new ArrayList<>(pathAheadM.size());
        for (int i = 0; i < pathAheadM.size(); i++) {
            final Float a = pathAheadM.get(i);
            final Float l = pathLeftM.get(i);
            if (a == null || l == null || !Float.isFinite(a) || !Float.isFinite(l)) {
                return refuse("non-finite path point at index " + i, sequence, captureTimeSimMs);
            }
            pathPoints.add(new ScenePoint(a.doubleValue(), l.doubleValue()));
        }

        final List<SceneObject> sceneObjects = new ArrayList<>(objectAheadM.size());
        for (int i = 0; i < objectAheadM.size(); i++) {
            final Float a = objectAheadM.get(i);
            final Float l = objectLeftM.get(i);
            final Integer lvl = objectLevel.get(i);
            if (a == null || l == null || lvl == null || !Float.isFinite(a) || !Float.isFinite(l)) {
                return refuse("invalid scene object at index " + i, sequence, captureTimeSimMs);
            }
            sceneObjects.add(new SceneObject(new ScenePoint(a.doubleValue(), l.doubleValue()), lvl));
        }

        final Double actedDist;
        final Double actedSpeed;
        if (hasActedOn == 1) {
            if (!Float.isFinite(actedOnDistanceM) || !Float.isFinite(actedOnSpeedMps)) {
                return refuse("non-finite acted-on values", sequence, captureTimeSimMs);
            }
            if (!(actedOnDistanceM >= 0.0f && actedOnDistanceM < DisplayScene.ACTED_ON_DISTANCE_LIMIT_M)) {
                return refuse("acted_on_distance_m out of [0, 150): " + actedOnDistanceM,
                        sequence, captureTimeSimMs);
            }
            actedDist = (double) actedOnDistanceM;
            actedSpeed = (double) actedOnSpeedMps;
        } else {
            actedDist = null;
            actedSpeed = null;
        }

        final DisplayScene scene = new DisplayScene(
                captureTimeSimMs / 1000.0,
                lanePoints,
                pathPoints,
                sceneObjects,
                actedDist,
                actedSpeed);
        lastAcceptedCaptureMs = captureTimeSimMs;
        lastAcceptedSequence = sequence;
        acceptedCount++;
        return new Outcome(true, scene, null, sequence, captureTimeSimMs);
    }

    private Outcome refuse(String reason, long sequence, long captureTimeSimMs) {
        refusedCount++;
        return new Outcome(false, null, reason, sequence, captureTimeSimMs);
    }

    public synchronized long acceptedCount() {
        return acceptedCount;
    }

    public synchronized long refusedCount() {
        return refusedCount;
    }

    public synchronized long lastAcceptedCaptureMs() {
        return lastAcceptedCaptureMs;
    }

    public synchronized long lastAcceptedSequence() {
        return lastAcceptedSequence;
    }
}
