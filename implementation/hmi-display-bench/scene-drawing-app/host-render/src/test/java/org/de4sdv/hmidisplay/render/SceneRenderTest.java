package org.de4sdv.hmidisplay.render;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import android.graphics.Bitmap;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import org.de4sdv.hmidisplay.scene.DrawList;
import org.de4sdv.hmidisplay.scene.Primitive;
import org.de4sdv.hmidisplay.scene.PrimitiveKind;
import org.de4sdv.hmidisplay.scene.SceneLayout;
import org.de4sdv.hmidisplay.scene.SceneLook;
import org.de4sdv.hmidisplay.scene.ScenePalette;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.ConscryptMode;
import org.robolectric.annotation.GraphicsMode;

/**
 * The scene render cases: each scene of a scene file in each look, drawn by the scene drawing app's SceneView, with
 * the harness's caption band below it. The pixels are checked against the scene's own draw list (SceneLayout).
 * No drawing tolerance is set (GAP-HMI-003): a probe reads one pixel where the draw list leaves no doubt.
 */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@ConscryptMode(ConscryptMode.Mode.OFF)
@Config(manifest = Config.NONE, sdk = 35)
public class SceneRenderTest {
  static final String STAND_IN = "implementation/hmi-display-bench/scene-stand-in/scenes/first-look-stand-in.json";
  /** The replay scene files, in the order of the case set replay. */
  static final String REPLAY_RUN1 =
      "implementation/hmi-display-bench/scene-replay/scenes/replay-20261119-score-run1.json";
  static final String REPLAY_CALIB_STEER =
      "implementation/hmi-display-bench/scene-replay/scenes/replay-20261119-score-calib-steer.json";
  static final int W = 800;
  static final int H = 720;
  /** The caption texts of the lane plan, verbatim. */
  static final String STAND_IN_LINE_1 = "Stand-in scene, not the car's display. A scripted scene in the display's own "
      + "form, drawn by the scene drawing app's view on a test host. No vehicle speed, no warning, no timing meaning.";
  static final String REPLAY_LINE_1 = "Replay of a recorded run, not the car's display. A scene made from the driving "
      + "candidate's own recording of a bench run of 2026-11-19, drawn by the scene drawing app's view on a test host. "
      + "No vehicle speed, no warning, no timing meaning.";

  /** The repository root: the first folder up from the working folder that holds .git (a folder or a file). */
  static File repoRoot() {
    for (File dir = new File("").getAbsoluteFile(); dir != null; dir = dir.getParentFile()) {
      if (new File(dir, ".git").exists()) {
        return dir;
      }
    }
    throw new IllegalStateException("no repository above " + new File("").getAbsolutePath());
  }

  private static List<SceneFileCases.SceneCase> standInCases() {
    File file = new File(repoRoot(), STAND_IN);
    assertTrue("the stand-in scene file is missing: " + file, file.isFile());
    return SceneFileCases.fromRepoFile(STAND_IN);
  }

  /** The cases of one replay file, read here directly. */
  private static List<SceneFileCases.SceneCase> replayFileCases(String repoPath) {
    File file = new File(repoRoot(), repoPath);
    assertTrue("the replay scene file is missing: " + file, file.isFile());
    return SceneFileCases.fromRepoFile(repoPath);
  }

  /** The cases of the case set replay, as a render run asks for them. */
  private static List<SceneFileCases.SceneCase> replayCases() {
    List<RenderCase> set = null;
    try {
      set = RenderCaseSets.named("replay");
    } catch (IllegalArgumentException e) {
      fail("no render case set replay: " + e.getMessage());
    }
    List<SceneFileCases.SceneCase> cases = new ArrayList<>();
    for (RenderCase c : set) {
      assertTrue(c.caseId() + ": not a scene case", c instanceof SceneFileCases.SceneCase);
      cases.add((SceneFileCases.SceneCase) c);
    }
    return cases;
  }

  private static int[] pixels(Bitmap b, int w, int h) {
    int[] out = new int[w * h];
    b.getPixels(out, 0, w, 0, 0, w, h);
    return out;
  }

  private static DrawList drawList(SceneFileCases.SceneCase c) {
    return SceneLayout.layout(c.scene(), c.look(), W, H);
  }

  private static double distanceToSegment(double px, double py, double x0, double y0, double x1, double y1) {
    double dx = x1 - x0;
    double dy = y1 - y0;
    double len2 = dx * dx + dy * dy;
    double t = len2 == 0 ? 0 : Math.max(0, Math.min(1, ((px - x0) * dx + (py - y0) * dy) / len2));
    return Math.hypot(px - (x0 + t * dx), py - (y0 + t * dy));
  }

  /** The distance in px from a point to a primitive: to its point, or to its polyline. */
  static double distance(double px, double py, Primitive p) {
    if (p.pointCount() == 1) {
      return Math.hypot(px - p.x(0), py - p.y(0));
    }
    double best = Double.MAX_VALUE;
    for (int i = 0; i + 1 < p.pointCount(); i++) {
      best = Math.min(best, distanceToSegment(px, py, p.x(i), p.y(i), p.x(i + 1), p.y(i + 1)));
    }
    return best;
  }

  /** True when the point lies within size() + 2 px of any of the primitives. */
  static boolean covered(double px, double py, List<Primitive> primitives) {
    for (Primitive p : primitives) {
      if (distance(px, py, p) <= p.size() + 2) {
        return true;
      }
    }
    return false;
  }

  private static String hex(int colour) {
    return String.format("%08x", colour);
  }

  @Test
  public void theStandInFileGivesEighteenCasesOneForEachSceneAndLook() {
    List<SceneFileCases.SceneCase> cases = standInCases();
    assertEquals("cases of the stand-in file", 18, cases.size());
    Set<String> ids = new HashSet<>();
    Set<String> scenes = new HashSet<>();
    for (SceneFileCases.SceneCase c : cases) {
      String look = c.look().name().toLowerCase(Locale.ROOT);
      assertEquals(c.sceneId() + "-" + look, c.caseId());
      assertTrue("case id twice: " + c.caseId(), ids.add(c.caseId()));
      scenes.add(c.sceneId());
    }
    assertEquals(Set.of("own-lane-near", "own-lane-mid", "own-lane-far", "cut-in-adjacent-lane",
        "closest-at-the-limit", "no-object"), scenes);
  }

  @Test
  public void eachObjectMarkHasItsLevelColourAtItsCentre() {
    checkObjectMarks(standInCases());
  }

  @Test
  public void eachReplayObjectMarkHasItsLevelColourAtItsCentre() {
    checkObjectMarks(replayCases());
  }

  private static void checkObjectMarks(List<SceneFileCases.SceneCase> cases) {
    for (SceneFileCases.SceneCase c : cases) {
      Bitmap b = PngRenderer.render(c, RuntimeEnvironment.getApplication(), W, H).bitmap;
      List<Primitive> objects = drawList(c).ofKind(PrimitiveKind.OBJECT);
      assertEquals(c.caseId() + ": object marks", c.scene().sceneObjects().size(), objects.size());
      for (Primitive o : objects) {
        int x = (int) Math.floor(o.x(0));
        int y = (int) Math.floor(o.y(0));
        assertEquals(c.caseId() + ": centre (" + x + ", " + y + ") of a level " + o.level() + " mark",
            hex(ScenePalette.forLevel(o.level())), hex(b.getPixel(x, y)));
      }
      System.out.println("PIXELCHECK objects " + c.caseId() + " marks=" + objects.size() + " all at their colour");
    }
  }

  @Test
  public void theActedOnColourShowsAtTheBarExactlyWhenTheSceneHasThePair() {
    checkActedOn(standInCases());
  }

  @Test
  public void theActedOnColourShowsAtTheReplayBarExactlyWhenTheSceneHasThePair() {
    checkActedOn(replayCases());
  }

  private static void checkActedOn(List<SceneFileCases.SceneCase> cases) {
    for (SceneFileCases.SceneCase c : cases) {
      Bitmap b = PngRenderer.render(c, RuntimeEnvironment.getApplication(), W, H).bitmap;
      DrawList list = drawList(c);
      int bars = list.count(PrimitiveKind.ACTED_ON_BAR) + list.count(PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE);
      if (!c.scene().hasActedOnObject()) {
        assertEquals(c.caseId() + ": bars of a scene without the pair", 0, bars);
        int n = 0;
        for (int pixel : pixels(b, W, H)) {
          if (pixel == ScenePalette.ACTED_ON) {
            n++;
          }
        }
        assertEquals(c.caseId() + ": scene area pixels of the acted-on colour", 0, n);
        System.out.println("PIXELCHECK acted-on " + c.caseId() + " none: 0 pixels of the acted-on colour");
        continue;
      }
      assertEquals(c.caseId() + ": bars of a scene with the pair", 1, bars);
      int index = 0;
      while (list.get(index).kind() != PrimitiveKind.ACTED_ON_BAR
          && list.get(index).kind() != PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE) {
        index++;
      }
      Primitive bar = list.get(index);
      if (bar.kind() == PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE) {
        assertTrue(c.caseId() + ": no acted-on pixel near the outside-range bar", actedOnNear(b, bar));
        System.out.println("PIXELCHECK acted-on " + c.caseId() + " outside-range bar: acted-on pixels near it");
        continue;
      }
      List<Primitive> after = list.primitives().subList(index + 1, list.size());
      double length = Math.hypot(bar.x(1) - bar.x(0), bar.y(1) - bar.y(0));
      int[] probe = null;
      for (int step = 0; step <= (int) Math.floor(length) && probe == null; step++) {
        double px = bar.x(0) + (bar.x(1) - bar.x(0)) * step / length;
        double py = bar.y(0) + (bar.y(1) - bar.y(0)) * step / length;
        if (!covered(px, py, after)) {
          probe = new int[] {(int) Math.floor(px), (int) Math.floor(py)};
        }
      }
      if (probe == null) {
        fail(c.caseId() + ": bar probe covered");
      }
      assertEquals(c.caseId() + ": bar probe (" + probe[0] + ", " + probe[1] + ")", hex(ScenePalette.ACTED_ON),
          hex(b.getPixel(probe[0], probe[1])));
      System.out.println("PIXELCHECK acted-on " + c.caseId() + " bar probe (" + probe[0] + ", " + probe[1]
          + ") has the acted-on colour");
    }
  }

  private static boolean actedOnNear(Bitmap b, Primitive bar) {
    for (int y = 0; y < H; y++) {
      for (int x = 0; x < W; x++) {
        if (distance(x + 0.5, y + 0.5, bar) <= bar.size() && b.getPixel(x, y) == ScenePalette.ACTED_ON) {
          return true;
        }
      }
    }
    return false;
  }

  @Test
  public void theFourCornersAreTheBackgroundUnlessAPrimitiveIsNearThem() {
    checkCorners(standInCases());
  }

  @Test
  public void theFourReplayCornersAreTheBackgroundUnlessAPrimitiveIsNearThem() {
    checkCorners(replayCases());
  }

  private static void checkCorners(List<SceneFileCases.SceneCase> cases) {
    int[][] corners = {{2, 2}, {W - 3, 2}, {2, H - 3}, {W - 3, H - 3}};
    for (SceneFileCases.SceneCase c : cases) {
      Bitmap b = PngRenderer.render(c, RuntimeEnvironment.getApplication(), W, H).bitmap;
      List<Primitive> all = drawList(c).primitives();
      int checked = 0;
      for (int[] corner : corners) {
        if (covered(corner[0], corner[1], all)) {
          continue;
        }
        checked++;
        assertEquals(c.caseId() + ": corner (" + corner[0] + ", " + corner[1] + ")", hex(ScenePalette.BACKGROUND),
            hex(b.getPixel(corner[0], corner[1])));
      }
      System.out.println("PIXELCHECK corners " + c.caseId() + " " + checked + " of 4 checked, all the background");
    }
  }

  @Test
  public void theCaptionBandLiesBelowTheSceneAreaAndHoldsGlyphPixels() {
    checkBand(standInCases());
  }

  @Test
  public void theReplayCaptionBandLiesBelowTheSceneAreaAndHoldsGlyphPixels() {
    checkBand(replayCases());
  }

  private static void checkBand(List<SceneFileCases.SceneCase> cases) {
    for (SceneFileCases.SceneCase c : cases) {
      PngRenderer.Image image = PngRenderer.render(c, RuntimeEnvironment.getApplication(), W, H);
      assertEquals(c.caseId() + ": band top", H, image.captionBand.top);
      assertTrue(c.caseId() + ": the band has no height", image.captionBand.height() > 0);
      assertEquals(c.caseId() + ": image height", H + image.captionBand.height(), image.bitmap.getHeight());
      int glyphs = 0;
      int bandH = image.captionBand.height();
      int[] band = new int[W * bandH];
      image.bitmap.getPixels(band, 0, W, 0, H, W, bandH);
      for (int pixel : band) {
        if (pixel == PngRenderer.CAPTION_TEXT) {
          glyphs++;
        }
      }
      assertTrue(c.caseId() + ": the caption band holds " + glyphs + " glyph pixels", glyphs > 1000);
      System.out.println("PIXELCHECK band " + c.caseId() + " below the area, " + bandH + " px high, " + glyphs
          + " glyph pixels");
    }
  }

  @Test
  public void theSceneAreaPixelsEqualTheViewDrawnWithoutTheBand() {
    checkArea(standInCases());
  }

  @Test
  public void theReplaySceneAreaPixelsEqualTheViewDrawnWithoutTheBand() {
    checkArea(replayCases());
  }

  private static void checkArea(List<SceneFileCases.SceneCase> cases) {
    for (SceneFileCases.SceneCase c : cases) {
      PngRenderer.Image image = PngRenderer.render(c, RuntimeEnvironment.getApplication(), W, H);
      int[] withBand = pixels(image.bitmap, W, H);
      int[] alone = pixels(PngRenderer.drawScene(c.makeView(RuntimeEnvironment.getApplication()), W, H), W, H);
      int differing = 0;
      for (int i = 0; i < alone.length; i++) {
        if (withBand[i] != alone[i]) {
          differing++;
        }
      }
      assertEquals(c.caseId() + ": scene area pixels that differ from the view drawn alone", 0, differing);
      System.out.println("PIXELCHECK area " + c.caseId() + " equal to the view drawn alone (0 pixels differ)");
    }
  }

  @Test
  public void theCaptionOfAStandInSceneSaysSoAndNamesSceneLookCodeAndInput() throws Exception {
    byte[] bytes = Files.readAllBytes(new File(repoRoot(), STAND_IN).toPath());
    String sha8 = sha256(bytes).substring(0, 8);
    String commit = System.getProperty("de4sdv.render.codeCommit", "uncommitted");
    String commit8 = commit.length() >= 8 ? commit.substring(0, 8) : commit;
    for (SceneFileCases.SceneCase c : standInCases()) {
      assertEquals(c.caseId(), STAND_IN_LINE_1, c.captionLine1());
      String look = c.look().name().toLowerCase(Locale.ROOT);
      assertEquals("scene " + c.sceneId() + "  look " + look + "  code " + commit8
          + "  input first-look-stand-in.json sha256 " + sha8, c.captionLine2());
    }
  }

  @Test
  public void theCaptionOfAReplaySceneSaysItIsAReplay() {
    String doc = "{\"carrier\": \"de4sdv-hmi-display-scene-file\", \"carrierVersion\": 1, \"source\": {\"kind\": "
        + "\"recorded-run-replay\", \"detail\": {}}, \"scenes\": [{\"sceneId\": \"frame-two\", \"message\": "
        + "{\"captureTime\": 1.0, \"lanePoints\": [], \"pathPoints\": [], \"sceneObjects\": []}}]}";
    List<SceneFileCases.SceneCase> cases =
        SceneFileCases.fromBytes("scenes/replay.json", doc.getBytes(StandardCharsets.UTF_8));
    assertEquals(3, cases.size());
    for (SceneFileCases.SceneCase c : cases) {
      assertEquals(c.caseId(), REPLAY_LINE_1, c.captionLine1());
    }
  }

  @Test
  public void aSourceKindThatIsNeitherStandInNorReplayIsRefused() {
    String doc = "{\"carrier\": \"de4sdv-hmi-display-scene-file\", \"carrierVersion\": 1, \"source\": {\"kind\": "
        + "\"other\", \"detail\": {}}, \"scenes\": []}";
    try {
      SceneFileCases.fromBytes("scenes/other.json", doc.getBytes(StandardCharsets.UTF_8));
      fail("a scene file of source kind \"other\" was read");
    } catch (IllegalArgumentException expected) {
      assertTrue(expected.getMessage(), expected.getMessage().contains("other"));
    }
  }

  @Test
  public void eachStandInCaseNamesItsInputFileSceneAndLook() {
    for (SceneFileCases.SceneCase c : standInCases()) {
      assertEquals(c.caseId() + ": input file", STAND_IN, c.inputFile());
      assertEquals(c.caseId() + ": scene look", c.look().name().toLowerCase(Locale.ROOT), c.sceneLook());
      assertEquals(c.caseId(), c.sceneId() + "-" + c.sceneLook());
    }
  }

  @Test
  public void theCaseSetStandInIsTheStandInFilesCases() {
    List<RenderCase> set = null;
    try {
      set = RenderCaseSets.named("stand-in");
    } catch (IllegalArgumentException e) {
      fail("no render case set stand-in: " + e.getMessage());
    }
    List<String> ids = new ArrayList<>();
    for (RenderCase c : set) {
      ids.add(c.caseId() + " " + c.inputFile());
    }
    List<String> expected = new ArrayList<>();
    for (SceneFileCases.SceneCase c : standInCases()) {
      expected.add(c.caseId() + " " + STAND_IN);
    }
    assertEquals(expected, ids);
  }

  @Test
  public void theCaseSetReplayIsBothReplayFilesScenesInEachLook() {
    List<String> expected = new ArrayList<>();
    for (String file : List.of(REPLAY_RUN1, REPLAY_CALIB_STEER)) {
      for (SceneFileCases.SceneCase c : replayFileCases(file)) {
        expected.add(c.caseId() + " " + file);
      }
    }
    List<String> ids = new ArrayList<>();
    List<String> scenes = new ArrayList<>();
    for (SceneFileCases.SceneCase c : replayCases()) {
      ids.add(c.caseId() + " " + c.inputFile());
      if (!scenes.contains(c.sceneId())) {
        scenes.add(c.sceneId());
      }
      assertEquals(c.caseId(), c.sceneId() + "-" + c.sceneLook());
    }
    assertEquals("cases of the case set replay", expected, ids);
    assertEquals("cases of the case set replay", 9, ids.size());
    assertEquals(List.of("score-run1-frame2", "score-calib-steer-frame2", "score-calib-steer-frame275"), scenes);
  }

  @Test
  public void theCaptionOfEachReplayCaseSaysItIsAReplayAndNamesItsOwnFile() throws Exception {
    String commit = System.getProperty("de4sdv.render.codeCommit", "uncommitted");
    String commit8 = commit.length() >= 8 ? commit.substring(0, 8) : commit;
    for (SceneFileCases.SceneCase c : replayCases()) {
      String name = new File(c.inputFile()).getName();
      String sha8 = sha256(Files.readAllBytes(new File(repoRoot(), c.inputFile()).toPath())).substring(0, 8);
      assertEquals(c.caseId(), REPLAY_LINE_1, c.captionLine1());
      assertEquals("scene " + c.sceneId() + "  look " + c.sceneLook() + "  code " + commit8 + "  input " + name
          + " sha256 " + sha8, c.captionLine2());
    }
  }

  static String sha256(byte[] bytes) throws Exception {
    StringBuilder sb = new StringBuilder();
    for (byte x : MessageDigest.getInstance("SHA-256").digest(bytes)) {
      sb.append(String.format("%02x", x));
    }
    return sb.toString();
  }
}
