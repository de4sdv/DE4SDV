package org.de4sdv.hmidisplay.render;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import org.de4sdv.hmidisplay.scene.ChasePalette;
import org.de4sdv.hmidisplay.scene.SceneLook;

/** The named sets of render cases a render run can be asked for (de4sdv.render.cases). */
public final class RenderCaseSets {
  /** The absolute path of the scene file of the case set scene-file, a file outside the repository. */
  public static final String SCENE_FILE_PROPERTY = "de4sdv.render.sceneFile";
  /** A comma list of sceneLook settings, verbatim: only the cases of these looks are rendered. */
  public static final String LOOKS_PROPERTY = "de4sdv.render.looks";
  /** A comma list of scenePalette settings, verbatim: only those palettes render for looks that use one. */
  public static final String PALETTES_PROPERTY = "de4sdv.render.palettes";

  private RenderCaseSets() {}

  /** The cases of the set, filtered by de4sdv.render.looks and de4sdv.render.palettes when set. */
  public static List<RenderCase> named(String name) {
    return withPalettes(withLooks(all(name), System.getProperty(LOOKS_PROPERTY)),
        System.getProperty(PALETTES_PROPERTY));
  }

  private static List<RenderCase> all(String name) {
    if ("fixture".equals(name)) {
      return FixtureRenderCases.all();
    }
    if ("stand-in".equals(name)) {
      return new ArrayList<RenderCase>(SceneFileCases.fromRepoFile(SceneFileCases.STAND_IN_FILE));
    }
    if ("replay".equals(name)) {
      List<RenderCase> cases = new ArrayList<>();
      for (String file : SceneFileCases.REPLAY_FILES) {
        cases.addAll(SceneFileCases.fromRepoFile(file));
      }
      return cases;
    }
    if ("scene-file".equals(name)) {
      return sceneFile(System.getProperty(SCENE_FILE_PROPERTY));
    }
    throw new IllegalArgumentException("no render case set named " + name);
  }

  /** The cases of the scene file at an absolute path outside the repository (previews only). */
  static List<RenderCase> sceneFile(String path) {
    if (path == null || path.isEmpty()) {
      throw new IllegalArgumentException("the case set scene-file needs -D" + SCENE_FILE_PROPERTY
          + "=<absolute path of a scene file>");
    }
    File file = new File(path);
    if (!file.isAbsolute()) {
      throw new IllegalArgumentException(SCENE_FILE_PROPERTY + " must be an absolute path, got " + path);
    }
    byte[] bytes;
    try {
      bytes = Files.readAllBytes(file.toPath());
    } catch (IOException e) {
      throw new IllegalArgumentException("cannot read the scene file " + path + ": " + e, e);
    }
    return new ArrayList<RenderCase>(SceneFileCases.fromBytes(path, bytes));
  }

  /** The cases whose sceneLook is one of the comma list's settings; all cases when the list is null. */
  static List<RenderCase> withLooks(List<RenderCase> cases, String looks) {
    if (looks == null) {
      return cases;
    }
    List<String> wanted = Arrays.asList(looks.split(",", -1));
    for (String value : wanted) {
      try {
        SceneLook.fromSetting(value);
      } catch (IllegalArgumentException e) {
        throw new IllegalArgumentException(LOOKS_PROPERTY + ": " + e.getMessage(), e);
      }
    }
    List<RenderCase> kept = new ArrayList<>();
    for (RenderCase c : cases) {
      if (wanted.contains(c.sceneLook())) {
        kept.add(c);
      }
    }
    return kept;
  }

  /** Cases with a scenePalette kept to the comma list's settings; cases without a palette stay; all when null. */
  static List<RenderCase> withPalettes(List<RenderCase> cases, String palettes) {
    if (palettes == null) {
      return cases;
    }
    List<String> wanted = Arrays.asList(palettes.split(",", -1));
    for (String value : wanted) {
      try {
        ChasePalette.fromSetting(value);
      } catch (IllegalArgumentException e) {
        throw new IllegalArgumentException(PALETTES_PROPERTY + ": " + e.getMessage(), e);
      }
    }
    List<RenderCase> kept = new ArrayList<>();
    for (RenderCase c : cases) {
      if (c.scenePalette() == null || wanted.contains(c.scenePalette())) {
        kept.add(c);
      }
    }
    return kept;
  }
}
