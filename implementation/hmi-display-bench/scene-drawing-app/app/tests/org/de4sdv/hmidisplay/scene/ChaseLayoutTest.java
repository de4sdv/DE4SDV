// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The chase look, redrawn to the lead's chase2 mockups (render.js): its camera, its geometry and its draw list. The
// expected numbers come from render.js's own formulas (proj, offsets, the car's box, pathLeftAt and the bar), run in
// node by lane J's expected.js; none comes from this code. The scene area is 800 x 720 px, a placeholder (the middle
// of the renderer's demo plane in the probe session's grab, 1920 x 720, not a scene area that the model sets), and
// 800 x 480 px as a second size.
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import org.junit.Test;

public class ChaseLayoutTest {

    private static final double EPS = 1e-6;
    private static final ChasePalette[] PALETTES = {ChasePalette.DARK, ChasePalette.LIGHT};
    /** A text width of 0.6 x the size per character: the tests' stand-in for the platform's measure. */
    private static final ChasePainter.TextWidth MEASURE = (text, size, bold) -> 0.6 * size * text.length();

    private static ScenePoint p(double ahead, double left) {
        return new ScenePoint(ahead, left);
    }

    private static SceneObject o(double ahead, double left, int level) {
        return new SceneObject(p(ahead, left), level);
    }

    private static List<ScenePoint> none() {
        return Collections.<ScenePoint>emptyList();
    }

    private static List<SceneObject> noObject() {
        return Collections.<SceneObject>emptyList();
    }

    private static DisplayScene scene(List<ScenePoint> lanes, List<ScenePoint> path, List<SceneObject> objects,
            Double distance, Double speed) {
        return new DisplayScene(100.0, lanes, path, objects, distance, speed);
    }

    private static DrawList chase(DisplayScene scene, ChasePalette palette, int w, int h) {
        return SceneLayout.layout(scene, SceneLook.CHASE, palette, w, h);
    }

    private static DrawList chase(DisplayScene scene) {
        return chase(scene, ChasePalette.DARK, 800, 720);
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

    private static List<ScenePoint> straightLane() {
        final List<ScenePoint> lane = new ArrayList<>();
        for (int ahead = 5; ahead <= 155; ahead += 10) {
            lane.add(p(ahead, 0.0));
        }
        return lane;
    }

    // The bent path of expected.js: (0, 0), (20, 1), (40, 2).
    private static final List<ScenePoint> BENT = Arrays.asList(p(0, 0), p(20, 1), p(40, 2));

    // ----- the camera (render.js proj)

    @Test
    public void chaseProjectsTheGroundAsRenderJsAt800x720() {
        final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 720);
        final double[][] rows = {{0.0, 548.0915378}, {10.0, 401.739686}, {33.0, 246.8247258}, {50.0, 190.9391429}};
        for (double[] row : rows) {
            final PixelPoint pixel = m.toPixel(p(row[0], 0.0));
            assertEquals("row of " + row[0] + " m", row[1], pixel.y(), EPS);
            assertEquals("centre column of " + row[0] + " m", 400.0, pixel.x(), EPS);
        }
        assertEquals("the horizon, cy - F tan(22 deg)", -10.0393388, m.chaseHorizonRow(), EPS);
        assertEquals("F = 1500 px at 720 px", 1500.0, m.chaseFocalPx(), EPS);
        final double[] up = m.chaseProject(22.8, 2.1, 2.0);
        assertEquals("a point above the ground: the label anchor of a car at 22.3 m, x", 332.2260613, up[0], EPS);
        assertEquals("y", 233.6158196, up[1], EPS);
    }

    @Test
    public void chaseProjectsTheGroundAsRenderJsAt800x480() {
        final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 480);
        final double[][] rows = {{0.0, 365.3943586}, {10.0, 267.8264573}, {33.0, 164.5498172}, {50.0, 127.2927619}};
        for (double[] row : rows) {
            assertEquals("row of " + row[0] + " m", row[1], m.toPixel(p(row[0], 0.0)).y(), EPS);
        }
        assertEquals("the horizon", -6.6928925, m.chaseHorizonRow(), EPS);
        assertEquals("F = 1500/720 x 480 px", 1000.0, m.chaseFocalPx(), EPS);
    }

    @Test
    public void chaseMapsEveryGroundPointBackWithin1e6Metres() {
        for (int[] size : new int[][] {{800, 720}, {800, 480}}) {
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

    // ----- the lane: two lines at +-1.75 m around the joined lane points, a faint fill between them

    private static double[] laneEdgeX(Primitive lane, double ahead, int side) {
        // edge points: the last 2n points, the left edge forward, then the right edge forward
        final int n = lane.pointCount() / 4;
        for (int i = 0; i < n; i++) {
            final int index = 2 * n + side * n + i;
            if (Math.abs(lane.y(index) - SceneMapping.of(SceneLook.CHASE, 800, 720)
                    .chaseProject(ahead, side == 0 ? 1.75 : -1.75, 0.02)[1]) < EPS) {
                return new double[] {lane.x(index), lane.y(index)};
            }
        }
        throw new AssertionError("no edge point at " + ahead + " m");
    }

    @Test
    public void chaseDrawsTheLaneLinesAtTheNominalHalfWidthAroundTheLanePoints() {
        final List<ScenePoint> lane = Arrays.asList(p(0, 0), p(10, 0), p(30, 0), p(60, 0));
        final Primitive drawn = only(chase(scene(lane, none(), noObject(), null, null)), PrimitiveKind.LANE);
        assertEquals("fill outline (2n) and both edges (n each)", 4 * lane.size(), drawn.pointCount());
        assertEquals("left line x at 10 m", 325.7463766, laneEdgeX(drawn, 10, 0)[0], EPS);
        assertEquals("right line x at 10 m", 474.2536234, laneEdgeX(drawn, 10, 1)[0], EPS);
        assertEquals("left line x at 30 m", 351.2946235, laneEdgeX(drawn, 30, 0)[0], EPS);
        assertEquals("right line x at 30 m", 448.7053765, laneEdgeX(drawn, 30, 1)[0], EPS);
        assertEquals("line width 2.6 px at 720 px", 2.6, drawn.size(), EPS);
        assertEquals("the road colour", ChasePalette.DARK.road(), drawn.color());
    }

    @Test
    public void chaseJoinsTheLanePointsSortedByTheirDistanceAhead() {
        final List<ScenePoint> shuffled = Arrays.asList(p(30, 0), p(0, 0), p(60, 0), p(10, 0));
        final Primitive drawn = only(chase(scene(shuffled, none(), noObject(), null, null)), PrimitiveKind.LANE);
        final int n = 4;
        for (int i = 1; i < n; i++) {
            assertTrue("the left edge runs away from the car", drawn.y(2 * n + i) < drawn.y(2 * n + i - 1));
        }
        assertEquals("near end of the fade, the row of 0 m", 548.0915378, drawn.aux(0), EPS);
        assertEquals("far end of the fade, the row of 60 m (visual horizon)",
                SceneMapping.of(SceneLook.CHASE, 800, 720).toPixel(p(ChaseLayout.visualAhead(60), 0)).y(),
                drawn.aux(1), EPS);
    }

    @Test
    public void chaseDrawsNoLaneWithFewerThanTwoLanePoints() {
        assertEquals(0, chase(scene(none(), none(), noObject(), null, null)).count(PrimitiveKind.LANE));
        assertEquals(0, chase(scene(Arrays.asList(p(10, 0)), none(), noObject(), null, null))
                .count(PrimitiveKind.LANE));
        assertEquals(0, chase(scene(none(), none(), noObject(), null, null)).count(PrimitiveKind.LANE_POINT));
    }

    // ----- the path: a ribbon 1.9 m wide

    @Test
    public void chaseDrawsThePathRibbonEdgesAlongTheLocalNormal() {
        final Primitive path = only(chase(scene(none(), BENT, noObject(), null, null)), PrimitiveKind.PATH);
        assertEquals(12, path.pointCount());
        final double[][] left = {{345.3363465, 547.9523325}, {334.4270028, 315.8461028}, {329.9273119, 220.1110793}};
        final double[][] right = {{454.4795734, 546.0732925}, {398.2811287, 315.2042739}, {375.0554471, 219.7907739}};
        for (int i = 0; i < 3; i++) {
            assertEquals("left edge x " + i, left[i][0], path.x(6 + i), EPS);
            assertEquals("left edge y " + i, left[i][1], path.y(6 + i), EPS);
            assertEquals("right edge x " + i, right[i][0], path.x(9 + i), EPS);
            assertEquals("right edge y " + i, right[i][1], path.y(9 + i), EPS);
        }
        assertEquals("edge width 1.8 px at 720 px", 1.8, path.size(), EPS);
        assertEquals(ChasePalette.DARK.path(), path.color());
    }

    // ----- the cars

    @Test
    public void chaseDrawsEachObjectAsACarOfOneNominalSizeWithItsRearCentreAtItsPosition() {
        final Primitive car = only(chase(scene(none(), none(), Arrays.asList(o(22.3, 2.1, 2)), null, null)),
                PrimitiveKind.OBJECT);
        assertEquals("rear centre x", 332.6400083, car.x(0), EPS);
        assertEquals("rear bottom y", 301.3181954, car.y(0), EPS);
        assertEquals("box left", 332.6400083 - 59.6617069 / 2, car.x(1), EPS);
        assertEquals("box top", 236.8415258, car.y(1), EPS);
        assertEquals("box right", 332.6400083 + 59.6617069 / 2, car.x(2), EPS);
        assertEquals("box bottom", 301.3181954, car.y(2), EPS);
        assertEquals("its width", 59.6617069, car.size(), EPS);
        assertEquals("its fog, (22.3 - 20)/140", 2.3 / 140.0, car.aux(0), EPS);
        assertEquals("not the acted-on object", 0.0, car.aux(1), 0.0);
    }

    @Test
    public void chaseColoursEachCarByItsLevel() {
        final List<SceneObject> objects = Arrays.asList(o(70, 0, 1), o(60, 1, 2), o(50, -1, 3), o(40, 0.5, 0),
                o(30, -0.5, -1), o(20, 0, 7));
        for (ChasePalette palette : PALETTES) {
            final List<Primitive> cars = chase(scene(none(), none(), objects, null, null), palette, 800, 720)
                    .ofKind(PrimitiveKind.OBJECT);
            assertEquals(objects.size(), cars.size());
            final int[] expected = {palette.level1(), palette.level2(), palette.levelOther(), palette.levelOther(),
                palette.levelOther(), palette.levelOther()};
            for (int i = 0; i < cars.size(); i++) {
                assertEquals(palette + " colour of level " + objects.get(i).level(), expected[i], cars.get(i).color());
                assertEquals("its level", objects.get(i).level(), cars.get(i).level());
                assertEquals("no number drawn", "", cars.get(i).text());
            }
        }
    }

    @Test
    public void chaseDrawsTheCarsFarToNear() {
        final List<SceneObject> objects = Arrays.asList(o(18.4, 0.2, 1), o(60, -7, 3), o(35, 3.5, 2));
        final List<Primitive> cars = chase(scene(none(), none(), objects, null, null)).ofKind(PrimitiveKind.OBJECT);
        final double[] rows = {
            SceneMapping.of(SceneLook.CHASE, 800, 720).toPixel(p(ChaseLayout.visualAhead(60), -7)).y(),
            SceneMapping.of(SceneLook.CHASE, 800, 720).toPixel(p(35, 3.5)).y(),
            SceneMapping.of(SceneLook.CHASE, 800, 720).toPixel(p(18.4, 0.2)).y()};
        for (int i = 0; i < 3; i++) {
            assertEquals("car " + i + " far to near", rows[i], cars.get(i).y(0), EPS);
        }
    }

    @Test
    public void chaseDrawsTheOwnCarLastBeforeTheVignetteWithItsRearAtMinus4Point5Metres() {
        for (DisplayScene s : Arrays.asList(scene(none(), none(), noObject(), null, null),
                scene(straightLane(), BENT, Arrays.asList(o(22.3, 2.1, 2)), 22.3, -4.1))) {
            final DrawList list = chase(s);
            final Primitive own = only(list, PrimitiveKind.OWN_VEHICLE);
            assertEquals("rear centre x", 400.0, own.x(0), EPS);
            assertEquals("rear bottom y", 654.3516438, own.y(0), EPS);
            assertEquals("box top", 485.9495085, own.y(1), EPS);
            assertEquals("its width", 127.309269, own.size(), EPS);
            assertEquals("the own car's colour", ChasePalette.DARK.ego(), own.color());
            assertEquals("drawn just before the vignette", list.size() - 2, indexOf(list, own));
            assertEquals("the vignette last", PrimitiveKind.VIGNETTE, list.get(list.size() - 1).kind());
        }
    }

    // ----- the object the system acts on

    @Test
    public void chaseRingsThePlacedObjectNearestTheActedOnDistanceWithin0Point6Metres() {
        final List<SceneObject> objects = Arrays.asList(o(55, 0, 1), o(22.3, 2.1, 2), o(22.8, -3, 1));
        final DrawList list = chase(scene(straightLane(), BENT, objects, 22.4, -4.1));
        int rings = 0;
        for (Primitive car : list.ofKind(PrimitiveKind.OBJECT)) {
            if (car.aux(1) == 1.0) {
                rings++;
                assertEquals("the nearest in distance ahead: 22.3 m, not 22.8 m", 332.6400083
                        + (SceneMapping.of(SceneLook.CHASE, 800, 720).toPixel(p(22.3, 2.1)).x() - 332.6400083),
                        car.x(0), EPS);
            }
        }
        assertEquals("one ring", 1, rings);
        assertEquals("no bar with a ringed object", 0, list.count(PrimitiveKind.ACTED_ON_BAR));
        final Primitive label = only(list, PrimitiveKind.ACTED_ON_LABEL);
        final double[] anchor = SceneMapping.of(SceneLook.CHASE, 800, 720).chaseProject(22.3 + 0.5, 2.1, 1.45 + 0.55);
        assertEquals("label above the roof, x", anchor[0], label.x(0), EPS);
        assertEquals("label above the roof, y - 4 px", anchor[1] - 4.0, label.y(0), EPS);
        final DrawList far = chase(scene(straightLane(), BENT, Arrays.asList(o(23.0, 2.1, 2)), 22.3, -4.1));
        for (Primitive car : far.ofKind(PrimitiveKind.OBJECT)) {
            assertEquals("0.7 m off: no ring", 0.0, car.aux(1), 0.0);
        }
        assertEquals("0.7 m off: the bar", 1, far.count(PrimitiveKind.ACTED_ON_BAR));
    }

    @Test
    public void chaseDrawsTheBarAcrossThePathAtItsLateralPositionWithoutSuchAnObject() {
        final DrawList list = chase(scene(none(), BENT, noObject(), 30.0, -2.6));
        final Primitive bar = only(list, PrimitiveKind.ACTED_ON_BAR);
        assertEquals("from pathLeftAt(30) + 1.25 = 2.75 m, x", 323.4629798, bar.x(0), EPS);
        assertEquals("y", 259.5168656, bar.y(0), EPS);
        assertEquals("to pathLeftAt(30) - 1.25 = 0.25 m, x", 393.0420891, bar.x(1), EPS);
        assertEquals("y", 259.5168656, bar.y(1), EPS);
        assertEquals("width max(4, 0.32 F / depth)", 8.906126, bar.size(), EPS);
        assertEquals(ChasePalette.DARK.accent(), bar.color());
        final Primitive label = only(list, PrimitiveKind.ACTED_ON_LABEL);
        final double[] anchor = SceneMapping.of(SceneLook.CHASE, 800, 720).chaseProject(30.0, 1.5, 0.9);
        assertEquals("label over the bar, x", anchor[0], label.x(0), EPS);
        assertEquals("label over the bar, y - 4 px", anchor[1] - 4.0, label.y(0), EPS);
        final Primitive straight = only(chase(scene(none(), Arrays.asList(p(0, 0), p(40, 0)), noObject(), 30.0,
                -2.6)), PrimitiveKind.ACTED_ON_BAR);
        assertEquals("a straight path: centred on 400", 400.0, (straight.x(0) + straight.x(1)) / 2.0, EPS);
        final Primitive noPath = only(chase(scene(none(), none(), noObject(), 30.0, -2.6)),
                PrimitiveKind.ACTED_ON_BAR);
        assertEquals("no path: centred on left 0", 400.0, (noPath.x(0) + noPath.x(1)) / 2.0, EPS);
    }

    @Test
    public void chaseLabelReadsTheDistanceAndTheSignedSpeed() {
        final double[][] cases = {{22.3, -4.1}, {18.4, 1.3}, {97.2, -0.08}, {46.7, 1.3}};
        final String[] texts = {"22 m  \u221215 km/h", "18 m  +5 km/h", "97 m  0 km/h", "47 m  +5 km/h"};
        for (int i = 0; i < cases.length; i++) {
            final DrawList list = chase(scene(none(), none(), noObject(), cases[i][0], cases[i][1]));
            assertEquals(texts[i], only(list, PrimitiveKind.ACTED_ON_LABEL).text());
        }
        final List<PaintOp> ops = ChasePainter.ops(chase(scene(none(), none(), noObject(), 22.3, -4.1)),
                ChasePalette.DARK, 800, 720, MEASURE);
        boolean big = false;
        boolean small = false;
        for (PaintOp op : ops) {
            if ("label-distance".equals(op.role())) {
                big = true;
                assertEquals("22 m", op.text());
                assertTrue("in bold", op.bold());
                assertEquals("19 px", 19.0, op.textSize(), EPS);
                assertEquals("pill text colour", ChasePalette.DARK.pillText(), op.color());
            }
            if ("label-speed".equals(op.role())) {
                small = true;
                assertEquals("\u221215 km/h", op.text());
                assertFalse("not bold", op.bold());
                assertEquals("15 px", 15.0, op.textSize(), EPS);
            }
        }
        assertTrue("both texts drawn", big && small);
    }

    @Test
    public void chaseKeepsTheLabelInsideTheArea() {
        final DisplayScene[] scenes = {
            scene(none(), none(), Arrays.asList(o(6.0, -7.0, 1)), 6.0, -4.1),     // far right
            scene(none(), none(), Arrays.asList(o(6.0, 7.0, 1)), 6.0, -4.1),      // far left
            scene(none(), none(), Arrays.asList(o(149.0, 0.0, 1)), 149.0, -4.1),  // near the top
            scene(none(), none(), noObject(), 0.2, -4.1),                         // near the own car
        };
        for (int[] size : new int[][] {{800, 720}, {800, 480}}) {
            for (DisplayScene s : scenes) {
                int pills = 0;
                for (PaintOp op : ChasePainter.ops(chase(s, ChasePalette.LIGHT, size[0], size[1]),
                        ChasePalette.LIGHT, size[0], size[1], MEASURE)) {
                    if ("pill".equals(op.role())) {
                        pills++;
                        final double[] b = op.bounds();
                        assertTrue("pill inside the area: " + Arrays.toString(b), b[0] >= 0 && b[1] >= 0
                                && b[2] <= size[0] && b[3] <= size[1]);
                    }
                }
                assertEquals("one pill", 1, pills);
            }
        }
    }

    private static double[] pillBounds(DrawList list, ChasePalette palette, int w, int h) {
        double[] bounds = null;
        for (PaintOp op : ChasePainter.ops(list, palette, w, h, MEASURE)) {
            if ("pill".equals(op.role())) {
                assertEquals("one pill", null, bounds);
                bounds = op.bounds();
            }
        }
        assertTrue("a pill was drawn", bounds != null);
        return bounds;
    }

    private static void assertPillClearsEveryCar(DrawList list, ChasePalette palette, int w, int h, String label) {
        final double s = h / 720.0;
        final double gap = 4.0 * s;
        final double[] pill = pillBounds(list, palette, w, h);
        assertTrue(label + " pill inside area: " + Arrays.toString(pill),
                pill[0] >= 8.0 * s - EPS && pill[1] >= 8.0 * s - EPS
                        && pill[2] <= w - 8.0 * s + EPS && pill[3] <= h - 8.0 * s + EPS);
        for (Primitive p : list.primitives()) {
            final PrimitiveKind k = p.kind();
            if (k != PrimitiveKind.OBJECT && k != PrimitiveKind.OBJECT_OUTSIDE_RANGE
                    && k != PrimitiveKind.OWN_VEHICLE) {
                continue;
            }
            if (p.size() < 2.0 || p.y(0) - p.y(1) < 2.0) {
                continue;
            }
            final boolean overlaps = pill[2] > p.x(1) - gap + 1e-6 && pill[0] < p.x(2) + gap - 1e-6
                    && pill[3] > p.y(1) - gap + 1e-6 && pill[1] < p.y(2) + gap - 1e-6;
            assertFalse(label + " pill " + Arrays.toString(pill) + " overlaps " + k + " [" + p.x(1) + ", " + p.y(1)
                    + ", " + p.x(2) + ", " + p.y(2) + "] with gap " + gap, overlaps);
        }
    }

    @Test
    public void chasePillClearsAnAdjacentCarWithoutCoveringIt() {
        final DisplayScene s = scene(straightLane(), Arrays.asList(p(2, 0), p(18.4, 0.1)),
                Arrays.asList(o(18.4, 0.2, 1), o(35.0, 3.5, 2)), 18.4, -2.6);
        for (int[] size : new int[][] {{800, 720}, {800, 480}}) {
            assertPillClearsEveryCar(chase(s, ChasePalette.DARK, size[0], size[1]), ChasePalette.DARK,
                    size[0], size[1], "own-lane-near " + size[0] + "x" + size[1]);
        }
    }

    @Test
    public void chasePillClearsFarCarsBehindTheAnchor() {
        final DisplayScene mid = scene(straightLane(), Arrays.asList(p(2, 0), p(46.7, -0.2)),
                Arrays.asList(o(46.7, -0.3, 1), o(70.0, -3.4, 2), o(60.0, -7.0, 3)), 46.7, 1.3);
        final DisplayScene far = scene(straightLane(), Arrays.asList(p(2, 0), p(97.2, 0.3)),
                Arrays.asList(o(97.2, 0.4, 1), o(120.0, 3.6, 2)), 97.2, -0.08);
        for (int[] size : new int[][] {{800, 720}, {800, 480}}) {
            assertPillClearsEveryCar(chase(mid, ChasePalette.DARK, size[0], size[1]), ChasePalette.DARK,
                    size[0], size[1], "own-lane-mid " + size[0] + "x" + size[1]);
            assertPillClearsEveryCar(chase(far, ChasePalette.DARK, size[0], size[1]), ChasePalette.DARK,
                    size[0], size[1], "own-lane-far " + size[0] + "x" + size[1]);
        }
    }

    @Test
    public void chasePillLiftsAboveTheActedOnCarAtCloseRange() {
        for (double ahead : new double[] {5.0, 8.0}) {
            final DisplayScene s = scene(straightLane(), Arrays.asList(p(0, 0), p(ahead, 0)),
                    Arrays.asList(o(ahead, 0.0, 1)), ahead, -5.0);
            for (int[] size : new int[][] {{800, 720}, {800, 480}}) {
                final DrawList list = chase(s, ChasePalette.DARK, size[0], size[1]);
                assertPillClearsEveryCar(list, ChasePalette.DARK, size[0], size[1],
                        "close " + ahead + " m " + size[0] + "x" + size[1]);
                final Primitive car = only(list, PrimitiveKind.OBJECT);
                final double[] pill = pillBounds(list, ChasePalette.DARK, size[0], size[1]);
                assertTrue("close " + ahead + " m pill stays above the acted-on car",
                        pill[3] <= car.y(1) - 4.0 * (size[1] / 720.0) + 1e-6);
            }
        }
    }

    @Test
    public void chasePillStaysAtItsDefaultPlaceWhenNoCarIsInTheWay() {
        final DisplayScene cutIn = scene(straightLane(), Arrays.asList(p(2, 0), p(40, 0)),
                Arrays.asList(o(55.0, 0.0, 1), o(22.3, 2.1, 2)), 22.3, -4.1);
        final DrawList list = chase(cutIn, ChasePalette.DARK, 800, 720);
        final Primitive label = only(list, PrimitiveKind.ACTED_ON_LABEL);
        final double[] pill = pillBounds(list, ChasePalette.DARK, 800, 720);
        final double pw = 16.0 + MEASURE.width("22 m", 19.0, true) + 10.0
                + MEASURE.width("−15 km/h", 15.0, false) + 16.0;
        final double expectedX = Math.max(8.0, Math.min(800.0 - pw - 8.0, label.x(0) - pw / 2.0));
        final double expectedY = Math.max(8.0, Math.min(720.0 - 32.0 - 8.0, label.y(0) - 32.0));
        assertEquals("default x", expectedX, pill[0], EPS);
        assertEquals("default y", expectedY, pill[1], EPS);
    }

    @Test
    public void chaseDrawsNoActedOnMarkWithoutThePair() {
        for (ChasePalette palette : PALETTES) {
            final DrawList list = chase(scene(straightLane(), BENT, Arrays.asList(o(22.3, 2.1, 2)), null, null),
                    palette, 800, 720);
            assertEquals(0, list.count(PrimitiveKind.ACTED_ON_BAR) + list.count(PrimitiveKind.ACTED_ON_LABEL));
            for (Primitive car : list.ofKind(PrimitiveKind.OBJECT)) {
                assertEquals("no ring", 0.0, car.aux(1), 0.0);
            }
            for (PaintOp op : ChasePainter.ops(list, palette, 800, 720, MEASURE)) {
                assertTrue("no ring, pill or bar drawn: " + op.role(), !op.role().startsWith("ring")
                        && !op.role().startsWith("pill") && !op.role().startsWith("bar"));
            }
        }
    }

    // ----- the ticks and what is never drawn

    @Test
    public void chaseDrawsDistanceTicksAt10To80AndLabels10To50BeforeTheLaneAndPath() {
        final DrawList list = chase(scene(straightLane(), BENT, noObject(), null, null));
        final List<Primitive> ticks = list.ofKind(PrimitiveKind.SCALE_TICK);
        final List<Primitive> labels = list.ofKind(PrimitiveKind.SCALE_LABEL);
        assertEquals(8, ticks.size());
        assertEquals(5, labels.size());
        final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 720);
        for (int i = 0; i < 8; i++) {
            final double ahead = ChaseLayout.visualAhead(10.0 * (i + 1));
            assertEquals("tick row", m.toPixel(p(ahead, 4.2)).y(), ticks.get(i).y(0), EPS);
            assertEquals("tick from 4.2 m left", m.toPixel(p(ahead, 4.2)).x(), ticks.get(i).x(0), EPS);
            assertEquals("to 4.2 m right", m.toPixel(p(ahead, -4.2)).x(), ticks.get(i).x(1), EPS);
        }
        for (int i = 0; i < 5; i++) {
            final double ahead = 10.0 * (i + 1);
            assertEquals((i + 1) * 10 + " m", labels.get(i).text());
            assertEquals("at left -4.5 m, 4 px on", m.toPixel(p(ahead, -4.5)).x() + 4.0, labels.get(i).x(0), EPS);
        }
        final int lane = indexOf(list, only(list, PrimitiveKind.LANE));
        final int path = indexOf(list, only(list, PrimitiveKind.PATH));
        for (Primitive tick : ticks) {
            assertTrue("ticks before the lane and the path", indexOf(list, tick) < lane && lane < path);
        }
    }

    @Test
    public void chaseDrawsNoPrimitiveForAValueTheSceneDoesNotGive() {
        final Set<PrimitiveKind> allowed = EnumSet.of(PrimitiveKind.BACKGROUND, PrimitiveKind.SCALE_TICK,
                PrimitiveKind.SCALE_LABEL, PrimitiveKind.LANE, PrimitiveKind.PATH, PrimitiveKind.OBJECT,
                PrimitiveKind.OBJECT_OUTSIDE_RANGE, PrimitiveKind.ACTED_ON_BAR, PrimitiveKind.ACTED_ON_LABEL,
                PrimitiveKind.OWN_VEHICLE, PrimitiveKind.VIGNETTE);
        for (ChasePalette palette : PALETTES) {
            final DrawList list = chase(scene(straightLane(), BENT, Arrays.asList(o(22.3, 2.1, 2), o(55, 0, 1)),
                    30.0, -2.6), palette, 800, 720);
            for (Primitive primitive : list.primitives()) {
                assertTrue("kind " + primitive.kind(), allowed.contains(primitive.kind()));
                if (!primitive.text().isEmpty()) {
                    assertTrue("only the label and the tick labels carry a text: " + primitive.kind(),
                            primitive.kind() == PrimitiveKind.ACTED_ON_LABEL
                                    || primitive.kind() == PrimitiveKind.SCALE_LABEL);
                }
            }
            final DrawList empty = chase(scene(none(), none(), noObject(), null, null), palette, 800, 720);
            for (Primitive primitive : empty.primitives()) {
                assertTrue("an empty scene draws the look's own marks only, got " + primitive.kind(),
                        EnumSet.of(PrimitiveKind.BACKGROUND, PrimitiveKind.SCALE_TICK, PrimitiveKind.SCALE_LABEL,
                                PrimitiveKind.OWN_VEHICLE, PrimitiveKind.VIGNETTE).contains(primitive.kind()));
            }
        }
    }

    @Test
    public void chaseMarksAnObjectOutsideItsRangeAtTheEdge() {
        final List<SceneObject> outside = Arrays.asList(o(-3.0, 0.0, 1), o(170.0, 2.0, 2), o(20.0, 40.0, 4));
        final DrawList list = chase(scene(none(), none(), outside, null, null));
        assertEquals("no plain car", 0, list.count(PrimitiveKind.OBJECT));
        assertEquals("each outside the range", 3, list.outsideRange());
        for (Primitive car : list.ofKind(PrimitiveKind.OBJECT_OUTSIDE_RANGE)) {
            assertTrue("within the area's width", car.x(0) > -EPS && car.x(0) < 800.0 + EPS);
        }
        final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 720);
        assertFalse(m.inRange(p(-3.0, 0.0)));
        assertFalse(m.inRange(p(170.0, 0.0)));
        assertFalse(m.inRange(p(20.0, 40.0)));
        assertTrue(m.inRange(p(0.0, 0.0)));
        assertTrue(m.inRange(p(160.0, 0.0)));
    }

    @Test
    public void chaseRefusesToLayOutWithoutAPalette() {
        final DisplayScene s = scene(straightLane(), BENT, noObject(), null, null);
        try {
            SceneLayout.layout(s, SceneLook.CHASE, 800, 720);
            fail("the chase look was laid out without a palette");
        } catch (IllegalArgumentException expected) {
            // refused
        }
        try {
            SceneLayout.layout(s, SceneLook.CHASE, null, 800, 720);
            fail("the chase look was laid out with a null palette");
        } catch (IllegalArgumentException expected) {
            // refused
        }
    }

    @Test
    public void theOtherLooksDrawTheSameWhateverThePalette() {
        final DisplayScene s = scene(straightLane(), BENT, Arrays.asList(o(22.3, 2.1, 2)), 30.0, -2.6);
        for (SceneLook look : new SceneLook[] {SceneLook.PLAN, SceneLook.ROAD, SceneLook.STRIP}) {
            final DrawList plain = SceneLayout.layout(s, look, 800, 720);
            for (ChasePalette palette : PALETTES) {
                final DrawList with = SceneLayout.layout(s, look, palette, 800, 720);
                assertEquals(look + ": same count", plain.size(), with.size());
                for (int i = 0; i < plain.size(); i++) {
                    assertEquals(look + " kind " + i, plain.get(i).kind(), with.get(i).kind());
                    assertEquals(look + " colour " + i, plain.get(i).color(), with.get(i).color());
                    assertEquals(look + " x " + i, plain.get(i).x(0), with.get(i).x(0), 0.0);
                }
            }
        }
    }

    @Test
    public void chasePillStaysStrictlyAboveTargetCarWhenActedOnDistanceLagsObjectBox() {
        final double[][] cases = {
            {43.6, 58.6},
            {24.8, 27.4},
            {10.8, 13.2},
            {5.0, 7.2},
        };
        for (double[] tc : cases) {
            final DisplayScene s = scene(straightLane(), Arrays.asList(p(5, 0), p(40, 0)),
                    Arrays.asList(o(tc[1], 0.0, 1)), tc[0], -10.0);
            for (int[] size : new int[][] {{800, 720}, {1920, 720}, {800, 480}}) {
                final DrawList list = chase(s, ChasePalette.DARK, size[0], size[1]);
                assertPillClearsEveryCar(list, ChasePalette.DARK, size[0], size[1],
                        "lag " + tc[0] + "/" + tc[1] + " " + size[0] + "x" + size[1]);
                final Primitive car = only(list, PrimitiveKind.OBJECT);
                final double[] pill = pillBounds(list, ChasePalette.DARK, size[0], size[1]);
                assertTrue("lag " + tc[0] + "/" + tc[1] + " pill must stay above car roof, not below",
                        pill[3] <= car.y(1) - 4.0 * (size[1] / 720.0) + 1e-6);
            }
        }
    }

    @Test
    public void chaseSoftHorizonKeepsZeroToFiftyExactAndCompressesFarObjectsWithin70Metres() {
        for (double a = 0.0; a <= 50.0; a += 5.0) {
            assertEquals("exact up to 50 m", a, ChaseLayout.visualAhead(a), EPS);
        }
        double prev = 50.0;
        for (double a : new double[] {60.0, 80.0, 100.0, 120.0, 150.0}) {
            final double va = ChaseLayout.visualAhead(a);
            assertTrue("monotone increasing above 50 m", va > prev);
            assertTrue("bounded below 70 m soft horizon", va < 70.0);
            prev = va;
        }
        // True distance remains verbatim on the distance pill even when compressed to the soft horizon.
        final DrawList far = chase(scene(Arrays.asList(p(5, 0), p(40, 0)), Arrays.asList(p(5, 0), p(40, 0)),
                Arrays.asList(o(149.0, 0.0, 1)), 149.0, -15.8));
        assertEquals("149 m  −57 km/h", only(far, PrimitiveKind.ACTED_ON_LABEL).text());
        final Primitive car = only(far, PrimitiveKind.OBJECT);
        final SceneMapping m = SceneMapping.of(SceneLook.CHASE, 800, 720);
        assertEquals("far car rear placed at visualAhead(149)", m.toPixel(p(ChaseLayout.visualAhead(149.0), 0.0)).y(),
                car.y(0), EPS);
        assertEquals("far car fog uses true unwarped distance", ChaseLayout.fog(149.0), car.aux(0), EPS);
    }
}
