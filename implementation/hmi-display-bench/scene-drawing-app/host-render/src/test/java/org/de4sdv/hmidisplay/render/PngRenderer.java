package org.de4sdv.hmidisplay.render;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.view.View;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

/** Draws a view into a bitmap at the scene area's size and writes bitmaps as PNG files. */
public final class PngRenderer {
  private PngRenderer() {}

  /** Measures and lays out the view at exactly widthPx x heightPx and draws it into a new ARGB_8888 bitmap. */
  public static Bitmap drawScene(View view, int widthPx, int heightPx) {
    view.measure(View.MeasureSpec.makeMeasureSpec(widthPx, View.MeasureSpec.EXACTLY),
        View.MeasureSpec.makeMeasureSpec(heightPx, View.MeasureSpec.EXACTLY));
    view.layout(0, 0, widthPx, heightPx);
    Bitmap bitmap = Bitmap.createBitmap(widthPx, heightPx, Bitmap.Config.ARGB_8888);
    view.draw(new Canvas(bitmap));
    return bitmap;
  }

  /** Writes the bitmap as a PNG file, creating its folder. */
  public static void writePng(Bitmap bitmap, File png) throws IOException {
    File dir = png.getAbsoluteFile().getParentFile();
    if (!dir.isDirectory() && !dir.mkdirs()) {
      throw new IOException("cannot create " + dir);
    }
    try (FileOutputStream out = new FileOutputStream(png)) {
      if (!bitmap.compress(Bitmap.CompressFormat.PNG, 100, out)) {
        throw new IOException("PNG encoding failed for " + png);
      }
    }
  }
}
