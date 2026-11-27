package org.de4sdv.hmidisplay.render;

import android.graphics.Bitmap;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.view.View;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.util.List;

/** Draws a view into a bitmap at the scene area's size and writes bitmaps as PNG files. */
public final class PngRenderer {
  /** The caption text colour and the band's padding in px. */
  public static final int CAPTION_TEXT = 0xFFFFFFFF;
  public static final int CAPTION_PADDING = 12;

  private PngRenderer() {}

  /** A rendered case: the PNG's pixels, the scene area and the caption band inside them. */
  public static final class Image {
    public final Bitmap bitmap;
    public final Rect sceneArea;
    public final Rect captionBand;

    Image(Bitmap bitmap, Rect sceneArea, Rect captionBand) {
      this.bitmap = bitmap;
      this.sceneArea = sceneArea;
      this.captionBand = captionBand;
    }
  }

  /** Renders a case: its view in the scene area. Skeleton: no caption band yet. */
  public static Image render(RenderCase renderCase, Context context, int widthPx, int heightPx) {
    Bitmap scene = drawScene(renderCase.makeView(context), widthPx, heightPx);
    return new Image(scene, new Rect(0, 0, widthPx, heightPx), new Rect(0, heightPx, widthPx, heightPx));
  }

  /** The caption's paint. */
  public static Paint captionPaint() {
    Paint p = new Paint();
    p.setAntiAlias(true);
    p.setColor(CAPTION_TEXT);
    p.setTextSize(18f);
    return p;
  }

  /** Skeleton: one row, unwrapped. */
  public static List<String> wrap(String text, Paint paint, int widthPx) {
    return List.of(text);
  }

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
