// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The scene as the drawing core holds it: DisplaySceneMessage and DisplaySceneInput field for field
// (hmi_display_physical_software_realization.sysml:167-205, hmi_display_functional_architecture.sysml:466-477).
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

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
}
