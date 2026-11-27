package org.de4sdv.hmidisplay.render;

import android.content.Context;
import android.view.View;
import java.io.File;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.time.format.ResolverStyle;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.de4sdv.hmidisplay.scene.ChasePalette;
import org.de4sdv.hmidisplay.scene.DisplayScene;
import org.de4sdv.hmidisplay.scene.SceneLook;
import org.de4sdv.hmidisplay.scene.SceneObject;
import org.de4sdv.hmidisplay.scene.ScenePoint;
import org.de4sdv.hmidisplay.scene.SceneView;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * The render cases of one scene file (the scene file form, ../../scene-form/README.md): five cases per scene, in the
 * file's scene order: the plan, road and strip looks, then the chase look in the palettes dark and light. Each case
 * draws its scene with the scene drawing app's SceneView. The file is read with the org.json classes of the Android
 * runtime that Robolectric loads. The form's validator is scene_form.py; this reader does not repeat it, and refuses
 * only a source kind it has no caption for and a replay whose source.detail.session is no session stamp: line 1 of a
 * replay names the calendar date, UTC, of that stamp.
 */
public final class SceneFileCases {
  /** The stand-in scene file of the first look, the input of the case set stand-in. */
  public static final String STAND_IN_FILE =
      "implementation/hmi-display-bench/scene-stand-in/scenes/first-look-stand-in.json";
  /** The replay scene files of the first look, in this order the input of the case set replay. */
  public static final List<String> REPLAY_FILES = List.of(
      "implementation/hmi-display-bench/scene-replay/scenes/replay-20261119-score-run1.json",
      "implementation/hmi-display-bench/scene-replay/scenes/replay-20261119-score-calib-steer.json");
  static final String STAND_IN_KIND = "scripted-stand-in";
  static final String REPLAY_KIND = "recorded-run-replay";
  static final String STAND_IN_LINE_1 = "Stand-in scene, not the car's display. A scripted scene in the display's own "
      + "form, drawn by the scene drawing app's view on a test host. No vehicle speed, no warning, no timing meaning.";
  static final String REPLAY_LINE_1 = "Replay of a recorded run, not the car's display. A scene made from the driving "
      + "candidate's own recording of a bench run of 2026-11-19, drawn by the scene drawing app's view on a test host. "
      + "No vehicle speed, no warning, no timing meaning.";
  /** The date that REPLAY_LINE_1 names: the session date of the first look's replay files. */
  static final String FIRST_LOOK_DATE = "2026-11-19";
  /** A session stamp: an optional prefix, then a UTC date and time (incoming_20261119T174606Z, 20261128T081500Z). */
  static final Pattern SESSION_STAMP = Pattern.compile("^(?:[A-Za-z][A-Za-z0-9-]*_)?([0-9]{8})T([0-9]{6})Z$");
  private static final DateTimeFormatter STAMP_DATE = DateTimeFormatter.BASIC_ISO_DATE; // strict, as every ISO form
  private static final DateTimeFormatter STAMP_TIME =
      DateTimeFormatter.ofPattern("HHmmss", Locale.ROOT).withResolverStyle(ResolverStyle.STRICT);

  private SceneFileCases() {}

  /** The cases of the scene file at a path relative to the repository root. */
  public static List<SceneCase> fromRepoFile(String repoPath) {
    File file = new File(repoRoot(), repoPath);
    try {
      return fromBytes(repoPath, Files.readAllBytes(file.toPath()));
    } catch (IOException e) {
      throw new UncheckedIOException("cannot read the scene file " + file, e);
    }
  }

  /** The cases of a scene file's bytes; repoPath names the file in the captions. */
  public static List<SceneCase> fromBytes(String repoPath, byte[] bytes) {
    try {
      JSONObject doc = new JSONObject(new String(bytes, StandardCharsets.UTF_8));
      JSONObject source = doc.getJSONObject("source");
      String kind = source.getString("kind");
      String line1;
      if (STAND_IN_KIND.equals(kind)) {
        line1 = STAND_IN_LINE_1;
      } else if (REPLAY_KIND.equals(kind)) {
        line1 = replayLine1(sessionDate(repoPath, source));
      } else {
        throw new IllegalArgumentException("source.kind must be " + STAND_IN_KIND + " or " + REPLAY_KIND + ", got "
            + kind);
      }
      String input = new File(repoPath).getName() + " sha256 " + sha256(bytes).substring(0, 8);
      List<SceneCase> cases = new ArrayList<>();
      JSONArray scenes = doc.getJSONArray("scenes");
      for (int i = 0; i < scenes.length(); i++) {
        JSONObject entry = scenes.getJSONObject(i);
        DisplayScene scene = scene(entry.getJSONObject("message"));
        for (SceneLook look : new SceneLook[] {SceneLook.PLAN, SceneLook.ROAD, SceneLook.STRIP}) {
          cases.add(new SceneCase(repoPath, entry.getString("sceneId"), look, null, scene, line1, input));
        }
        for (ChasePalette palette : ChasePalette.values()) {
          cases.add(new SceneCase(repoPath, entry.getString("sceneId"), SceneLook.CHASE, palette, scene, line1,
              input));
        }
      }
      return cases;
    } catch (JSONException e) {
      throw new IllegalArgumentException("not a scene file: " + repoPath + ": " + e.getMessage(), e);
    }
  }

  /** Line 1 of a replay scene of a bench run of the date, YYYY-MM-DD: REPLAY_LINE_1 with only its date changed. */
  static String replayLine1(String date) {
    return REPLAY_LINE_1.replace("bench run of " + FIRST_LOOK_DATE + ",", "bench run of " + date + ",");
  }

  /**
   * The calendar date, UTC, YYYY-MM-DD, of the session stamp in source.detail.session. Anything else refuses the file:
   * a missing key, a value that is no string, no stamp or text after its Z, and a stamp of no real date or time.
   */
  static String sessionDate(String repoPath, JSONObject source) {
    JSONObject detail = source.optJSONObject("detail");
    Object value = detail == null ? null : detail.opt("session");
    Matcher stamp = value instanceof String ? SESSION_STAMP.matcher((String) value) : null;
    if (stamp == null || !stamp.matches()) {
      throw refusal(repoPath, value);
    }
    try {
      LocalDate date = LocalDate.parse(stamp.group(1), STAMP_DATE);
      LocalTime.parse(stamp.group(2), STAMP_TIME);
      return date.toString();
    } catch (DateTimeParseException e) {
      throw refusal(repoPath, value);
    }
  }

  private static IllegalArgumentException refusal(String repoPath, Object value) {
    String got = value == null ? "no value" : value instanceof String ? JSONObject.quote((String) value)
        : value + " (" + value.getClass().getSimpleName() + ")";
    return new IllegalArgumentException("source.detail.session of " + repoPath + " must be a session stamp such as "
        + "incoming_20261119T174606Z or 20261128T081500Z (an optional prefix, then a UTC date and time, "
        + "yyyyMMdd'T'HHmmss'Z', of a real date and time), got " + got);
  }

  private static DisplayScene scene(JSONObject m) throws JSONException {
    List<SceneObject> objects = new ArrayList<>();
    JSONArray list = m.getJSONArray("sceneObjects");
    for (int i = 0; i < list.length(); i++) {
      JSONObject o = list.getJSONObject(i);
      objects.add(new SceneObject(point(o.getJSONObject("objectPosition")), o.getInt("level")));
    }
    Double distance = m.has("actedOnObjectDistance") ? m.getDouble("actedOnObjectDistance") : null;
    Double speed = m.has("actedOnObjectSpeed") ? m.getDouble("actedOnObjectSpeed") : null;
    return new DisplayScene(m.getDouble("captureTime"), points(m.getJSONArray("lanePoints")),
        points(m.getJSONArray("pathPoints")), objects, distance, speed);
  }

  private static List<ScenePoint> points(JSONArray list) throws JSONException {
    List<ScenePoint> out = new ArrayList<>();
    for (int i = 0; i < list.length(); i++) {
      out.add(point(list.getJSONObject(i)));
    }
    return out;
  }

  private static ScenePoint point(JSONObject p) throws JSONException {
    return new ScenePoint(p.getDouble("ahead"), p.getDouble("left"));
  }

  /** The repository root: the first folder up from the working folder that holds .git (a folder or a file). */
  static File repoRoot() {
    for (File dir = new File("").getAbsoluteFile(); dir != null; dir = dir.getParentFile()) {
      if (new File(dir, ".git").exists()) {
        return dir;
      }
    }
    throw new IllegalStateException("no repository above " + new File("").getAbsolutePath());
  }

  static String sha256(byte[] bytes) {
    try {
      StringBuilder sb = new StringBuilder();
      for (byte b : MessageDigest.getInstance("SHA-256").digest(bytes)) {
        sb.append(String.format("%02x", b));
      }
      return sb.toString();
    } catch (NoSuchAlgorithmException e) {
      throw new IllegalStateException(e);
    }
  }

  /** One scene of the file in one look (and, for the chase look, one palette). */
  public static final class SceneCase implements RenderCase {
    private final String repoPath;
    private final String sceneId;
    private final SceneLook look;
    private final ChasePalette palette;
    private final DisplayScene scene;
    private final String line1;
    private final String input;

    SceneCase(String repoPath, String sceneId, SceneLook look, ChasePalette palette, DisplayScene scene, String line1,
        String input) {
      this.repoPath = repoPath;
      this.sceneId = sceneId;
      this.look = look;
      this.palette = palette;
      this.scene = scene;
      this.line1 = line1;
      this.input = input;
    }

    public DisplayScene scene() {
      return scene;
    }

    public SceneLook look() {
      return look;
    }

    /** The palette of the chase look (the start setting scenePalette), or null for the other looks. */
    public ChasePalette palette() {
      return palette;
    }

    private String lookSetting() {
      return look.name().toLowerCase(Locale.ROOT);
    }

    @Override
    public String caseId() {
      return sceneId + "-" + lookSetting() + (palette == null ? "" : "-" + scenePalette());
    }

    @Override
    public String sceneId() {
      return sceneId;
    }

    @Override
    public String inputFile() {
      return repoPath;
    }

    @Override
    public String sceneLook() {
      return lookSetting();
    }

    @Override
    public String scenePalette() {
      return palette == null ? null : palette.name().toLowerCase(Locale.ROOT);
    }

    @Override
    public View makeView(Context context) {
      SceneView view = palette == null ? new SceneView(context, look) : new SceneView(context, look, palette);
      view.showScene(scene);
      return view;
    }

    @Override
    public String captionLine1() {
      return line1;
    }

    @Override
    public String captionLine2() {
      String commit = System.getProperty("de4sdv.render.codeCommit", "uncommitted");
      String commit8 = commit.length() >= 8 ? commit.substring(0, 8) : commit;
      return "scene " + sceneId + "  look " + lookSetting() + (palette == null ? "" : "  palette " + scenePalette())
          + "  code " + commit8 + "  input " + input;
    }
  }
}
