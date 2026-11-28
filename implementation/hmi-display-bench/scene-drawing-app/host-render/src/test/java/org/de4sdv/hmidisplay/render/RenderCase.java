package org.de4sdv.hmidisplay.render;

import android.content.Context;
import android.view.View;

/** One image the harness renders: a view for the scene area and the two caption lines drawn below it. */
public interface RenderCase {
  /** A stable id, used as the image's file name. */
  String caseId();

  /** The view whose drawing fills the scene area. */
  View makeView(Context context);

  /** What the image is and is not (stand-in or replay, not the car's display). */
  String captionLine1();

  /** Where it comes from (case, look, code commit, input). */
  String captionLine2();

  /** The input file's repo path, or null (a fixture case has none). */
  default String inputFile() {
    return null;
  }

  /** The scene's id in its input file, or null. */
  default String sceneId() {
    return null;
  }

  /** The start setting sceneLook the view was drawn with, or null. */
  default String sceneLook() {
    return null;
  }

  /** The start setting scenePalette the view was drawn with (the chase look only), or null. */
  default String scenePalette() {
    return null;
  }
}
