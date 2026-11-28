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
        assertEquals(look + ": no outside-range bar without the pair", 0,
                list.count(PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE));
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
                "SCALE_LABEL", "OBJECT_OUTSIDE_RANGE", "ACTED_ON_BAR_OUTSIDE_RANGE", "OWN_VEHICLE", "BACKGROUND", "LANE",
                "VIGNETTE"), names);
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

    // ----- the acted-on element in every look

    @Test
    public void theActedOnElementIsPresentExactlyWhenTheSceneHasThePair() {
        // In every look, a scene with the pair gives one bar, plain at its distance when the distance lies in the
        // look's range, else outside-range at the range's nearest edge, and one label; a scene without it gives
        // neither. The distances run from 0 m to below the 150 m limit; the road look's near limit is 5 m. The chase
        // look has its own test (ChaseLayoutTest).
        final double[] distances = {0.0, 3.0, 4.99, 5.0, 75.0, 149.9};
        for (SceneLook look : new SceneLook[] {SceneLook.PLAN, SceneLook.ROAD, SceneLook.STRIP}) {
            for (int[] size : SIZES) {
                final SceneMapping mapping = SceneMapping.of(look, size[0], size[1]);
                for (double distance : distances) {
                    final String what = look + " " + size[0] + "x" + size[1] + " at " + distance + " m: ";
                    final DrawList list = SceneLayout.layout(scene(LANES, PATH, OBJECTS, distance, -2.6), look,
                            size[0], size[1]);
                    final int plain = list.count(PrimitiveKind.ACTED_ON_BAR);
                    final int outside = list.count(PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE);
                    assertEquals(what + "one acted-on bar, plain or outside-range", 1, plain + outside);
                    assertEquals(what + "one label", 1, list.count(PrimitiveKind.ACTED_ON_LABEL));
                    final boolean below = look == SceneLook.ROAD && distance < SceneMapping.ROAD_NEAR_M;
                    assertEquals(what + "outside-range exactly below the road look's near limit", below ? 1 : 0,
                            outside);
                    final Primitive bar = list.ofKind(outside == 1 ? PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE
                            : PrimitiveKind.ACTED_ON_BAR).get(0);
                    final PixelPoint at = mapping.toPixel(below ? p(SceneMapping.ROAD_NEAR_M, 0.0)
                            : p(distance, 0.0));
                    if (look == SceneLook.STRIP) {
                        assertEquals(what + "across the strip at its place", at.x(), bar.x(0), EPS);
                        assertEquals(what + "across the strip at its place", at.x(), bar.x(1), EPS);
                    } else {
                        assertEquals(what + "across the area at its row", at.y(), bar.y(0), EPS);
                        assertEquals(what + "across the area at its row", at.y(), bar.y(1), EPS);
                    }
                    assertEquals(what + "in the acted-on colour", ScenePalette.ACTED_ON, bar.color());
                }
                final DrawList none = SceneLayout.layout(withoutActedOn(), look, size[0], size[1]);
                assertEquals(look + ": no bar without the pair", 0, none.count(PrimitiveKind.ACTED_ON_BAR)
                        + none.count(PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE));
                assertEquals(look + ": no label without the pair", 0, none.count(PrimitiveKind.ACTED_ON_LABEL));
            }
        }
    }

    @Test
    public void aMappingAndALayoutRefuseANullLook() {
        try {
            SceneMapping.of(null, 800, 720);
            fail("expected SceneMapping.of to refuse a null look");
        } catch (IllegalArgumentException expected) {
            // refused
        }
        try {
            SceneLayout.layout(full(), null, 800, 720);
            fail("expected SceneLayout.layout to refuse a null look");
        } catch (IllegalArgumentException expected) {
            // refused, by SceneMapping.of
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

    // ----- ROAD: the ground plane in perspective; its near limit, 5 m, lies on the bottom edge

    @Test
    public void roadDrawsOneLanePointPerLanePointFromItsNearLimitOn() {
        checkLanePoints(SceneLook.ROAD);
        final List<ScenePoint> lanes = new ArrayList<>(LANES);
        lanes.add(p(3.0, 1.75));
        lanes.add(p(-2.0, -1.75));
        final DrawList list = SceneLayout.layout(scene(lanes, PATH, OBJECTS, null, null), SceneLook.ROAD, 800, 720);
        assertEquals("a lane point nearer than 5 m lies below the bottom edge and is left out", LANES.size(),
                list.count(PrimitiveKind.LANE_POINT));
    }

    @Test
    public void roadDrawsThePathInItsOrderCutAtItsNearLimit() {
        checkPath(SceneLook.ROAD);
        final SceneMapping mapping = SceneMapping.of(SceneLook.ROAD, 800, 720);
        final DrawList entering = SceneLayout.layout(scene(LANES, Arrays.asList(p(2.0, 0.0), p(8.0, 0.6),
                p(20.0, 0.0)), OBJECTS, null, null), SceneLook.ROAD, 800, 720);
        final Primitive cut = only(entering, PrimitiveKind.PATH);
        assertEquals("the path starts where it crosses 5 m", 3, cut.pointCount());
        assertAt("the crossing on the segment", mapping.toPixel(p(5.0, 0.5 * 0.6)), cut, 0);
        assertAt("then the path's own points", mapping.toPixel(p(8.0, 0.6)), cut, 1);
        assertAt("in their order", mapping.toPixel(p(20.0, 0.0)), cut, 2);
        final DrawList leaving = SceneLayout.layout(scene(LANES, Arrays.asList(p(20.0, 0.0), p(3.0, 0.0),
                p(10.0, 0.5)), OBJECTS, null, null), SceneLook.ROAD, 800, 720);
        final List<Primitive> parts = leaving.ofKind(PrimitiveKind.PATH);
        assertEquals("a path that leaves the ground plane and comes back is drawn in two parts", 2, parts.size());
        assertEquals(2, parts.get(0).pointCount());
        assertAt("first part", mapping.toPixel(p(20.0, 0.0)), parts.get(0), 0);
        assertAt("first part ends at 5 m", mapping.toPixel(p(5.0, 0.0)), parts.get(0), 1);
        assertEquals(2, parts.get(1).pointCount());
        assertAt("second part starts at 5 m", mapping.toPixel(p(5.0, 0.0 + (2.0 / 7.0) * 0.5)), parts.get(1), 0);
        assertAt("second part", mapping.toPixel(p(10.0, 0.5)), parts.get(1), 1);
    }

    @Test
    public void roadDrawsOneObjectMarkPerObjectAtItsPosition() {
        checkObjects(SceneLook.ROAD);
    }

    @Test
    public void roadGivesEachLevelItsStyle() {
        checkLevels(SceneLook.ROAD);
    }

    @Test
    public void roadLabelsTheActedOnElementWithItsRoundedValues() {
        checkActedOnLabel(SceneLook.ROAD);
    }

    @Test
    public void roadDrawsNoActedOnElementForASceneWithoutOne() {
        checkNoActedOnElement(SceneLook.ROAD);
    }

    @Test
    public void roadDrawsTheObjectsLast() {
        checkObjectsLast(SceneLook.ROAD);
    }

    @Test
    public void roadDrawsNoPrimitiveOfAnotherKind() {
        assertEquals(EnumSet.of(PrimitiveKind.LANE_POINT, PrimitiveKind.PATH, PrimitiveKind.OBJECT,
                PrimitiveKind.ACTED_ON_BAR, PrimitiveKind.ACTED_ON_LABEL),
                kinds(SceneLayout.layout(full(), SceneLook.ROAD, 800, 720)));
    }

    @Test
    public void roadPutsItsNearLimitOnTheBottomEdgeBelowItsHorizonRow() {
        // horizon row 0.25 x 720 = 180 px; focal length 0.75 x 720 x 5 / 3 = 900 px; eye height 3 m
        final SceneMapping mapping = SceneMapping.of(SceneLook.ROAD, 800, 720);
        assertPixel("5 m ahead on the bottom edge", 400.0, 720.0, mapping.toPixel(p(5, 0)));
        assertPixel("160 m ahead: 180 + 900 x 3 / 160", 400.0, 196.875, mapping.toPixel(p(160, 0)));
        assertPixel("10 m ahead, 2 m left: 400 - 900 x 2 / 10, 180 + 900 x 3 / 10", 220.0, 450.0,
                mapping.toPixel(p(10, 2)));
        // 800 x 480: horizon row 120 px, focal length 600 px
        final SceneMapping small = SceneMapping.of(SceneLook.ROAD, 800, 480);
        assertPixel("5 m ahead on the bottom edge at 800 x 480", 400.0, 480.0, small.toPixel(p(5, 0)));
        assertPixel("20 m ahead, 4 m right at 800 x 480", 520.0, 210.0, small.toPixel(p(20, -4)));
    }

    @Test
    public void roadMapsEveryPointOfItsRangeBackWithin1e6Metres() {
        checkInverse(SceneLook.ROAD, 5.0, 5.0, 0.4);
    }

    @Test
    public void roadDrawsTheActedOnBarAcrossTheGroundAtItsDistance() {
        // 30 m: 180 + 900 x 3 / 30 = 270 px; at 800 x 480: 120 + 600 x 3 / 30 = 180 px
        final Primitive bar = only(SceneLayout.layout(full(), SceneLook.ROAD, 800, 720), PrimitiveKind.ACTED_ON_BAR);
        assertAt("bar start", 0.0, 270.0, bar, 0);
        assertAt("bar end", 800.0, 270.0, bar, 1);
        final Primitive small = only(SceneLayout.layout(full(), SceneLook.ROAD, 800, 480),
                PrimitiveKind.ACTED_ON_BAR);
        assertAt("bar start at 800 x 480", 0.0, 180.0, small, 0);
    }

    @Test
    public void roadDrawsAnActedOnDistanceBelowItsNearLimitAsAnOutsideRangeBarOnItsBottomEdge() {
        // 3 m lies below the near limit of 5 m, whose row is the bottom edge: 720 px, and 480 px at 800 x 480.
        // The bar is never drawn plain at a distance its scene does not give.
        final DisplayScene near = scene(LANES, PATH, OBJECTS, 3.0, -2.6);
        final DrawList list = SceneLayout.layout(near, SceneLook.ROAD, 800, 720);
        assertEquals("no plain bar at a distance the scene does not give", 0, list.count(PrimitiveKind.ACTED_ON_BAR));
        final Primitive bar = only(list, PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE);
        assertEquals(2, bar.pointCount());
        assertAt("outside-range bar start on the near edge's row", 0.0, 720.0, bar, 0);
        assertAt("outside-range bar end on the near edge's row", 800.0, 720.0, bar, 1);
        assertEquals(ScenePalette.ACTED_ON, bar.color());
        assertEquals("the bar's width", SceneLayout.BAR_WIDTH * 720.0, bar.size(), EPS);
        final Primitive label = only(list, PrimitiveKind.ACTED_ON_LABEL);
        assertEquals("3 m  -9 km/h", label.text());
        assertTrue("the label inside the area", label.y(0) > 0.0 && label.y(0) < 720.0);
        assertEquals(EnumSet.of(PrimitiveKind.LANE_POINT, PrimitiveKind.PATH, PrimitiveKind.OBJECT,
                PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE, PrimitiveKind.ACTED_ON_LABEL), kinds(list));
        final Primitive small = only(SceneLayout.layout(near, SceneLook.ROAD, 800, 480),
                PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE);
        assertAt("outside-range bar start at 800 x 480", 0.0, 480.0, small, 0);
        assertAt("outside-range bar end at 800 x 480", 800.0, 480.0, small, 1);
    }

    @Test
    public void roadMarksAnObjectOutsideItsRangeWithAnOpenMarkAtTheEdge() {
        // the lateral range at 50 m: 400 x 50 / 900 = 22.2 m to either side; at 5 m: 2.2 m
        final List<SceneObject> objects = Arrays.asList(o(3.0, 0.0, 1), o(170.0, 1.0, 2), o(50.0, 30.0, 3),
                o(-4.0, -1.0, 1), o(20.0, 8.0, 2));
        final DrawList list = SceneLayout.layout(scene(LANES, PATH, objects, null, null), SceneLook.ROAD, 800, 720);
        assertEquals("nearer than 5 m, beyond 160 m, beside the area, behind: outside", 4, list.outsideRange());
        assertEquals("20 m ahead, 8 m left: inside", 1, list.count(PrimitiveKind.OBJECT));
        final List<Primitive> marks = list.ofKind(PrimitiveKind.OBJECT_OUTSIDE_RANGE);
        assertAt("at the near limit", 400.0, 720.0, marks.get(0), 0);
        assertAt("at 160 m", 400.0 - 900.0 / 160.0, 196.875, marks.get(1), 0);
        assertAt("on the left edge at 50 m", 0.0, 234.0, marks.get(2), 0);
        assertAt("behind, at the near limit, 1 m right", 580.0, 720.0, marks.get(3), 0);
        assertEquals(ScenePalette.LEVEL_OTHER, marks.get(2).color());
        assertEquals("3", marks.get(2).text());
        assertEquals(ScenePalette.LEVEL_2, marks.get(1).color());
    }

    // ----- STRIP: a lane strip with a distance scale; ahead along the strip from 5 % to 95 % of the width, left
    // compressed linearly to the strip, +12 m on its top edge (30 % of the height) to -12 m on its bottom edge (70 %)

    @Test
    public void stripDrawsOneLanePointPerLanePoint() {
        checkLanePoints(SceneLook.STRIP);
    }

    @Test
    public void stripDrawsThePathAsOnePolylineInItsOrder() {
        checkPath(SceneLook.STRIP);
    }

    @Test
    public void stripDrawsOneObjectMarkPerObjectAtItsPosition() {
        checkObjects(SceneLook.STRIP);
    }

    @Test
    public void stripGivesEachLevelItsStyle() {
        checkLevels(SceneLook.STRIP);
    }

    @Test
    public void stripLabelsTheActedOnElementWithItsRoundedValues() {
        checkActedOnLabel(SceneLook.STRIP);
    }

    @Test
    public void stripDrawsNoActedOnElementForASceneWithoutOne() {
        checkNoActedOnElement(SceneLook.STRIP);
    }

    @Test
    public void stripDrawsTheObjectsLast() {
        checkObjectsLast(SceneLook.STRIP);
    }

    @Test
    public void stripDrawsNoPrimitiveOfAnotherKind() {
        assertEquals(EnumSet.of(PrimitiveKind.LANE_POINT, PrimitiveKind.PATH, PrimitiveKind.OBJECT,
                PrimitiveKind.ACTED_ON_BAR, PrimitiveKind.ACTED_ON_LABEL, PrimitiveKind.SCALE_TICK,
                PrimitiveKind.SCALE_LABEL), kinds(SceneLayout.layout(full(), SceneLook.STRIP, 800, 720)));
    }

    @Test
    public void stripDrawsItsDistanceScaleAt0And50And100And150Metres() {
        // x = 40 + ahead x 720 / 160 at 800 px: 40, 265, 490, 715; the ticks hang below the strip's bottom edge
        final DrawList list = SceneLayout.layout(withoutActedOn(), SceneLook.STRIP, 800, 720);
        final List<Primitive> ticks = list.ofKind(PrimitiveKind.SCALE_TICK);
        final List<Primitive> labels = list.ofKind(PrimitiveKind.SCALE_LABEL);
        assertEquals("four ticks", 4, ticks.size());
        assertEquals("four labels", 4, labels.size());
        final double[] xs = {40.0, 265.0, 490.0, 715.0};
        final String[] texts = {"0 m", "50 m", "100 m", "150 m"};
        for (int i = 0; i < 4; i++) {
            assertEquals(2, ticks.get(i).pointCount());
            assertAt("tick " + texts[i], xs[i], 504.0, ticks.get(i), 0);
            assertEquals("tick " + texts[i] + " end x", xs[i], ticks.get(i).x(1), EPS);
            assertTrue("tick " + texts[i] + " below the strip", ticks.get(i).y(1) > 504.0);
            assertEquals(texts[i], labels.get(i).text());
            assertEquals("label " + texts[i] + " x", xs[i], labels.get(i).x(0), EPS);
            assertTrue("label " + texts[i] + " below its tick", labels.get(i).y(0) > ticks.get(i).y(1));
            assertEquals(ScenePalette.SCALE, ticks.get(i).color());
            assertEquals(ScenePalette.SCALE, labels.get(i).color());
        }
    }

    @Test
    public void stripPutsItsRangeOnTheStrip() {
        final SceneMapping mapping = SceneMapping.of(SceneLook.STRIP, 800, 720);
        assertPixel("ahead 0 at 5 % of the width, left 0 on the strip's centre line", 40.0, 360.0,
                mapping.toPixel(p(0, 0)));
        assertPixel("ahead 160 at 95 %, left 12 on the strip's top edge", 760.0, 216.0, mapping.toPixel(p(160, 12)));
        assertPixel("ahead 30, left -12 on the strip's bottom edge", 175.0, 504.0, mapping.toPixel(p(30, -12)));
        final SceneMapping small = SceneMapping.of(SceneLook.STRIP, 800, 480);
        assertPixel("ahead 100, left 1.75 at 800 x 480", 490.0, 240.0 - 1.75 * 192.0 / 24.0,
                small.toPixel(p(100, 1.75)));
    }

    @Test
    public void stripMapsEveryPointOfItsRangeBackWithin1e6Metres() {
        checkInverse(SceneLook.STRIP, 0.0, 5.0, 0.0);
    }

    @Test
    public void stripDrawsTheActedOnBarAcrossTheStripAtItsDistance() {
        final Primitive bar = only(SceneLayout.layout(full(), SceneLook.STRIP, 800, 720),
                PrimitiveKind.ACTED_ON_BAR);
        assertAt("bar on the strip's top edge at 30 m", 175.0, 216.0, bar, 0);
        assertAt("bar on the strip's bottom edge at 30 m", 175.0, 504.0, bar, 1);
        final Primitive small = only(SceneLayout.layout(full(), SceneLook.STRIP, 800, 480),
                PrimitiveKind.ACTED_ON_BAR);
        assertAt("bar at 800 x 480", 175.0, 144.0, small, 0);
        assertAt("bar end at 800 x 480", 175.0, 336.0, small, 1);
    }

    @Test
    public void stripMarksAnObjectOutsideItsRangeWithAnOpenMarkAtTheEdge() {
        final List<SceneObject> outside = Arrays.asList(o(-1.0, 0.0, 1), o(170.0, 2.0, 2), o(50.0, 20.0, 3),
                o(50.0, -20.0, 1));
        final DrawList list = SceneLayout.layout(scene(LANES, PATH, outside, null, null), SceneLook.STRIP, 800, 720);
        assertEquals("every object outside the range has its mark", 4, list.outsideRange());
        assertEquals(0, list.count(PrimitiveKind.OBJECT));
        final List<Primitive> marks = list.ofKind(PrimitiveKind.OBJECT_OUTSIDE_RANGE);
        assertAt("behind: at the strip's start", 40.0, 360.0, marks.get(0), 0);
        assertAt("beyond 160 m: at the strip's end", 760.0, 360.0 - 2.0 * 12.0, marks.get(1), 0);
        assertAt("left of 12 m: on the top edge", 265.0, 216.0, marks.get(2), 0);
        assertAt("right of 12 m: on the bottom edge", 265.0, 504.0, marks.get(3), 0);
        assertEquals("3", marks.get(2).text());
    }

    private static void assertPixel(String what, double x, double y, PixelPoint actual) {
        assertEquals(what + " x", x, actual.x(), EPS);
        assertEquals(what + " y", y, actual.y(), EPS);
    }
}
