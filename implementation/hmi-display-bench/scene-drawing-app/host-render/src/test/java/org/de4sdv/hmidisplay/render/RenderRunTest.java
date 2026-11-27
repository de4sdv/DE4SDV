package org.de4sdv.hmidisplay.render;

import static org.junit.Assert.assertTrue;

import android.os.Build;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.ConscryptMode;
import org.robolectric.annotation.GraphicsMode;

/**
 * The render run: renders every case of the set named by de4sdv.render.cases (default "fixture") at
 * de4sdv.render.widthPx x de4sdv.render.heightPx (default 800 x 720) into de4sdv.render.out, as one PNG and one render
 * record (caseId.render.json) per case. host_render_manifest.py turns the records into manifests.
 */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@ConscryptMode(ConscryptMode.Mode.OFF)
@Config(manifest = Config.NONE, sdk = 35)
public class RenderRunTest {
  @Test
  public void rendersTheCaseSetIntoTheOutDir() throws IOException {
    String set = System.getProperty("de4sdv.render.cases", "fixture");
    int width = Integer.parseInt(System.getProperty("de4sdv.render.widthPx", "800"));
    int height = Integer.parseInt(System.getProperty("de4sdv.render.heightPx", "720"));
    File out = new File(System.getProperty("de4sdv.render.out",
        new File(System.getProperty("java.io.tmpdir"), "render-run").getPath()));
    String graphicsMode = RenderRunTest.class.getAnnotation(GraphicsMode.class).value().name();
    for (RenderCase renderCase : RenderCaseSets.named(set)) {
      PngRenderer.Image image = PngRenderer.render(renderCase, RuntimeEnvironment.getApplication(), width, height);
      File png = new File(out, renderCase.caseId() + ".png");
      PngRenderer.writePng(image.bitmap, png);
      String record = "{\n"
          + "  \"caseId\": " + json(renderCase.caseId()) + ",\n"
          + "  \"image\": " + json(png.getName()) + ",\n"
          + "  \"sceneArea\": {\"widthPx\": " + width + ", \"heightPx\": " + height + ", \"rectInPng\": ["
          + image.sceneArea.left + ", " + image.sceneArea.top + ", " + image.sceneArea.right + ", "
          + image.sceneArea.bottom + "]},\n"
          + "  \"caption\": {\"line1\": " + json(renderCase.captionLine1()) + ", \"line2\": "
          + json(renderCase.captionLine2()) + "},\n"
          + "  \"inputFile\": " + json(renderCase.inputFile()) + ",\n"
          + "  \"sceneId\": " + json(renderCase.sceneId()) + ",\n"
          + "  \"sceneLook\": " + json(renderCase.sceneLook()) + ",\n"
          + "  \"scenePalette\": " + json(renderCase.scenePalette()) + ",\n"
          + "  \"sdkLevel\": " + Build.VERSION.SDK_INT + ",\n"
          + "  \"graphicsMode\": " + json(graphicsMode) + ",\n"
          + "  \"renderedAtUtc\": " + json(Instant.now().truncatedTo(ChronoUnit.SECONDS).toString()) + "\n"
          + "}\n";
      File recordFile = new File(out, renderCase.caseId() + ".render.json");
      Files.write(recordFile.toPath(), record.getBytes(StandardCharsets.UTF_8));
      assertTrue("no image written: " + png, png.isFile());
      assertTrue("no render record written: " + recordFile, recordFile.isFile());
    }
  }

  /** A JSON string literal, or null. */
  static String json(String value) {
    if (value == null) {
      return "null";
    }
    StringBuilder sb = new StringBuilder("\"");
    for (char c : value.toCharArray()) {
      if (c == '"' || c == '\\') {
        sb.append('\\').append(c);
      } else if (c < 0x20) {
        sb.append(String.format("\\u%04x", (int) c));
      } else {
        sb.append(c);
      }
    }
    return sb.append('"').toString();
  }
}
