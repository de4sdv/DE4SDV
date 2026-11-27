package org.de4sdv.hmidisplay.render;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotEquals;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.After;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.ConscryptMode;
import org.robolectric.annotation.GraphicsMode;

/**
 * Caption line 1 of a replay scene names the date of the scene file's own session: source.detail.session, a UTC stamp
 * with an optional prefix (incoming_20261119T174606Z, 20261128T081500Z). The date is the stamp's calendar date, UTC,
 * written YYYY-MM-DD; the rest of the line is the first look's text. A value that is no such stamp, or that names no
 * real date and time, refuses the whole file. Each case's bytes are the committed calib_steer replay file with only
 * source.detail.session replaced.
 */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@ConscryptMode(ConscryptMode.Mode.OFF)
@Config(manifest = Config.NONE, sdk = 35)
public class SceneFileSessionDateTest {
  static final String SCENE_FILE = "de4sdv.render.sceneFile";
  /** The session field of the committed replay files, verbatim. */
  static final String SESSION_FIELD = "\"session\": \"incoming_20261119T174606Z\"";
  static final String FIRST_LOOK_DATE = "2026-11-19";
  static final String DRIVE_PATH = "scenes/drive.json";

  @After
  public void clearProperties() {
    System.clearProperty(SCENE_FILE);
  }

  private static int count(String text, String part) {
    int n = 0;
    for (int at = text.indexOf(part); at >= 0; at = text.indexOf(part, at + 1)) {
      n++;
    }
    return n;
  }

  private static String committedText() throws IOException {
    File file = new File(SceneRenderTest.repoRoot(), SceneRenderTest.REPLAY_CALIB_STEER);
    assertTrue("the committed replay file is missing: " + file, file.isFile());
    String text = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
    assertEquals("the committed replay file holds its session once", 1, count(text, SESSION_FIELD));
    return text;
  }

  /** The committed calib_steer replay file with source.detail.session set to a JSON value (its text). */
  private static byte[] withSession(String jsonValue) throws IOException {
    return committedText().replace(SESSION_FIELD, "\"session\": " + jsonValue).getBytes(StandardCharsets.UTF_8);
  }

  /** The committed calib_steer replay file without source.detail.session (its last key). */
  private static byte[] withoutSession() throws IOException {
    String text = committedText();
    String field = ",\n   " + SESSION_FIELD;
    assertEquals("the session is the last key of source.detail", 1, count(text, field));
    return text.replace(field, "").getBytes(StandardCharsets.UTF_8);
  }

  /** Today's replay line 1 with only its date changed. */
  private static String lineOf(String date) {
    assertEquals("today's line 1 names its date once", 1, count(SceneRenderTest.REPLAY_LINE_1, FIRST_LOOK_DATE));
    return SceneRenderTest.REPLAY_LINE_1.replace(FIRST_LOOK_DATE, date);
  }

  private static String refusalOf(byte[] bytes) {
    try {
      List<SceneFileCases.SceneCase> cases = SceneFileCases.fromBytes(DRIVE_PATH, bytes);
      fail("the scene file was read; it gave " + cases.size() + " cases");
    } catch (IllegalArgumentException e) {
      return e.getMessage();
    }
    return null;
  }

  private static void assertEveryLine1(String expected, List<? extends RenderCase> cases) {
    assertEquals("the cases of the two scenes", 10, cases.size());
    for (RenderCase c : cases) {
      assertEquals(c.caseId(), expected, c.captionLine1());
    }
  }

  @Test
  public void aSessionOf20261128NamesThatDateInEveryCasesLine1() throws Exception {
    String expected = lineOf("2026-11-28");
    assertNotEquals(SceneRenderTest.REPLAY_LINE_1, expected);
    assertEveryLine1(expected, SceneFileCases.fromBytes(DRIVE_PATH, withSession("\"incoming_20261128T091500Z\"")));
  }

  @Test
  public void aStampWithoutAPrefixIsAccepted() throws Exception {
    assertEveryLine1(lineOf("2026-11-28"), SceneFileCases.fromBytes(DRIVE_PATH, withSession("\"20261128T091500Z\"")));
  }

  @Test
  public void theDateIsTheStampsOwnCalendarDateInUtc() throws Exception {
    // No time-zone shift at either end of the day, and a leap day is a real date.
    Map<String, String> dates = new LinkedHashMap<>();
    dates.put("incoming_20261128T000000Z", "2026-11-28");
    dates.put("incoming_20261128T235959Z", "2026-11-28");
    dates.put("incoming_20261231T235959Z", "2026-12-31");
    dates.put("bench-2_20280229T120000Z", "2028-02-29");
    for (Map.Entry<String, String> e : dates.entrySet()) {
      List<SceneFileCases.SceneCase> cases =
          SceneFileCases.fromBytes(DRIVE_PATH, withSession("\"" + e.getKey() + "\""));
      for (RenderCase c : cases) {
        assertEquals(e.getKey() + " " + c.caseId(), lineOf(e.getValue()), c.captionLine1());
      }
    }
  }

  @Test
  public void theSessionsOf20261119KeepTodaysLine1ByteForByte() throws Exception {
    // A declared guard: the first look's replay files keep their caption.
    assertEveryLine1(SceneRenderTest.REPLAY_LINE_1,
        SceneFileCases.fromBytes(DRIVE_PATH, committedText().getBytes(StandardCharsets.UTF_8)));
    for (String file : List.of(SceneRenderTest.REPLAY_RUN1, SceneRenderTest.REPLAY_CALIB_STEER)) {
      for (SceneFileCases.SceneCase c : SceneFileCases.fromRepoFile(file)) {
        assertEquals(c.caseId(), SceneRenderTest.REPLAY_LINE_1, c.captionLine1());
      }
    }
  }

  @Test
  public void aValueThatIsNoSessionStampRefusesTheWholeFile() throws Exception {
    Map<String, byte[]> values = new LinkedHashMap<>();
    values.put("incoming_x", withSession("\"incoming_x\""));
    values.put("incoming_20261128T091500Z_extra", withSession("\"incoming_20261128T091500Z_extra\""));
    values.put("incoming_20261128T091500Z\n", withSession("\"incoming_20261128T091500Z\\n\""));
    values.put("20261128", withSession("20261128"));
    for (Map.Entry<String, byte[]> e : values.entrySet()) {
      String message = refusalOf(e.getValue());
      assertTrue(e.getKey() + ": " + message, message.contains("source.detail.session"));
      assertTrue(e.getKey() + ": " + message, message.contains(e.getKey().trim()));
    }
  }

  @Test
  public void aMissingSessionRefusesTheWholeFile() throws Exception {
    String message = refusalOf(withoutSession());
    assertTrue(message, message.contains("source.detail.session"));
  }

  @Test
  public void aStampOfNoRealDateOrTimeRefusesTheWholeFile() throws Exception {
    for (String value : new String[] {"incoming_20261131T000000Z", "incoming_20261128T250000Z",
        "incoming_20261128T096000Z", "incoming_20270229T120000Z", "incoming_20261300T120000Z"}) {
      String message = refusalOf(withSession("\"" + value + "\""));
      assertTrue(value + ": " + message, message.contains("source.detail.session") && message.contains(value));
    }
  }

  @Test
  public void theSceneFileSetTakesTheDateOfItsOwnSession() throws Exception {
    File dir = Files.createTempDirectory("scene-file-session").toFile();
    File file = new File(dir, "drive-20261128.json");
    Files.write(file.toPath(), withSession("\"incoming_20261128T091500Z\""));
    System.setProperty(SCENE_FILE, file.getAbsolutePath());
    assertEveryLine1(lineOf("2026-11-28"), RenderCaseSets.named("scene-file"));
    Files.write(file.toPath(), withSession("\"incoming_20261131T091500Z\""));
    try {
      List<RenderCase> cases = RenderCaseSets.named("scene-file");
      fail("the case set scene-file read a session of no real date; it gave " + cases.size() + " cases");
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage(), e.getMessage().contains("incoming_20261131T091500Z"));
    }
  }

  @Test
  public void aStandInFileNeedsNoSession() {
    // A declared guard: the stand-in caption is unchanged, and the stand-in file has no session.
    for (SceneFileCases.SceneCase c : SceneFileCases.fromRepoFile(SceneRenderTest.STAND_IN)) {
      assertEquals(c.caseId(), SceneRenderTest.STAND_IN_LINE_1, c.captionLine1());
    }
  }
}
