// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The scene as the drawing core holds it: DisplaySceneMessage and DisplaySceneInput field for field
// (hmi_display_physical_software_realization.sysml, DisplaySceneMessage;
//  hmi_display_functional_architecture.sysml, DisplaySceneInput).
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.junit.Test;

public class DisplaySceneTest {

    @Test
    public void aSceneKeepsItsFields() {
        final List<ScenePoint> lanes = new ArrayList<>(Arrays.asList(new ScenePoint(5.0, 1.75),
                new ScenePoint(15.0, -1.75)));
        final List<ScenePoint> path = new ArrayList<>(Arrays.asList(new ScenePoint(2.0, 0.0),
                new ScenePoint(4.0, 0.1), new ScenePoint(6.0, 0.3)));
        final List<SceneObject> objects = new ArrayList<>(Arrays.asList(
                new SceneObject(new ScenePoint(18.4, 0.2), 1), new SceneObject(new ScenePoint(35.0, 3.5), 2),
                new SceneObject(new ScenePoint(60.0, -7.0), 3)));
        final DisplayScene scene = new DisplayScene(100.1, lanes, path, objects, 18.4, -2.6);
        assertEquals("captureTime", 100.1, scene.captureTime(), 0.0);
        lanes.clear();
        path.clear();
        objects.clear();
        assertEquals("lane points kept after the caller's list changed", 2, scene.lanePoints().size());
        assertEquals(5.0, scene.lanePoints().get(0).ahead(), 0.0);
        assertEquals(1.75, scene.lanePoints().get(0).left(), 0.0);
        assertEquals(-1.75, scene.lanePoints().get(1).left(), 0.0);
        assertEquals("path points kept in their order", 3, scene.pathPoints().size());
        assertEquals(2.0, scene.pathPoints().get(0).ahead(), 0.0);
        assertEquals(0.1, scene.pathPoints().get(1).left(), 0.0);
        assertEquals(6.0, scene.pathPoints().get(2).ahead(), 0.0);
        assertEquals("objects kept", 3, scene.sceneObjects().size());
        assertEquals(18.4, scene.sceneObjects().get(0).objectPosition().ahead(), 0.0);
        assertEquals(0.2, scene.sceneObjects().get(0).objectPosition().left(), 0.0);
        assertEquals(1, scene.sceneObjects().get(0).level());
        assertEquals(2, scene.sceneObjects().get(1).level());
        assertEquals(-7.0, scene.sceneObjects().get(2).objectPosition().left(), 0.0);
        assertEquals(3, scene.sceneObjects().get(2).level());
        assertTrue("the scene has an object that the system acts on", scene.hasActedOnObject());
        assertEquals(18.4, scene.actedOnObjectDistance(), 0.0);
        assertEquals(-2.6, scene.actedOnObjectSpeed(), 0.0);

        final DisplayScene none = new DisplayScene(100.2, Collections.<ScenePoint>emptyList(),
                Collections.<ScenePoint>emptyList(), Collections.<SceneObject>emptyList(), null, null);
        assertFalse("a scene without the pair has no object that the system acts on", none.hasActedOnObject());
        assertEquals(null, none.actedOnObjectDistance());
        assertEquals(null, none.actedOnObjectSpeed());
        assertEquals(0, none.sceneObjects().size());
    }

    private static DisplayScene scene(Double distance, Double speed) {
        return new DisplayScene(100.0, Collections.<ScenePoint>emptyList(), Collections.<ScenePoint>emptyList(),
                Collections.singletonList(new SceneObject(new ScenePoint(18.4, 0.2), 1)), distance, speed);
    }

    private static void assertRefused(String what, Double distance, Double speed) {
        try {
            scene(distance, speed);
        } catch (IllegalArgumentException expected) {
            return;
        }
        fail("expected a refusal of " + what);
    }

    @Test
    public void aHalfPresentActedOnPairIsRefused() {
        // DisplaySceneInput: when the scene has an object that the system acts on, it carries its distance and
        // the speed of the closest object, so the two come together or not at all.
        assertRefused("a distance without a speed", 18.4, null);
        assertRefused("a speed without a distance", null, -2.6);
    }

    @Test
    public void anActedOnDistanceOf150MetresOrMoreIsRefused() {
        // The object that the system acts on lies at a distance below 150 m; 150 m itself has none
        // (hmi_display_needs_requirements.sysml, termsHmiDisplayRequirements).
        assertRefused("150.0 m", 150.0, -2.6);
        assertRefused("151 m", 151.0, -2.6);
        assertTrue(scene(149.9, -2.6).hasActedOnObject());
    }

    @Test
    public void aNegativeActedOnDistanceIsRefused() {
        assertRefused("-1 m", -1.0, -2.6);
        assertTrue(scene(0.0, -2.6).hasActedOnObject());
    }

    @Test
    public void aNaNActedOnDistanceIsRefusedByTheScenesConstructor() {
        // The point of refusal is DisplayScene's constructor: its range check, at least 0 m and below 150 m, holds
        // for no NaN. The scene form refuses a NaN before a scene reaches the app; this pins the app's own check.
        assertRefused("a NaN distance", Double.NaN, -2.6);
    }
}
