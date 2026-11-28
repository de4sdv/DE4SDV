package org.de4sdv.hmidisplay.render;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import android.graphics.Bitmap;
import android.graphics.Rect;
import java.util.List;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.ConscryptMode;
import org.robolectric.annotation.GraphicsMode;

/** The harness draws the caption band below the scene area, never over it; the scene area is the view's alone. */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@ConscryptMode(ConscryptMode.Mode.OFF)
@Config(manifest = Config.NONE, sdk = 35)
public class CaptionBandTest {
  private static PngRenderer.Image render(int w, int h) {
    return PngRenderer.render(FixtureRenderCases.shapesAndText(), RuntimeEnvironment.getApplication(), w, h);
  }

  private static int captionPixels(Bitmap b, Rect r) {
    int n = 0;
    for (int y = r.top; y < r.bottom; y++) {
      for (int x = r.left; x < r.right; x++) {
        if (b.getPixel(x, y) == PngRenderer.CAPTION_TEXT) {
          n++;
        }
      }
    }
    return n;
  }

  @Test
  public void bandLiesBelowTheSceneArea() {
    for (int[] size : new int[][] {{800, 720}, {800, 480}}) {
      PngRenderer.Image image = render(size[0], size[1]);
      assertEquals(new Rect(0, 0, size[0], size[1]), image.sceneArea);
      assertEquals(size[1], image.captionBand.top);
      assertEquals(new Rect(0, size[1], size[0], image.bitmap.getHeight()), image.captionBand);
      assertTrue("the band has no height", image.captionBand.height() > 0);
      assertEquals(size[0], image.bitmap.getWidth());
    }
  }

  @Test
  public void sceneAreaPixelsEqualTheViewDrawnWithoutTheBand() {
    int w = 800;
    int h = 720;
    PngRenderer.Image image = render(w, h);
    Bitmap alone = PngRenderer.drawScene(
        FixtureRenderCases.shapesAndText().makeView(RuntimeEnvironment.getApplication()), w, h);
    int differing = 0;
    for (int y = 0; y < h; y++) {
      for (int x = 0; x < w; x++) {
        if (image.bitmap.getPixel(x, y) != alone.getPixel(x, y)) {
          differing++;
        }
      }
    }
    assertEquals("scene area pixels that differ from the view drawn alone", 0, differing);
  }

  @Test
  public void bandHoldsGlyphPixels() {
    PngRenderer.Image image = render(800, 720);
    int pixels = captionPixels(image.bitmap, image.captionBand);
    assertTrue("the caption band holds " + pixels + " glyph pixels", pixels > 1000);
  }

  @Test
  public void captionLinesWrapInsideTheBandWidth() {
    List<String> rows = PngRenderer.wrap(FixtureRenderCases.CAPTION_LINE_1, PngRenderer.captionPaint(), 800);
    assertTrue("line one fits one row of 800 px: " + rows, rows.size() > 1);
    for (String row : rows) {
      assertTrue("row wider than the band: " + row,
          PngRenderer.captionPaint().measureText(row) <= 800 - 2 * PngRenderer.CAPTION_PADDING);
    }
    assertEquals(FixtureRenderCases.CAPTION_LINE_1, String.join(" ", rows));
  }

  @Test
  public void captionLineTwoWrapsOnlyBetweenItsFields() {
    // As long as the longest line 2 of the case set replay: its longest scene id and file name, in the look strip.
    String line2 = "scene score-calib-steer-frame275  look strip  code 0a5c29a5  input "
        + "replay-20261119-score-calib-steer.json sha256 eed70d17";
    List<String> rows = PngRenderer.wrap(line2, PngRenderer.captionPaint(), 800);
    assertTrue("line two fits one row of 800 px: " + rows, rows.size() > 1);
    assertEquals("rows of whole fields, joined by the fields' two spaces: " + rows, line2, String.join("  ", rows));
    for (String row : rows) {
      assertEquals("a row that starts or ends with a space: [" + row + "]", row.strip(), row);
      assertTrue("row wider than the band: " + row,
          PngRenderer.captionPaint().measureText(row) <= 800 - 2 * PngRenderer.CAPTION_PADDING);
    }
  }
}
