// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The chase look: the scene seen from behind and above the own vehicle, in perspective. Its projection against
// values computed by hand (the README gives the arithmetic), and its draw list: what is drawn, where, in which order
// and colour, and what is never drawn. The scene area is 800 x 720 px, a placeholder (the middle of the renderer's
// demo plane in the probe session's grab, 1920 x 720, not a scene area that the model sets), and 800 x 480 px.
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.util.Arrays;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import org.junit.Test;

public class ChaseLayoutTest {

    private static final double EPS = 1e-6;
    private static final int[][] SIZES = {{800, 720}, {800, 480}};
    private static final ChasePalette[] PALETTES = {ChasePalette.DARK, ChasePalette.LIGHT};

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

    // A lane point behind the vehicle (-3 m) is left out; the path is not in the order of its distances ahead.
    private static final List<ScenePoint> LANES = Arrays.asList(p(10.0, 1.75), p(40.0, 1.75), p(150.0, 1.75),
            p(10.0, -1.75), p(40.0, -1.75), p(150.0, -1.75), p(-3.0, 1.75));
    private static final List<ScenePoint> PATH = Arrays.asList(p(2.0, 0.0), p(20.0, 0.3), p(8.0, 0.4),
            p(60.0, -0.5), p(40.0, 0.2));
    // Not in the order of their distances ahead, so a draw order other than far to near shows.
    private static final List<SceneObject> OBJECTS = Arrays.asList(o(18.4, 0.2, 1), o(60.0, -7.0, 3),
            o(35.0, 3.5, 2));

    // The acted-on distance, 30 m, is the distance ahead of no object of the scene.
    private static DisplayScene full() {
        return scene(LANES, PATH, OBJECTS, 30.0, -2.6);
    }

    private static DisplayScene withoutActedOn() {
        return scene(LANES, PATH, OBJECTS, null, null);
    }

    private static DrawList chase(DisplayScene scene, ChasePalette palette, int[] size) {
        return SceneLayout.layout(scene, SceneLook.CHASE, palette, size[0], size[1]);
    }

    private static Primitive only(DrawList list, PrimitiveKind kind) {
        assertEquals("one " + kind, 1, list.count(kind));
        return list.ofKind(kind).get(0);
    }

    private static int indexOf(DrawList list, Primitive primitive) {
        for (int i = 0; i < list.size(); i++) {
            if (list.get(i) == primitive) {
                return i;
            }
        }
        throw new AssertionError("not in the list");
    }

    // The colour of a level, from the palette's roles (never from forLevel, so a swap inside it shows).
    private static int levelColour(ChasePalette palette, int level) {
        return level == 1 ? palette.level1() : level == 2 ? palette.level2() : palette.levelOther();
    }

    // ----- the projection

    @Test
    public void chaseProjectsTheGroundToTheHandComputedPixels() {
        // f = 1.5 x 720 = 1080 px, tan(pitch) = 0.2, camera 12 m behind and 5 m above the vehicle's front:
        // y = 360 + 1080 (5 - 0.2 D) / (D + 1) and x = 400 - 1080 x 1.0198039 x left / (D + 1), D = ahead + 12.
        final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 720);
        final double[][] expected = {
            // ahead, left, x, y
            {0.0, 0.0, 400.0, 576.0},         // 360 + 1080 x 2.6 / 13
            {50.0, 0.0, 400.0, 233.1428571},  // 360 - 1080 x 7.4 / 63
            {150.0, 0.0, 400.0, 178.4539877}, // 360 - 1080 x 27.4 / 163
            {10.0, 6.0, 112.6813352, 388.1739130},   // 400 - 1080 x 1.0198039 x 6 / 23; 360 + 1080 x 0.6 / 23
            {10.0, -6.0, 687.3186648, 388.1739130},
        };
        for (double[] e : expected) {
            final PixelPoint pixel = m.toPixel(p(e[0], e[1]));
            assertEquals("x of " + e[0] + " m ahead, " + e[1] + " m left", e[2], pixel.x(), EPS);
            assertEquals("y of " + e[0] + " m ahead, " + e[1] + " m left", e[3], pixel.y(), EPS);
        }
        final PixelPoint small = SceneMapping.of(SceneLook.CHASE, 800, 480).toPixel(p(0.0, 0.0));
        assertEquals("800 x 480: y of 0 m", 384.0, small.y(), EPS); // 240 + 720 x 2.6 / 13
        assertEquals("the horizon row, 360 - 1080 x 0.2", 144.0, m.chaseHorizonRow(), EPS);
    }

    @Test
    public void chasePuts150MetresJustBelowItsHorizonAndKeeps6MetresAt10MetresInside() {
        for (int[] size : SIZES) {
            final SceneMapping m = SceneMapping.of(SceneLook.CHASE, size[0], size[1]);
            final double horizon = m.chaseHorizonRow();
            final String what = size[0] + "x" + size[1] + ": ";
            assertTrue(what + "the horizon lies at a fifth to a quarter of the height, " + horizon,
                    horizon >= 0.19 * size[1] && horizon <= 0.25 * size[1]);
            final double far = m.toPixel(p(150.0, 0.0)).y();
            assertTrue(what + "150 m lies below the horizon, " + far, far > horizon);
            assertTrue(what + "150 m lies just below the horizon, " + far, far - horizon < 0.05 * size[1]);
            for (double left : new double[] {6.0, -6.0}) {
                final double x = m.toPixel(p(10.0, left)).x();
                assertTrue(what + left + " m at 10 m inside the area, " + x, x > 0.0 && x < size[0]);
            }
        }
    }

    @Test
    public void chaseMapsEveryPointOfItsRangeBackWithin1e6Metres() {
        for (int[] size : SIZES) {
            final SceneMapping m = SceneMapping.of(SceneLook.CHASE, size[0], size[1]);
            int points = 0;
            for (double ahead = 0.0; ahead <= 160.0; ahead += 2.5) {
                for (double left = -12.0; left <= 12.0; left += 0.5) {
                    final PixelPoint pixel = m.toPixel(p(ahead, left));
                    final ScenePoint back = m.toScene(pixel.x(), pixel.y());
                    assertEquals("ahead back", ahead, back.ahead(), 1e-6);
                    assertEquals("left back", left, back.left(), 1e-6);
                    points++;
                }
            }
            assertTrue(points > 100);
        }
    }

    // ----- the look's own marks

    @Test
    public void chaseDrawsExactlyOneOwnVehicleMarkAtTheBottomCentreJustBelowZeroMetres() {
        final DisplayScene empty = scene(Collections.<ScenePoint>emptyList(), Collections.<ScenePoint>emptyList(),
                Collections.<SceneObject>emptyList(), null, null);
        for (int[] size : SIZES) {
            for (DisplayScene s : Arrays.asList(full(), empty)) {
                final DrawList list = chase(s, ChasePalette.DARK, size);
                final Primitive mark = only(list, PrimitiveKind.OWN_VEHICLE);
                final double zero = SceneMapping.of(SceneLook.CHASE, size[0], size[1]).toPixel(p(0.0, 0.0)).y();
                assertEquals("centred", size[0] / 2.0, (mark.x(1) + mark.x(2)) / 2.0, EPS);
                assertEquals("probe point centred", size[0] / 2.0, mark.x(0), EPS);
                assertTrue("inside the area at the bottom", mark.y(2) <= size[1] && mark.y(2) > 0.95 * size[1]);
                assertTrue("0 m lies above the mark", mark.y(1) > zero);
                assertTrue("0 m lies just above the mark", mark.y(1) - zero < 0.03 * size[1]);
                assertTrue("the probe point lies inside the mark", mark.y(0) > mark.y(1) && mark.y(0) < mark.y(2));
                assertEquals(ChasePalette.DARK.ownVehicle(), mark.color());
                assertEquals("a mark, never a value", "", mark.text());
            }
        }
    }

    @Test
    public void chaseFillsTheAreaWithItsBackgroundRowsTopToBottom() {
        for (ChasePalette palette : PALETTES) {
            for (int[] size : SIZES) {
                final DrawList list = chase(full(), palette, size);
                final List<Primitive> rows = list.ofKind(PrimitiveKind.BACKGROUND);
                assertTrue("at least one background band", rows.size() > 0);
                double next = 0.0;
                for (int i = 0; i < rows.size(); i++) {
                    final Primitive band = rows.get(i);
                    assertTrue("the background comes first", list.get(i) == band);
                    assertEquals("from the left edge", 0.0, band.x(0), 0.0);
                    assertEquals("to the right edge", size[0], band.x(1), 0.0);
                    assertEquals("no gap and no overlap", next, band.y(0), 0.0);
                    assertEquals("whole rows", Math.rint(band.y(1)), band.y(1), 0.0);
                    assertEquals("its colour is that of its first row", palette.backgroundAt((int) band.y(0),
                            size[1]), band.color());
                    assertEquals("and of its last row", palette.backgroundAt((int) band.y(1) - 1, size[1]),
                            band.color());
                    next = band.y(1);
                }
                assertEquals("to the bottom edge", size[1], next, 0.0);
            }
        }
    }

    // ----- what the scene gives

    @Test
    public void chaseDrawsOneMarkPerLanePointAlongTheAheadDirectionNeverJoined() {
        for (int[] size : SIZES) {
            final SceneMapping m = SceneMapping.of(SceneLook.CHASE, size[0], size[1]);
            final List<Primitive> marks = chase(full(), ChasePalette.DARK, size).ofKind(PrimitiveKind.LANE_POINT);
            assertEquals("one mark per lane point from 0 m ahead on", LANES.size() - 1, marks.size());
            for (int i = 0; i < marks.size(); i++) {
                final Primitive mark = marks.get(i);
                final ScenePoint lane = LANES.get(i);
                assertEquals("a mark is one short stroke, never a line through two points", 2, mark.pointCount());
                final ScenePoint near = m.toScene(mark.x(0), mark.y(0));
                final ScenePoint far = m.toScene(mark.x(1), mark.y(1));
                // A small elongated dot, finer than a painted marking, so that dense lane points stay apart.
                assertEquals("its near end 0.03 m before its point", lane.ahead() - 0.03, near.ahead(), EPS);
                assertEquals("its far end 0.03 m beyond its point", lane.ahead() + 0.03, far.ahead(), EPS);
                assertEquals("along the ahead direction", lane.left(), near.left(), EPS);
                assertEquals("along the ahead direction", lane.left(), far.left(), EPS);
                assertEquals("0.05 m wide, from 1.2 px to 1.6 px", Math.max(1.2, Math.min(1.6,
                        0.05 * m.chasePxPerMetre(lane.ahead()))), mark.size(), EPS);
                assertEquals(ChasePalette.DARK.lanePoint(), mark.color());
            }
        }
    }

    @Test
    public void chaseDrawsThePathAsOneBandOfOneWidthInItsOrder() {
        for (ChasePalette palette : PALETTES) {
            for (int[] size : SIZES) {
                final SceneMapping m = SceneMapping.of(SceneLook.CHASE, size[0], size[1]);
                final Primitive band = only(chase(full(), palette, size), PrimitiveKind.PATH);
                final int n = PATH.size();
                assertEquals("the band's two edges, one vertex per path point each", 2 * n, band.pointCount());
                for (int i = 0; i < n; i++) {
                    final ScenePoint left = m.toScene(band.x(i), band.y(i));
                    final ScenePoint right = m.toScene(band.x(2 * n - 1 - i), band.y(2 * n - 1 - i));
                    assertEquals("centred on path point " + i + " in the scene's order", PATH.get(i).ahead(),
                            (left.ahead() + right.ahead()) / 2.0, EPS);
                    assertEquals("centred on path point " + i, PATH.get(i).left(), (left.left() + right.left()) / 2.0,
                            EPS);
                    assertEquals("one nominal width, 2 m", 2.0, Math.hypot(left.ahead() - right.ahead(),
                            left.left() - right.left()), EPS);
                }
                assertEquals(palette.pathBand(), band.color());
            }
        }
        final DrawList noPath = chase(scene(LANES, Collections.<ScenePoint>emptyList(), OBJECTS, null, null),
                ChasePalette.DARK, SIZES[0]);
        assertEquals("no path, no band", 0, noPath.count(PrimitiveKind.PATH));
    }

    @Test
    public void chaseDrawsTheLanePointsAboveThePathBand() {
        final DrawList list = chase(full(), ChasePalette.DARK, SIZES[0]);
        final int band = indexOf(list, only(list, PrimitiveKind.PATH));
        for (Primitive mark : list.ofKind(PrimitiveKind.LANE_POINT)) {
            assertTrue("a lane point is drawn after the band", indexOf(list, mark) > band);
        }
    }

    @Test
    public void chaseDrawsOneBlockPerObjectOfOneNominalSizeFarToNear() {
        for (int[] size : SIZES) {
            final SceneMapping m = SceneMapping.of(SceneLook.CHASE, size[0], size[1]);
            final DrawList list = chase(withoutActedOn(), ChasePalette.DARK, size);
            final List<Primitive> blocks = list.ofKind(PrimitiveKind.OBJECT);
            assertEquals("one block per object", OBJECTS.size(), blocks.size());
            final double[] aheadFarToNear = {60.0, 35.0, 18.4};
            for (int i = 0; i < blocks.size(); i++) {
                final Primitive block = blocks.get(i);
                assertEquals("a centre and two corners", 3, block.pointCount());
                final ScenePoint foot = m.toScene((block.x(1) + block.x(2)) / 2.0, block.y(2));
                assertEquals("far to near, block " + i, aheadFarToNear[i], foot.ahead(), EPS);
                final double pxPerMetre = m.chasePxPerMetre(foot.ahead());
                assertEquals("one nominal width, 1.8 m", 1.8, (block.x(2) - block.x(1)) / pxPerMetre, EPS);
                assertEquals("one nominal height, 1.5 m", 1.5, (block.y(2) - block.y(1)) / pxPerMetre, EPS);
                assertEquals("its size is its half width", (block.x(2) - block.x(1)) / 2.0, block.size(), EPS);
                assertEquals("its centre", (block.x(1) + block.x(2)) / 2.0, block.x(0), EPS);
                assertEquals("its centre", (block.y(1) + block.y(2)) / 2.0, block.y(0), EPS);
            }
            for (SceneObject object : OBJECTS) {
                final PixelPoint foot = m.toPixel(object.objectPosition());
                boolean found = false;
                for (Primitive block : blocks) {
                    found |= Math.abs((block.x(1) + block.x(2)) / 2.0 - foot.x()) < EPS
                            && Math.abs(block.y(2) - foot.y()) < EPS;
                }
                assertTrue("a block stands on the position of each object", found);
            }
            assertEquals("none outside the range", 0, list.outsideRange());
        }
    }

    @Test
    public void chaseGivesEachLevelItsColourAndTheOtherLevelsTheirNumber() {
        final List<SceneObject> objects = Arrays.asList(o(70.0, 0.0, 1), o(60.0, 1.0, 2), o(50.0, -1.0, 3),
                o(40.0, 0.5, 0), o(30.0, -0.5, -1), o(20.0, 0.0, 7));
        final String[] texts = {"", "", "3", "0", "-1", "7"};
        for (ChasePalette palette : PALETTES) {
            final List<Primitive> blocks = chase(scene(LANES, PATH, objects, null, null), palette, SIZES[0])
                    .ofKind(PrimitiveKind.OBJECT);
            assertEquals(objects.size(), blocks.size());
            for (int i = 0; i < blocks.size(); i++) {
                final int level = objects.get(i).level();
                assertEquals("level", level, blocks.get(i).level());
                assertEquals(palette + " colour of level " + level, levelColour(palette, level),
                        blocks.get(i).color());
                assertEquals("number of level " + level, texts[i], blocks.get(i).text());
            }
        }
    }

    @Test
    public void chaseDrawsTheBarAndTheLabelExactlyWhenTheSceneHasThePair() {
        final double[] distances = {0.0, 3.0, 18.4, 75.0, 149.9};
        for (ChasePalette palette : PALETTES) {
            for (int[] size : SIZES) {
                final SceneMapping m = SceneMapping.of(SceneLook.CHASE, size[0], size[1]);
                for (double distance : distances) {
                    final DrawList list = chase(scene(LANES, PATH, OBJECTS, distance, -2.6), palette, size);
                    final Primitive bar = only(list, PrimitiveKind.ACTED_ON_BAR);
                    assertEquals("no outside-range bar", 0, list.count(PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE));
                    final double row = m.toPixel(p(distance, 0.0)).y();
                    assertEquals("at its distance", row, bar.y(0), EPS);
                    assertEquals("at its distance", row, bar.y(1), EPS);
                    assertEquals("across the band, from 1.5 m left", m.toPixel(p(distance, 1.5)).x(), bar.x(0), EPS);
                    assertEquals("to 1.5 m right", m.toPixel(p(distance, -1.5)).x(), bar.x(1), EPS);
                    assertEquals(palette.actedOn(), bar.color());
                    assertEquals("0.25 m wide in perspective, from 2.5 px to 0.008 of the shorter side",
                            Math.max(2.5, Math.min(0.008 * Math.min(size[0], size[1]),
                                    0.25 * m.chasePxPerMetre(distance))), bar.size(), EPS);
                    final Primitive label = only(list, PrimitiveKind.ACTED_ON_LABEL);
                    assertEquals(ActedOnLabel.distanceText(distance) + "  -9 km/h", label.text());
                    assertEquals(palette.actedOn(), label.color());
                    assertEquals("the label's text colour", palette.labelText(), label.accent());
                    assertEquals("the label is drawn last", list.size() - 1, indexOf(list, label));
                    assertTrue("the label lies inside the area", label.x(1) >= 0.0 && label.y(1) >= 0.0
                            && label.x(2) <= size[0] && label.y(2) <= size[1]);
                }
                final DrawList other = chase(scene(LANES, PATH, OBJECTS, 18.4, 1.3), palette, size);
                assertEquals("18 m  +5 km/h", only(other, PrimitiveKind.ACTED_ON_LABEL).text());
                final DrawList none = chase(withoutActedOn(), palette, size);
                assertEquals("no bar without the pair", 0, none.count(PrimitiveKind.ACTED_ON_BAR)
                        + none.count(PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE));
                assertEquals("no label without the pair", 0, none.count(PrimitiveKind.ACTED_ON_LABEL));
                for (Primitive primitive : none.primitives()) {
                    assertTrue("no acted-on colour without the pair", primitive.color() != palette.actedOn()
                            && primitive.accent() != palette.actedOn());
                }
            }
        }
    }

    @Test
    public void chaseDrawsTheBarAtTheGivenDistanceAcrossThePathNeverOnABlock() {
        // The nearest object lies at 12 m and 3.5 m left; the scene's distance is 30 m. The bar keeps the scene's
        // distance and the own vehicle's line ahead, and no block takes the acted-on colour.
        final List<SceneObject> objects = Arrays.asList(o(12.0, 3.5, 1), o(30.0, -4.0, 2), o(80.0, 0.0, 1));
        for (ChasePalette palette : PALETTES) {
            final DrawList list = chase(scene(LANES, PATH, objects, 30.0, -2.6), palette, SIZES[0]);
            final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 720);
            final Primitive bar = only(list, PrimitiveKind.ACTED_ON_BAR);
            assertEquals("the bar's row is the scene's distance", m.toPixel(p(30.0, 0.0)).y(), bar.y(0), EPS);
            assertEquals("the bar is centred on the own vehicle's line ahead", 400.0, (bar.x(0) + bar.x(1)) / 2.0,
                    EPS);
            for (Primitive block : list.ofKind(PrimitiveKind.OBJECT)) {
                assertEquals("a block keeps its level's colour", levelColour(palette, block.level()), block.color());
                assertTrue("no block in the acted-on colour", block.accent() != palette.actedOn());
            }
            // The bar sits in the far-to-near order: after the block at 80 m, before those at 30 m and 12 m.
            final int at = indexOf(list, bar);
            for (Primitive block : list.ofKind(PrimitiveKind.OBJECT)) {
                final double ahead = m.toScene(block.x(0), block.y(2)).ahead();
                assertEquals("block at " + ahead + " m against the bar at 30 m", ahead <= 30.0 + EPS,
                        indexOf(list, block) > at);
            }
        }
    }

    @Test
    public void chaseDrawsNoPrimitiveForAValueTheSceneDoesNotGive() {
        final Set<PrimitiveKind> allowed = EnumSet.of(PrimitiveKind.BACKGROUND, PrimitiveKind.OWN_VEHICLE,
                PrimitiveKind.LANE_POINT, PrimitiveKind.PATH, PrimitiveKind.OBJECT, PrimitiveKind.OBJECT_OUTSIDE_RANGE,
                PrimitiveKind.ACTED_ON_BAR, PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE, PrimitiveKind.ACTED_ON_LABEL);
        for (ChasePalette palette : PALETTES) {
            final DrawList list = chase(full(), palette, SIZES[0]);
            int texts = 0;
            for (Primitive primitive : list.primitives()) {
                assertTrue("kind " + primitive.kind(), allowed.contains(primitive.kind()));
                if (!primitive.text().isEmpty()) {
                    texts++;
                }
            }
            assertEquals("the only texts: the label and the number of the level 3 object", 2, texts);
            final DrawList empty = chase(scene(Collections.<ScenePoint>emptyList(),
                    Collections.<ScenePoint>emptyList(), Collections.<SceneObject>emptyList(), null, null), palette,
                    SIZES[0]);
            for (Primitive primitive : empty.primitives()) {
                assertTrue("an empty scene draws the background and the own vehicle only, got " + primitive.kind(),
                        primitive.kind() == PrimitiveKind.BACKGROUND || primitive.kind() == PrimitiveKind.OWN_VEHICLE);
            }
            assertEquals("lanes, band, objects, bar and label give the rest", list.size(),
                    empty.size() + (LANES.size() - 1) + 1 + OBJECTS.size() + 2);
        }
    }

    @Test
    public void chaseMarksAnObjectOutsideItsRangeWithAnOpenBlockAtTheEdge() {
        final List<SceneObject> outside = Arrays.asList(o(-3.0, 0.0, 1), o(170.0, 2.0, 2), o(20.0, 40.0, 4));
        final DrawList list = chase(scene(LANES, PATH, outside, null, null), ChasePalette.DARK, SIZES[0]);
        final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 720);
        assertEquals("no plain block", 0, list.count(PrimitiveKind.OBJECT));
        assertEquals("each outside the range", 3, list.outsideRange());
        for (Primitive block : list.ofKind(PrimitiveKind.OBJECT_OUTSIDE_RANGE)) {
            assertEquals("an open block: a centre and two corners", 3, block.pointCount());
            final ScenePoint foot = m.toScene((block.x(1) + block.x(2)) / 2.0, block.y(2));
            assertTrue("at the range's edge: " + foot.ahead() + ", " + foot.left(), Math.abs(foot.ahead()) < EPS
                    || Math.abs(foot.ahead() - 160.0) < EPS
                    || Math.abs(Math.abs(m.toPixel(foot).x() - 400.0) - 400.0) < EPS);
            assertTrue("within the range's distances", foot.ahead() > -EPS && foot.ahead() < 160.0 + EPS);
            final double x = m.toPixel(foot).x();
            assertTrue("within the area's width", x > -EPS && x < 800.0 + EPS);
        }
        assertFalse(m.inRange(p(-3.0, 0.0)));
        assertFalse(m.inRange(p(170.0, 0.0)));
        assertFalse(m.inRange(p(20.0, 40.0)));
        assertTrue(m.inRange(p(0.0, 0.0)));
        assertTrue(m.inRange(p(160.0, 0.0)));
    }

    @Test
    public void chaseRefusesToLayOutWithoutAPalette() {
        try {
            SceneLayout.layout(full(), SceneLook.CHASE, 800, 720);
            fail("the chase look was laid out without a palette");
        } catch (IllegalArgumentException expected) {
            // refused
        }
        try {
            SceneLayout.layout(full(), SceneLook.CHASE, null, 800, 720);
            fail("the chase look was laid out with a null palette");
        } catch (IllegalArgumentException expected) {
            // refused
        }
    }

    @Test
    public void theOtherLooksDrawTheSameWhateverThePalette() {
        for (SceneLook look : new SceneLook[] {SceneLook.PLAN, SceneLook.ROAD, SceneLook.STRIP}) {
            final DrawList plain = SceneLayout.layout(full(), look, 800, 720);
            for (ChasePalette palette : PALETTES) {
                final DrawList with = SceneLayout.layout(full(), look, palette, 800, 720);
                assertEquals(look + ": same count", plain.size(), with.size());
                for (int i = 0; i < plain.size(); i++) {
                    assertEquals(look + " kind " + i, plain.get(i).kind(), with.get(i).kind());
                    assertEquals(look + " colour " + i, plain.get(i).color(), with.get(i).color());
                    assertEquals(look + " x " + i, plain.get(i).x(0), with.get(i).x(0), 0.0);
                    assertEquals(look + " y " + i, plain.get(i).y(0), with.get(i).y(0), 0.0);
                }
            }
        }
    }
}
