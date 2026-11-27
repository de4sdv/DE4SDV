package org.de4sdv.hmidisplay.render;

import java.util.ArrayList;
import java.util.List;

/** The named sets of render cases a render run can be asked for (de4sdv.render.cases). */
public final class RenderCaseSets {
  private RenderCaseSets() {}

  public static List<RenderCase> named(String name) {
    if ("fixture".equals(name)) {
      return FixtureRenderCases.all();
    }
    if ("stand-in".equals(name)) {
      return new ArrayList<RenderCase>(SceneFileCases.fromRepoFile(SceneFileCases.STAND_IN_FILE));
    }
    throw new IllegalArgumentException("no render case set named " + name);
  }
}
