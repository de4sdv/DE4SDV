package org.de4sdv.hmidisplay.render;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import android.graphics.Bitmap;
import android.graphics.Rect;
import java.io.File;
import java.nio.file.Files;
import java.util.Arrays;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.ConscryptMode;
import org.robolectric.annotation.GraphicsMode;

/** The harness draws a view's own pixels into a bitmap and writes them as a PNG (native graphics, SDK level 35). */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@ConscryptMode(ConscryptMode.Mode.OFF)
@Config(manifest = Config.NONE, sdk = 35)
public class PngRendererTest {
  private static final int W = 800;
  private static final int H = 720;
  private static final byte[] PNG_SIGNATURE = {(byte) 0x89, 'P', 'N', 'G', '\r', '\n', 0x1a, '\n'};

  private Bitmap drawFixture() {
    RenderCase c = FixtureRenderCases.shapesAndText();
    return PngRenderer.drawScene(c.makeView(RuntimeEnvironment.getApplication()), W, H);
  }

  @Test
  public void drawsTheFilledRectangleInItsColour() {
    Bitmap b = drawFixture();
    assertEquals(W, b.getWidth());
    assertEquals(H, b.getHeight());
    assertEquals(Integer.toHexString(FixtureRenderCases.RECT), Integer.toHexString(b.getPixel(140, 120)));
  }

  @Test
  public void drawsThePolylineInItsColour() {
    // (400, 200) lies on the centre line of the polyline's first segment, (300, 100) to (500, 300).
    int pixel = drawFixture().getPixel(400, 200);
    assertEquals(Integer.toHexString(FixtureRenderCases.POLYLINE), Integer.toHexString(pixel));
  }

  @Test
  public void drawsTextAsGlyphPixels() {
    Bitmap b = drawFixture();
    Rect bounds = new Rect();
    FixtureRenderCases.glyphPaint().getTextBounds(FixtureRenderCases.GLYPH, 0, 1, bounds);
    assertTrue("the glyph has no bounds: no font", bounds.width() > 0 && bounds.height() > 0);
    int x = (int) FixtureRenderCases.GLYPH_X + bounds.centerX();
    int y = (int) FixtureRenderCases.GLYPH_Y + bounds.centerY();
    int pixel = b.getPixel(x, y);
    assertEquals("inside of the glyph", Integer.toHexString(FixtureRenderCases.TEXT), Integer.toHexString(pixel));
  }

  @Test
  public void writesThePixelsAsAPng() throws Exception {
    File dir = new File(System.getProperty("java.io.tmpdir"), "png-renderer-test");
    File png = new File(dir, "fixture.png");
    Files.deleteIfExists(png.toPath());
    PngRenderer.writePng(drawFixture(), png);
    assertTrue("no PNG written: " + png, png.isFile());
    byte[] head = Arrays.copyOf(Files.readAllBytes(png.toPath()), 8);
    assertArrayEquals("not a PNG", PNG_SIGNATURE, head);
  }
}
