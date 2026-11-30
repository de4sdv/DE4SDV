package org.de4sdv.hmidisplay.render;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import android.graphics.Bitmap;
import android.graphics.Paint;
import android.graphics.Typeface;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.de4sdv.hmidisplay.scene.ChasePalette;
import org.de4sdv.hmidisplay.scene.ChaseTypefaces;
import org.de4sdv.hmidisplay.scene.DisplayScene;
import org.de4sdv.hmidisplay.scene.SceneLook;
import org.de4sdv.hmidisplay.scene.SceneObject;
import org.de4sdv.hmidisplay.scene.ScenePoint;
import org.de4sdv.hmidisplay.scene.SceneView;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.ConscryptMode;
import org.robolectric.annotation.GraphicsMode;

/**
 * The chase look's pixels, drawn by SceneView in Robolectric's native graphics, against values computed here from
 * the lead's chase2 mockups (render.js): its projection, its fog, its car's box and colours, its pill and its
 * vignette, re-written in this test from render.js and never taken from the app's code. Each probe states its
 * tolerance per channel: the drawing tolerance of the display is not set (GAP-HMI-003), so these tolerances say only
 * how close the host render comes to the mockup's formula.
 */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@ConscryptMode(ConscryptMode.Mode.OFF)
@Config(manifest = Config.NONE, sdk = 35)
public class ChaseRenderTest {
  static final int W = 800;
  static final int H = 720;

  // ----- render.js, re-written: proj, fogT, mix, rgba's truncation, the car's box, the vignette

  static double[] proj(double a, double l, double z) {
    double th = Math.toRadians(22.0);
    double d = a - (-4.5 - 20.0);
    double h = z - 9.0;
    double depth = d * Math.cos(th) - h * Math.sin(th);
    double up = d * Math.sin(th) + h * Math.cos(th);
    return new double[] {W / 2.0 - 1500.0 * l / depth, 596.0 - 1500.0 * up / depth, depth};
  }

  static double fogT(double a) {
    return Math.max(0, Math.min(0.8, (a - 20) / 140));
  }

  static int[] rgb(int argb) {
    return new int[] {(argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF};
  }

  /** render.js C(k, add): base x k + add, clamped, mixed with the fog by t, each channel truncated. */
  static double[] carColour(int base, int fog, double k, double add, double t) {
    int[] b = rgb(base);
    int[] f = rgb(fog);
    double[] out = new double[3];
    for (int i = 0; i < 3; i++) {
      double v = Math.max(0, Math.min(255, b[i] * k + add));
      out[i] = (int) (v + (f[i] - v) * t);
    }
    return out;
  }

  /** Soft visual horizon matching ChaseLayout.visualAhead: exact up to 50 m, framed into 50..70 m beyond. */
  static double visualAhead(double a) {
    if (a <= 50.0) {
      return a;
    }
    return 50.0 + 20.0 * (1.0 - Math.exp(-(a - 50.0) / 35.0));
  }

  /** The car's box: {cx, yt, w, h}. */
  static double[] box(double a, double l) {
    double va = visualAhead(a);
    double[] rb = proj(va, l, 0);
    double[] rbL = proj(va, l + 0.93, 0);
    double[] rbR = proj(va, l - 0.93, 0);
    double[] top = proj(va + 4.5 * 0.78, l, 1.45);
    double[] front = proj(va + 4.5, l, 0.75);
    double w = Math.abs(rbR[0] - rbL[0]);
    double yt = Math.min(top[1], front[1]);
    return new double[] {rb[0], yt, w, rb[1] - yt};
  }

  /** The vignette over a colour: the radial gradient from 0.35 H to 0.85 H around (W/2, 0.55 H). */
  static double[] vignette(double[] c, ChasePalette palette, double x, double y) {
    double r = Math.hypot(x - W / 2.0, y - 0.55 * H);
    double share = Math.max(0, Math.min(1, (r - 0.35 * H) / (0.5 * H)));
    double alpha = share * (palette == ChasePalette.DARK ? 0.45 : 0.12);
    int[] v = palette == ChasePalette.DARK ? new int[] {0, 0, 0} : new int[] {60, 70, 85};
    return new double[] {c[0] + (v[0] - c[0]) * alpha, c[1] + (v[1] - c[1]) * alpha, c[2] + (v[2] - c[2]) * alpha};
  }

  static double[] lerp(double[] a, double[] b, double t) {
    return new double[] {a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t};
  }

  static double[] of(int argb) {
    int[] c = rgb(argb);
    return new double[] {c[0], c[1], c[2]};
  }

  static int maxDiff(double[] expected, int pixel) {
    int[] p = rgb(pixel);
    int worst = 0;
    for (int i = 0; i < 3; i++) {
      worst = Math.max(worst, (int) Math.round(Math.abs(expected[i] - p[i])));
    }
    return worst;
  }

  static String show(double[] c) {
    return String.format("(%.1f, %.1f, %.1f)", c[0], c[1], c[2]);
  }

  // ----- the scenes

  static ScenePoint p(double ahead, double left) {
    return new ScenePoint(ahead, left);
  }

  static List<ScenePoint> straight(double from, double to, double step) {
    List<ScenePoint> out = new ArrayList<>();
    for (double a = from; a <= to + 1e-9; a += step) {
      out.add(p(a, 0.0));
    }
    return out;
  }

  static DisplayScene scene(List<ScenePoint> lanes, List<ScenePoint> path, List<SceneObject> objects, Double d,
      Double v) {
    return new DisplayScene(100.0, lanes, path, objects, d, v);
  }

  static Bitmap draw(DisplayScene scene, ChasePalette palette) {
    SceneView view = new SceneView(RuntimeEnvironment.getApplication(), SceneLook.CHASE, palette);
    view.showScene(scene);
    return PngRenderer.drawScene(view, W, H);
  }

  static final ChasePalette[] PALETTES = {ChasePalette.DARK, ChasePalette.LIGHT};

  @Test
  public void eachCarsRoofCentreHasItsLevelColourWithin8PerChannel() {
    // Three cars apart from each other, levels 2, 1 and 3; no pair, so no ring and no pill.
    List<SceneObject> objects = Arrays.asList(new SceneObject(p(22.3, 2.1), 2), new SceneObject(p(35.0, -3.5), 1),
        new SceneObject(p(50.0, 0.0), 3));
    for (ChasePalette palette : PALETTES) {
      Bitmap b = draw(scene(Collections.emptyList(), Collections.emptyList(), objects, null, null), palette);
      for (SceneObject o : objects) {
        double a = o.objectPosition().ahead();
        double[] bx = box(a, o.objectPosition().left());
        int base = o.level() == 1 ? palette.level1() : o.level() == 2 ? palette.level2() : palette.levelOther();
        int x = (int) Math.floor(bx[0]);
        int y = (int) Math.floor(bx[1] + 0.47 * bx[3]);
        // the roof panel's gradient, from row Y(0.36) with C(1.12, 10) to row Y(0.58) with C(1.02, 4)
        double share = (y + 0.5 - (bx[1] + 0.36 * bx[3])) / (0.22 * bx[3]);
        double[] expected = vignette(lerp(carColour(base, palette.fog(), 1.12, 10, fogT(a)),
            carColour(base, palette.fog(), 1.02, 4, fogT(a)), share), palette, x + 0.5, y + 0.5);
        int pixel = b.getPixel(x, y);
        System.out.println("PIXELCHECK chase-roof " + palette + " level " + o.level() + " (" + x + ", " + y
            + ") expected " + show(expected) + " got " + String.format("%08x", pixel));
        assertTrue(palette + " roof of the level " + o.level() + " car at (" + x + ", " + y + "): expected "
            + show(expected) + ", got " + String.format("%08x", pixel), maxDiff(expected, pixel) <= 8);
      }
    }
  }

  @Test
  public void theRingOfTheActedOnCarHasTheAccentColourOnTheRingWithin24PerChannel() {
    for (ChasePalette palette : PALETTES) {
      Bitmap b = draw(scene(straight(5, 155, 10), straight(2, 100, 2),
          Arrays.asList(new SceneObject(p(22.3, 2.1), 2), new SceneObject(p(55.0, 0.0), 1)), 22.3, -4.1), palette);
      double[] bx = box(22.3, 2.1);
      double rx = bx[2] * 0.78;
      int y = (int) Math.floor(bx[1] + 0.9 * bx[3]);
      int best = 255;
      int at = -1;
      for (int x = (int) Math.floor(bx[0] - rx) - 1; x <= (int) Math.floor(bx[0] - rx) + 1; x++) {
        int d = maxDiff(vignette(of(palette.accent()), palette, x + 0.5, y + 0.5), b.getPixel(x, y));
        if (d < best) {
          best = d;
          at = x;
        }
      }
      System.out.println("PIXELCHECK chase-ring " + palette + " (" + at + ", " + y + ") off the accent by " + best);
      assertTrue(palette + ": the ring's left end at row " + y + " is off the accent by " + best, best <= 24);
      // and no ring without the pair
      Bitmap none = draw(scene(straight(5, 155, 10), straight(2, 100, 2),
          Arrays.asList(new SceneObject(p(22.3, 2.1), 2), new SceneObject(p(55.0, 0.0), 1)), null, null), palette);
      int worst = 0;
      for (int x = (int) Math.floor(bx[0] - rx) - 1; x <= (int) Math.floor(bx[0] - rx) + 1; x++) {
        worst = Math.max(worst, 255 - maxDiff(vignette(of(palette.accent()), palette, x + 0.5, y + 0.5),
            none.getPixel(x, y)));
      }
      assertTrue(palette + ": without the pair, the ring's place is far from the accent", worst < 255 - 40);
    }
  }

  @Test
  public void theLabelIsAnAccentPillWithItsTextAboveTheRoof() {
    for (ChasePalette palette : PALETTES) {
      Bitmap b = draw(scene(Collections.emptyList(), Collections.emptyList(),
          Collections.singletonList(new SceneObject(p(22.3, 2.1), 2)), 22.3, -4.1), palette);
      double[] anchor = proj(22.3 + 0.5, 2.1, 1.45 + 0.55);
      double bottom = anchor[1] - 4;
      double top = bottom - 32;
      int px = (int) Math.floor(anchor[0]);
      int py = (int) Math.floor(bottom - 4);
      int pixel = b.getPixel(px, py);
      double[] expected = vignette(of(palette.accent()), palette, px + 0.5, py + 0.5);
      System.out.println("PIXELCHECK chase-pill " + palette + " (" + px + ", " + py + ") expected " + show(expected)
          + " got " + String.format("%08x", pixel));
      assertTrue(palette + ": the pill's lower part at (" + px + ", " + py + ") is the accent: " + show(expected)
          + " vs " + String.format("%08x", pixel), maxDiff(expected, pixel) <= 6);
      int white = 0;
      for (int y = (int) Math.ceil(top); y < (int) Math.floor(bottom); y++) {
        for (int x = Math.max(0, px - 120); x < Math.min(W, px + 120); x++) {
          int[] c = rgb(b.getPixel(x, y));
          if (c[0] > 225 && c[1] > 225 && c[2] > 225) {
            white++;
          }
        }
      }
      System.out.println("PIXELCHECK chase-pill-text " + palette + " " + white + " text pixels");
      assertTrue(palette + ": the pill holds its white text, " + white + " pixels", white > 60);
    }
  }

  @Test
  public void theOwnCarsLightBarHasTheTailColourInItsRowBand() {
    for (ChasePalette palette : PALETTES) {
      Bitmap b = draw(scene(Collections.emptyList(), Collections.emptyList(), Collections.emptyList(), null, null),
          palette);
      double[] bx = box(-4.5, 0.0);
      double barTop = bx[1] + 0.815 * bx[3];
      double barHeight = Math.max(1.5, bx[3] * 0.028);
      int y = (int) Math.floor(barTop + barHeight / 2);
      for (int x : new int[] {400, 360, 440}) {
        int pixel = b.getPixel(x, y);
        double[] expected = vignette(of(palette.tail()), palette, x + 0.5, y + 0.5);
        System.out.println("PIXELCHECK chase-own-lightbar " + palette + " (" + x + ", " + y + ") expected "
            + show(expected) + " got " + String.format("%08x", pixel));
        assertTrue(palette + ": the own car's light bar at (" + x + ", " + y + ")", maxDiff(expected, pixel) <= 10);
      }
    }
  }

  @Test
  public void theLanePointsShowAtTheirPerceivedPositionsAndNoFabricatedSideLaneLinesAppear() {
    for (ChasePalette palette : PALETTES) {
      Bitmap empty = draw(scene(Collections.emptyList(), Collections.emptyList(), Collections.emptyList(), null,
          null), palette);
      Bitmap lane = draw(scene(straight(10, 40, 10), Collections.emptyList(), Collections.emptyList(), null, null),
          palette);
      Bitmap noLane = draw(scene(Collections.emptyList(), straight(2, 100, 2),
          Collections.singletonList(new SceneObject(p(90.0, -6.0), 1)), null, null), palette);
      int checked = 0;
      for (double a = 10; a <= 40; a += 10) {
        // Perceived centerline dot at (a, 0) must visibly differ from the empty ground.
        double[] center = proj(a, 0.0, 0.02);
        int cx = (int) Math.floor(center[0]);
        int cy = (int) Math.floor(center[1]);
        int dc = maxDiff(of(empty.getPixel(cx, cy)), lane.getPixel(cx, cy));
        System.out.println("PIXELCHECK chase-lane-point " + palette + " " + a + " m at (" + cx + ", " + cy
            + "): differs from empty by " + dc);
        assertTrue(palette + ": perceived lane point at " + a + " m (" + cx + ", " + cy + ")", dc >= 15);
        // No fabricated side lane lines at +-1.75 m.
        for (double l : new double[] {1.75, -1.75}) {
          double[] side = proj(a, l, 0.02);
          int sx = (int) Math.floor(side[0]);
          int sy = (int) Math.floor(side[1]);
          assertEquals(palette + ": no fabricated side lane line at " + a + " m, " + l + " m",
              String.format("%08x", empty.getPixel(sx, sy)), String.format("%08x", lane.getPixel(sx, sy)));
          assertEquals(palette + ": no side lane line without lane points at (" + sx + ", " + sy + ")",
              String.format("%08x", empty.getPixel(sx, sy)), String.format("%08x", noLane.getPixel(sx, sy)));
        }
        checked++;
      }
      assertEquals(4, checked);
    }
  }

  @Test
  public void darkAndLightDifferAsThePalettesSay() {
    double horizon = 596.0 - 1500.0 * Math.tan(Math.toRadians(22.0));
    for (ChasePalette palette : PALETTES) {
      Bitmap b = draw(scene(Collections.emptyList(), Collections.emptyList(), Collections.emptyList(), null, null),
          palette);
      for (int[] probe : new int[][] {{100, 700}, {100, 300}, {700, 120}}) {
        // the ground's gradient from the horizon (0) over the ground's mid stop (0.35) to the ground near (1)
        double share = (probe[1] + 0.5 - horizon) / (H - horizon);
        double[] ground = share < 0.35 ? lerp(of(palette.horizon()), of(palette.groundMid()), share / 0.35)
            : lerp(of(palette.groundMid()), of(palette.groundNear()), (share - 0.35) / 0.65);
        double[] expected = vignette(ground, palette, probe[0] + 0.5, probe[1] + 0.5);
        int pixel = b.getPixel(probe[0], probe[1]);
        System.out.println("PIXELCHECK chase-ground " + palette + " (" + probe[0] + ", " + probe[1] + ") expected "
            + show(expected) + " got " + String.format("%08x", pixel));
        assertTrue(palette + ": the ground at (" + probe[0] + ", " + probe[1] + "): expected " + show(expected)
            + ", got " + String.format("%08x", pixel), maxDiff(expected, pixel) <= 4);
      }
    }
  }

  @Test
  public void chaseUsesTheBundledDejaVuSansFontInsteadOfDefaultRoboto() {
    Typeface regular = ChaseTypefaces.regular(RuntimeEnvironment.getApplication());
    Typeface bold = ChaseTypefaces.bold(RuntimeEnvironment.getApplication());
    assertTrue("regular typeface is not the platform default", regular != null && regular != Typeface.DEFAULT);
    assertTrue("bold typeface is not the platform default bold", bold != null && bold != Typeface.DEFAULT_BOLD);
    Paint pDefault = new Paint(Paint.ANTI_ALIAS_FLAG);
    Paint pChase = new Paint(Paint.ANTI_ALIAS_FLAG);
    pDefault.setTypeface(Typeface.DEFAULT_BOLD);
    pDefault.setTextSize(19f);
    pChase.setTypeface(bold);
    pChase.setTextSize(19f);
    float robotoBig = pDefault.measureText("22 m");
    float dejavuBig = pChase.measureText("22 m");
    pDefault.setTypeface(Typeface.DEFAULT);
    pDefault.setTextSize(15f);
    pChase.setTypeface(regular);
    pChase.setTextSize(15f);
    float robotoSmall = pDefault.measureText("−15 km/h");
    float dejavuSmall = pChase.measureText("−15 km/h");
    float robotoPillW = 16f + robotoBig + 10f + robotoSmall + 16f;
    float dejavuPillW = 16f + dejavuBig + 10f + dejavuSmall + 16f;
    System.out.println("PIXELCHECK chase-font roboto=(" + robotoBig + "," + robotoSmall + ",pw=" + robotoPillW
        + ") dejavu=(" + dejavuBig + "," + dejavuSmall + ",pw=" + dejavuPillW + ")");
    assertTrue("DejaVu Sans bold 22 m is wider than Roboto (" + dejavuBig + " vs " + robotoBig + ")",
        dejavuBig > robotoBig + 2.0f);
    assertTrue("DejaVu Sans regular speed is wider than Roboto (" + dejavuSmall + " vs " + robotoSmall + ")",
        dejavuSmall > robotoSmall + 4.0f);
    // Verify the rendered pill itself uses the wider DejaVu Sans width on SceneView.
    Bitmap b = draw(scene(Collections.emptyList(), Collections.emptyList(),
        Collections.singletonList(new SceneObject(p(22.3, 2.1), 2)), 22.3, -4.1), ChasePalette.DARK);
    double[] anchor = proj(22.3 + 0.5, 2.1, 1.45 + 0.55);
    int y = (int) Math.floor(anchor[1] - 4.0 - 16.0);
    int minX = W;
    int maxX = -1;
    for (int x = 0; x < W; x++) {
      double[] exp = vignette(of(ChasePalette.DARK.accent()), ChasePalette.DARK, x + 0.5, y + 0.5);
      if (maxDiff(exp, b.getPixel(x, y)) <= 12) {
        minX = Math.min(minX, x);
        maxX = Math.max(maxX, x);
      }
    }
    int renderedWidth = maxX - minX + 1;
    System.out.println("PIXELCHECK chase-font-pill-width rendered=" + renderedWidth + " expected=" + dejavuPillW
        + " roboto=" + robotoPillW);
    assertTrue("rendered pill width (" + renderedWidth + ") matches DejaVu Sans (" + dejavuPillW + "), not Roboto ("
        + robotoPillW + ")", Math.abs(renderedWidth - dejavuPillW) <= 4.0f && renderedWidth > robotoPillW + 5.0f);
  }

  @Test
  public void chasePillLeavesEveryOtherCarsRoofUncoveredInTheCollidingStandInScenes() {
    List<DisplayScene> scenes = Arrays.asList(
        scene(straight(5, 155, 10), straight(2, 18, 4),
            Arrays.asList(new SceneObject(p(18.4, 0.2), 1), new SceneObject(p(35.0, 3.5), 2)), 18.4, -2.6),
        scene(straight(5, 155, 10), straight(2, 46, 4),
            Arrays.asList(new SceneObject(p(46.7, -0.3), 1), new SceneObject(p(70.0, -3.4), 2),
                new SceneObject(p(60.0, -7.0), 3)), 46.7, 1.3),
        scene(straight(5, 155, 10), straight(2, 97, 5),
            Arrays.asList(new SceneObject(p(97.2, 0.4), 1), new SceneObject(p(120.0, 3.6), 2)), 97.2, -0.08));
    String[] names = {"own-lane-near", "own-lane-mid", "own-lane-far"};
    for (ChasePalette palette : PALETTES) {
      for (int i = 0; i < scenes.size(); i++) {
        DisplayScene sc = scenes.get(i);
        Bitmap b = draw(sc, palette);
        for (SceneObject o : sc.sceneObjects()) {
          double a = o.objectPosition().ahead();
          double[] bx = box(a, o.objectPosition().left());
          int base = o.level() == 1 ? palette.level1() : o.level() == 2 ? palette.level2() : palette.levelOther();
          int x = (int) Math.floor(bx[0]);
          int y = (int) Math.floor(bx[1] + 0.47 * bx[3]);
          double share = (y + 0.5 - (bx[1] + 0.36 * bx[3])) / (0.22 * bx[3]);
          double[] expected = vignette(lerp(carColour(base, palette.fog(), 1.12, 10, fogT(a)),
              carColour(base, palette.fog(), 1.02, 4, fogT(a)), share), palette, x + 0.5, y + 0.5);
          int pixel = b.getPixel(x, y);
          int d = maxDiff(expected, pixel);
          System.out.println("PIXELCHECK chase-pill-clear " + names[i] + " " + palette + " a=" + a + " (" + x + ","
              + y + ") diff=" + d);
          assertTrue(names[i] + " " + palette + " car a=" + a + " roof covered at (" + x + "," + y + "): expected "
              + show(expected) + " got " + String.format("%08x", pixel), d <= 8);
        }
      }
    }
  }
}
