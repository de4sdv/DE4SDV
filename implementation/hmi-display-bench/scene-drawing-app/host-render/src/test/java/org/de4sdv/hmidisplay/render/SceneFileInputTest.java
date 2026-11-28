package org.de4sdv.hmidisplay.render;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.List;
import org.junit.After;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.ConscryptMode;
import org.robolectric.annotation.GraphicsMode;

/**
 * The outside input of a render run: the case set scene-file reads the scene file named by the absolute path in
 * de4sdv.render.sceneFile, a file outside the repository, for previews only. The look filter de4sdv.render.looks keeps
 * the cases of the named sceneLook settings, verbatim, for any case set.
 */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@ConscryptMode(ConscryptMode.Mode.OFF)
@Config(manifest = Config.NONE, sdk = 35)
public class SceneFileInputTest {
  static final String SCENE_FILE = "de4sdv.render.sceneFile";
  static final String LOOKS = "de4sdv.render.looks";
  static final String PALETTES = "de4sdv.render.palettes";

  @After
  public void clearProperties() {
    System.clearProperty(SCENE_FILE);
    System.clearProperty(LOOKS);
    System.clearProperty(PALETTES);
  }

  /** A copy of a committed scene file in a temporary folder outside the repository. */
  private static File outsideCopy(String repoPath, String name) throws IOException {
    File source = new File(SceneRenderTest.repoRoot(), repoPath);
    assertTrue("the committed scene file is missing: " + source, source.isFile());
    File dir = Files.createTempDirectory("scene-file-input").toFile();
    File copy = new File(dir, name);
    Files.copy(source.toPath(), copy.toPath());
    return copy;
  }

  private static List<RenderCase> casesOf(String set) {
    try {
      return RenderCaseSets.named(set);
    } catch (IllegalArgumentException e) {
      fail("the case set " + set + " was refused: " + e.getMessage());
      return null;
    }
  }

  private static String refusalOf(String set) {
    try {
      List<RenderCase> cases = RenderCaseSets.named(set);
      fail("the case set " + set + " was not refused; it gave " + cases.size() + " cases");
    } catch (IllegalArgumentException e) {
      return e.getMessage();
    }
    return null;
  }

  private static List<String> ids(List<RenderCase> cases) {
    List<String> out = new ArrayList<>();
    for (RenderCase c : cases) {
      out.add(c.caseId());
    }
    return out;
  }

  private static String sha8(File file) throws Exception {
    StringBuilder sb = new StringBuilder();
    for (byte b : MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file.toPath()))) {
      sb.append(String.format("%02x", b));
    }
    return sb.substring(0, 8);
  }

  @Test
  public void theSceneFileSetReadsTheAbsolutePathOfThePropertyOneCasePerSceneAndLook() throws Exception {
    File file = outsideCopy(SceneRenderTest.REPLAY_CALIB_STEER, "drive-sample.json");
    System.setProperty(SCENE_FILE, file.getAbsolutePath());
    List<RenderCase> cases = casesOf("scene-file");
    assertEquals(List.of("score-calib-steer-frame2-plan", "score-calib-steer-frame2-road",
        "score-calib-steer-frame2-strip", "score-calib-steer-frame2-chase-dark", "score-calib-steer-frame2-chase-light",
        "score-calib-steer-frame275-plan", "score-calib-steer-frame275-road", "score-calib-steer-frame275-strip",
        "score-calib-steer-frame275-chase-dark", "score-calib-steer-frame275-chase-light"), ids(cases));
    for (RenderCase c : cases) {
      assertEquals(c.caseId(), file.getAbsolutePath(), c.inputFile());
      assertEquals(c.caseId(), SceneRenderTest.REPLAY_LINE_1, c.captionLine1());
      assertTrue(c.captionLine2(), c.captionLine2().endsWith("  input drive-sample.json sha256 " + sha8(file)));
    }
  }

  @Test
  public void theSceneFileSetCaptionFollowsTheSourceKind() throws Exception {
    File file = outsideCopy(SceneRenderTest.STAND_IN, "stand-in-copy.json");
    System.setProperty(SCENE_FILE, file.getAbsolutePath());
    List<RenderCase> cases = casesOf("scene-file");
    assertEquals(30, cases.size());
    for (RenderCase c : cases) {
      assertEquals(c.caseId(), SceneRenderTest.STAND_IN_LINE_1, c.captionLine1());
    }
  }

  @Test
  public void theSceneFileSetRefusesAMissingProperty() {
    String message = refusalOf("scene-file");
    assertTrue(message, message.contains(SCENE_FILE));
  }

  @Test
  public void theSceneFileSetRefusesAnUnreadableFile() throws Exception {
    File missing = new File(Files.createTempDirectory("scene-file-input").toFile(), "no-such-file.json");
    System.setProperty(SCENE_FILE, missing.getAbsolutePath());
    String message = refusalOf("scene-file");
    assertTrue(message, message.contains("cannot read the scene file") && message.contains(missing.getPath()));
  }

  @Test
  public void theSceneFileSetRefusesARelativePath() {
    System.setProperty(SCENE_FILE, "drive-sample.json");
    String message = refusalOf("scene-file");
    assertTrue(message, message.contains("absolute path"));
  }

  @Test
  public void theLookFilterKeepsOnlyTheNamedLooksInTheirOrder() {
    System.setProperty(LOOKS, "road");
    assertEquals(List.of("score-run1-frame2-road", "score-calib-steer-frame2-road",
        "score-calib-steer-frame275-road"), ids(casesOf("replay")));
    System.setProperty(LOOKS, "strip,plan");
    assertEquals(List.of("score-run1-frame2-plan", "score-run1-frame2-strip", "score-calib-steer-frame2-plan",
        "score-calib-steer-frame2-strip", "score-calib-steer-frame275-plan", "score-calib-steer-frame275-strip"),
        ids(casesOf("replay")));
  }

  @Test
  public void theLookFilterAppliesToTheSceneFileSet() throws Exception {
    File file = outsideCopy(SceneRenderTest.REPLAY_CALIB_STEER, "drive-sample.json");
    System.setProperty(SCENE_FILE, file.getAbsolutePath());
    System.setProperty(LOOKS, "road");
    assertEquals(List.of("score-calib-steer-frame2-road", "score-calib-steer-frame275-road"),
        ids(casesOf("scene-file")));
  }

  @Test
  public void theLookFilterChaseKeepsBothPalettesOfEachScene() throws Exception {
    // A declared guard: the drive video renders the chase look with no palette filter, both palettes.
    File file = outsideCopy(SceneRenderTest.REPLAY_CALIB_STEER, "drive-sample.json");
    System.setProperty(SCENE_FILE, file.getAbsolutePath());
    System.setProperty(LOOKS, "chase");
    assertEquals(List.of("score-calib-steer-frame2-chase-dark", "score-calib-steer-frame2-chase-light",
        "score-calib-steer-frame275-chase-dark", "score-calib-steer-frame275-chase-light"),
        ids(casesOf("scene-file")));
  }

  @Test
  public void theLookFilterRefusesAValueThatIsNoLookSettingVerbatim() {
    for (String value : new String[] {"Road", " road", "road,", "no-such-look", ""}) {
      System.setProperty(LOOKS, value);
      String message = refusalOf("replay");
      assertTrue(value + ": " + message, message.contains("sceneLook"));
    }
  }

  @Test
  public void thePaletteFilterKeepsOnlyTheNamedChasePalettes() throws Exception {
    File file = outsideCopy(SceneRenderTest.REPLAY_CALIB_STEER, "drive-sample.json");
    System.setProperty(SCENE_FILE, file.getAbsolutePath());
    System.setProperty(LOOKS, "chase");
    System.setProperty(PALETTES, "dark");
    assertEquals(List.of("score-calib-steer-frame2-chase-dark", "score-calib-steer-frame275-chase-dark"),
        ids(casesOf("scene-file")));
    System.clearProperty(LOOKS);
    assertEquals(List.of("score-calib-steer-frame2-plan", "score-calib-steer-frame2-road",
        "score-calib-steer-frame2-strip", "score-calib-steer-frame2-chase-dark", "score-calib-steer-frame275-plan",
        "score-calib-steer-frame275-road", "score-calib-steer-frame275-strip", "score-calib-steer-frame275-chase-dark"),
        ids(casesOf("scene-file")));
  }

  @Test
  public void thePaletteFilterRefusesAValueThatIsNoPaletteSettingVerbatim() {
    for (String value : new String[] {"Dark", " dark", "dark,", "night", ""}) {
      System.setProperty(PALETTES, value);
      String message = refusalOf("replay");
      assertTrue(value + ": " + message, message.contains("scenePalette"));
    }
  }

  @Test
  public void withoutTheLookFilterEveryLookRendersAsBefore() {
    // A declared guard: without the filter every case set keeps every look, the chase look in both palettes.
    assertEquals(15, casesOf("replay").size());
    assertEquals(30, casesOf("stand-in").size());
  }
}
