// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The layout of a scene in each look: what is drawn, where, in which style, and what is never drawn.
// The scene area is 800 x 720 px, a placeholder (the middle of the renderer's demo plane in the probe session's
// grab, 1920 x 720, not a scene area that the model sets), and 800 x 480 px as a second size.
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.junit.Test;

public class SceneLayoutTest {

    private static final double EPS = 1e-9;
    private static final int[][] SIZES = {{800, 720}, {800, 480}};

    private static ScenePoint p(double ahead, double left) {
        return new ScenePoint(ahead, left);
    }

    private static SceneObject o(double ahead, double left, int level) {
        return new SceneObject(p(ahead, left), level);
    }

    private static DisplayScene scene(List<ScenePoint> lanes, List<ScenePoint> path, List<SceneObject> objects,
            Double distance, Double speed) {
        return new DisplayScene(100.0, lanes, path, objects, distance, speed);
    }

    // Lane points, path points and objects inside the range of every look at both sizes. The path is not in
    // the order of its distances ahead, so a path joined in another order than the scene's shows.
    private static final List<ScenePoint> LANES = Arrays.asList(p(10.0, 1.75), p(40.0, 1.75), p(150.0, 1.75),
            p(10.0, -1.75), p(40.0, -1.75), p(150.0, -1.75));
    private static final List<ScenePoint> PATH = Arrays.asList(p(20.0, 0.0), p(8.0, 0.4), p(60.0, -0.5),
            p(40.0, 0.2));
    private static final List<SceneObject> OBJECTS = Arrays.asList(o(18.4, 0.2, 1), o(35.0, 3.5, 2),
            o(60.0, -7.0, 3));

    // The acted-on distance, 30 m, is the distance ahead of no object of the scene.
    private static DisplayScene full() {
        return scene(LANES, PATH, OBJECTS, 30.0, -2.6);
    }

    private static DisplayScene withoutActedOn() {
        return scene(LANES, PATH, OBJECTS, null, null);
    }

    private static void assertAt(String what, PixelPoint expected, Primitive actual, int index) {
        assertEquals(what + " x", expected.x(), actual.x(index), EPS);
        assertEquals(what + " y", expected.y(), actual.y(index), EPS);
    }

    private static void assertAt(String what, double x, double y, Primitive actual, int index) {
        assertEquals(what + " x", x, actual.x(index), EPS);
        assertEquals(what + " y", y, actual.y(index), EPS);
    }

    private static Set<PrimitiveKind> kinds(DrawList list) {
        final Set<PrimitiveKind> out = EnumSet.noneOf(PrimitiveKind.class);
        for (Primitive primitive : list.primitives()) {
            out.add(primitive.kind());
        }
        return out;
    }

    private static Primitive only(DrawList list, PrimitiveKind kind) {
        assertEquals("one " + kind, 1, list.count(kind));
        return list.ofKind(kind).get(0);
    }

    // ----- checks shared by the looks

    private static void checkLanePoints(SceneLook look) {
        for (int[] size : SIZES) {
            final DrawList list = SceneLayout.layout(full(), look, size[0], size[1]);
            final SceneMapping mapping = SceneMapping.of(look, size[0], size[1]);
            final List<Primitive> lanes = list.ofKind(PrimitiveKind.LANE_POINT);
            assertEquals(look + ": one LANE_POINT per lane point", LANES.size(), lanes.size());
            for (int i = 0; i < lanes.size(); i++) {
                assertEquals(look + ": a lane point is one point, never joined", 1, lanes.get(i).pointCount());
                assertAt(look + " lane point " + i, mapping.toPixel(LANES.get(i)), lanes.get(i), 0);
                assertEquals(ScenePalette.LANE_POINT, lanes.get(i).color());
            }
        }
    }

    private static void checkPath(SceneLook look) {
        for (int[] size : SIZES) {
            final DrawList list = SceneLayout.layout(full(), look, size[0], size[1]);
            final SceneMapping mapping = SceneMapping.of(look, size[0], size[1]);
            final Primitive path = only(list, PrimitiveKind.PATH);
            assertEquals(look + ": the path joins all its points", PATH.size(), path.pointCount());
            for (int i = 0; i < PATH.size(); i++) {
                assertAt(look + " path point " + i + " in the scene's order", mapping.toPixel(PATH.get(i)), path, i);
            }
            assertEquals(ScenePalette.PATH, path.color());
        }
        final DrawList noPath = SceneLayout.layout(scene(LANES, Collections.<ScenePoint>emptyList(), OBJECTS,
                null, null), look, 800, 720);
        assertEquals(look + ": no path, no PATH", 0, noPath.count(PrimitiveKind.PATH));
    }

    private static void checkObjects(SceneLook look) {
        for (int[] size : SIZES) {
            final DrawList list = SceneLayout.layout(full(), look, size[0], size[1]);
            final SceneMapping mapping = SceneMapping.of(look, size[0], size[1]);
            final List<Primitive> marks = list.ofKind(PrimitiveKind.OBJECT);
            assertEquals(look + ": one OBJECT per object", OBJECTS.size(), marks.size());
            assertEquals(look + ": none outside the range", 0, list.outsideRange());
            for (int i = 0; i < marks.size(); i++) {
                assertEquals(1, marks.get(i).pointCount());
                assertAt(look + " object " + i, mapping.toPixel(OBJECTS.get(i).objectPosition()), marks.get(i), 0);
                // one fixed symbol size: the mark's size carries no meaning
                assertEquals(look + ": the same mark size", marks.get(0).size(), marks.get(i).size(), 0.0);
            }
            assertTrue(marks.get(0).size() > 0.0);
        }
    }

    private static void checkLevels(SceneLook look) {
        final List<SceneObject> objects = Arrays.asList(o(20.0, 0.0, 1), o(30.0, 1.0, 2), o(40.0, -1.0, 3),
                o(50.0, 0.5, 0), o(60.0, -0.5, -1), o(70.0, 0.0, 7));
        final int[] colors = {ScenePalette.LEVEL_1, ScenePalette.LEVEL_2, ScenePalette.LEVEL_OTHER,
            ScenePalette.LEVEL_OTHER, ScenePalette.LEVEL_OTHER, ScenePalette.LEVEL_OTHER};
        final String[] texts = {"", "", "3", "0", "-1", "7"};
        final DrawList list = SceneLayout.layout(scene(LANES, PATH, objects, null, null), look, 800, 720);
        final List<Primitive> marks = list.ofKind(PrimitiveKind.OBJECT);
        assertEquals(look + ": one OBJECT per object, whatever its level", objects.size(), marks.size());
        for (int i = 0; i < marks.size(); i++) {
            assertEquals(look + " level " + objects.get(i).level(), objects.get(i).level(), marks.get(i).level());
            assertEquals(look + " colour of level " + objects.get(i).level(), colors[i], marks.get(i).color());
            assertEquals(look + " number of level " + objects.get(i).level(), texts[i], marks.get(i).text());
        }
    }

    private static void checkActedOnLabel(SceneLook look) {
        final Primitive label = only(SceneLayout.layout(full(), look, 800, 720), PrimitiveKind.ACTED_ON_LABEL);
        assertEquals("30 m  -9 km/h", label.text());
        assertEquals(ScenePalette.ACTED_ON, label.color());
        final DisplayScene other = scene(LANES, PATH, OBJECTS, 18.4, 1.3);
        assertEquals("18 m  +5 km/h", only(SceneLayout.layout(other, look, 800, 480),
                PrimitiveKind.ACTED_ON_LABEL).text());
    }

    private static void checkNoActedOnElement(SceneLook look) {
        final DrawList list = SceneLayout.layout(withoutActedOn(), look, 800, 720);
        assertEquals(look + ": the scene's objects are drawn", OBJECTS.size(), list.count(PrimitiveKind.OBJECT));
        assertEquals(look + ": no bar without the pair", 0, list.count(PrimitiveKind.ACTED_ON_BAR));
        assertEquals(look + ": no label without the pair", 0, list.count(PrimitiveKind.ACTED_ON_LABEL));
        for (Primitive primitive : list.primitives()) {
            assertTrue(look + ": no primitive in the acted-on colour", primitive.color() != ScenePalette.ACTED_ON);
        }
    }

    private static void checkObjectsLast(SceneLook look) {
        final DrawList list = SceneLayout.layout(full(), look, 800, 720);
        final int objects = list.count(PrimitiveKind.OBJECT) + list.outsideRange();
        assertEquals(look + ": the scene's objects are drawn", OBJECTS.size(), objects);
        for (int i = 0; i < list.size(); i++) {
            final PrimitiveKind kind = list.get(i).kind();
            final boolean mark = kind == PrimitiveKind.OBJECT || kind == PrimitiveKind.OBJECT_OUTSIDE_RANGE;
            assertEquals(look + ": the object marks come last, over the acted-on element, at " + i,
                    i >= list.size() - objects, mark);
        }
    }

    // leftPerAhead > 0 keeps the grid inside a lateral range that widens with the distance ahead (ROAD)
    private static void checkInverse(SceneLook look, double aheadFrom, double aheadStep, double leftPerAhead) {
        for (int[] size : SIZES) {
            final SceneMapping mapping = SceneMapping.of(look, size[0], size[1]);
            int points = 0;
            for (double ahead = aheadFrom; ahead <= 160.0; ahead += aheadStep) {
                for (double left = -12.0; left <= 12.0; left += 0.5) {
                    final ScenePoint point = p(ahead, left);
                    if (leftPerAhead > 0.0 && Math.abs(left) > leftPerAhead * ahead) {
                        continue;
                    }
                    final PixelPoint pixel = mapping.toPixel(point);
                    final ScenePoint back = mapping.toScene(pixel.x(), pixel.y());
                    assertEquals(look + " ahead back from " + pixel.x() + "," + pixel.y(), ahead, back.ahead(), 1e-6);
                    assertEquals(look + " left back from " + pixel.x() + "," + pixel.y(), left, back.left(), 1e-6);
                    points++;
                }
            }
            assertTrue(look + ": the grid reaches the range, " + points + " points", points > 100);
        }
    }

    // ----- the closed lists, the palette, the refusals

    @Test
    public void thePrimitiveKindsAreTheClosedList() {
        final List<String> names = new ArrayList<>();
        for (PrimitiveKind kind : PrimitiveKind.values()) {
            names.add(kind.name());
        }
        assertEquals(Arrays.asList("LANE_POINT", "PATH", "OBJECT", "ACTED_ON_BAR", "ACTED_ON_LABEL", "SCALE_TICK",
                "SCALE_LABEL", "OBJECT_OUTSIDE_RANGE"), names);
    }

    @Test
    public void thePaletteGivesEachKindAndLevelItsOwnOpaqueColour() {
        final int[] colors = {ScenePalette.BACKGROUND, ScenePalette.LANE_POINT, ScenePalette.PATH,
            ScenePalette.LEVEL_1, ScenePalette.LEVEL_2, ScenePalette.LEVEL_OTHER, ScenePalette.ACTED_ON,
            ScenePalette.SCALE};
        final Set<Integer> distinct = new HashSet<>();
        for (int color : colors) {
            assertEquals("opaque", 0xFF, color >>> 24);
            distinct.add(color);
        }
        assertEquals("eight distinct colours", colors.length, distinct.size());
        assertEquals(ScenePalette.LEVEL_1, ScenePalette.forLevel(1));
        assertEquals(ScenePalette.LEVEL_2, ScenePalette.forLevel(2));
        assertEquals(ScenePalette.LEVEL_OTHER, ScenePalette.forLevel(3));
        assertEquals(ScenePalette.LEVEL_OTHER, ScenePalette.forLevel(0));
        assertEquals(ScenePalette.LEVEL_OTHER, ScenePalette.forLevel(-1));
    }

    @Test
    public void aLayoutRefusesAnAreaWithoutPixels() {
        final int[][] bad = {{0, 720}, {800, 0}, {-800, 720}};
        for (int[] size : bad) {
            try {
                SceneLayout.layout(full(), SceneLook.PLAN, size[0], size[1]);
                fail("expected a refusal of " + size[0] + " x " + size[1]);
            } catch (IllegalArgumentException expected) {
                // refused
            }
        }
    }

    // ----- PLAN: top-down, ahead upwards from the bottom edge, left to the left of the centre line

    @Test
    public void planDrawsOneLanePointPerLanePoint() {
        checkLanePoints(SceneLook.PLAN);
    }

    @Test
    public void planDrawsThePathAsOnePolylineInItsOrder() {
        checkPath(SceneLook.PLAN);
    }

    @Test
    public void planDrawsOneObjectMarkPerObjectAtItsPosition() {
        checkObjects(SceneLook.PLAN);
    }

    @Test
    public void planGivesEachLevelItsStyle() {
        checkLevels(SceneLook.PLAN);
    }

    @Test
    public void planLabelsTheActedOnElementWithItsRoundedValues() {
        checkActedOnLabel(SceneLook.PLAN);
    }

    @Test
    public void planDrawsNoActedOnElementForASceneWithoutOne() {
        checkNoActedOnElement(SceneLook.PLAN);
    }

    @Test
    public void planDrawsTheObjectsLast() {
        checkObjectsLast(SceneLook.PLAN);
    }

    @Test
    public void planDrawsNoPrimitiveOfAnotherKind() {
        assertEquals(EnumSet.of(PrimitiveKind.LANE_POINT, PrimitiveKind.PATH, PrimitiveKind.OBJECT,
                PrimitiveKind.ACTED_ON_BAR, PrimitiveKind.ACTED_ON_LABEL),
                kinds(SceneLayout.layout(full(), SceneLook.PLAN, 800, 720)));
    }

    @Test
    public void planDrawsTheActedOnBarAcrossTheSceneAtItsDistance() {
        // 30 m: 720 - 30 x 720 / 160 = 585 px; 480 - 30 x 480 / 160 = 390 px
        final Primitive bar = only(SceneLayout.layout(full(), SceneLook.PLAN, 800, 720), PrimitiveKind.ACTED_ON_BAR);
        assertEquals(2, bar.pointCount());
        assertAt("bar start", 0.0, 585.0, bar, 0);
        assertAt("bar end", 800.0, 585.0, bar, 1);
        assertEquals(ScenePalette.ACTED_ON, bar.color());
        final Primitive small = only(SceneLayout.layout(full(), SceneLook.PLAN, 800, 480),
                PrimitiveKind.ACTED_ON_BAR);
        assertAt("bar start at 800 x 480", 0.0, 390.0, small, 0);
        assertAt("bar end at 800 x 480", 800.0, 390.0, small, 1);
    }

    @Test
    public void planPutsTheEdgesOfItsRangeOnTheEdgesOfTheArea() {
        final SceneMapping mapping = SceneMapping.of(SceneLook.PLAN, 800, 720);
        assertPixel("ahead 0 on the bottom edge, left 0 on the centre line", 400.0, 720.0, mapping.toPixel(p(0, 0)));
        assertPixel("ahead 160 on the top edge, left 12 on the left edge", 0.0, 0.0, mapping.toPixel(p(160, 12)));
        assertPixel("ahead 80, left -12 on the right edge", 800.0, 360.0, mapping.toPixel(p(80, -12)));
        final SceneMapping small = SceneMapping.of(SceneLook.PLAN, 800, 480);
        assertPixel("ahead 10, left 1.75 at 800 x 480", 400.0 - 1.75 * 800.0 / 24.0, 450.0,
                small.toPixel(p(10, 1.75)));
    }

    @Test
    public void planMapsEveryPointOfItsRangeBackWithin1e6Metres() {
        checkInverse(SceneLook.PLAN, 0.0, 5.0, 0.0);
    }

    @Test
    public void planMarksAnObjectOutsideItsRangeWithAnOpenMarkAtTheEdge() {
        final List<SceneObject> outside = Arrays.asList(o(-1.0, 0.0, 1), o(170.0, 2.0, 2), o(50.0, 20.0, 3),
                o(50.0, -20.0, 1));
        final DrawList list = SceneLayout.layout(scene(LANES, PATH, outside, null, null), SceneLook.PLAN, 800, 720);
        assertEquals("every object outside the range has its mark", 4, list.outsideRange());
        assertEquals("no plain mark at a position the scene does not give", 0, list.count(PrimitiveKind.OBJECT));
        final List<Primitive> marks = list.ofKind(PrimitiveKind.OBJECT_OUTSIDE_RANGE);
        assertEquals(4, marks.size());
        assertAt("behind: on the bottom edge", 400.0, 720.0, marks.get(0), 0);
        assertAt("beyond 160 m: on the top edge", 400.0 - 2.0 * 800.0 / 24.0, 0.0, marks.get(1), 0);
        assertAt("left of 12 m: on the left edge", 0.0, 720.0 - 50.0 * 4.5, marks.get(2), 0);
        assertAt("right of 12 m: on the right edge", 800.0, 720.0 - 50.0 * 4.5, marks.get(3), 0);
        final int[] colors = {ScenePalette.LEVEL_1, ScenePalette.LEVEL_2, ScenePalette.LEVEL_OTHER,
            ScenePalette.LEVEL_1};
        final String[] texts = {"", "", "3", ""};
        for (int i = 0; i < 4; i++) {
            assertEquals("its level's colour", colors[i], marks.get(i).color());
            assertEquals("its level", outside.get(i).level(), marks.get(i).level());
            assertEquals("its number beside it for a level other than 1 and 2", texts[i], marks.get(i).text());
        }
        assertFalse(list.count(PrimitiveKind.ACTED_ON_BAR) > 0);
    }

    private static void assertPixel(String what, double x, double y, PixelPoint actual) {
        assertEquals(what + " x", x, actual.x(), EPS);
        assertEquals(what + " y", y, actual.y(), EPS);
    }
}
