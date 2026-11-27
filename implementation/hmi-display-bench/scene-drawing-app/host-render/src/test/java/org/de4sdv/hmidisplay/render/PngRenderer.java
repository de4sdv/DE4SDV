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
import java.util.ArrayList;
import java.util.List;

/** Draws a view into a bitmap at the scene area's size and writes bitmaps as PNG files. */
public final class PngRenderer {
  /** The caption text colour and the band's padding in px. */
  public static final int CAPTION_TEXT = 0xFFFFFFFF;
  public static final int CAPTION_PADDING = 12;
  public static final int CAPTION_BACKGROUND = 0xFF000000;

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

  /**
   * Renders a case: its view fills the scene area (0, 0, widthPx, heightPx); the caption band, drawn here and not by
   * the view, lies below it at the full width and holds both caption lines, wrapped to the width.
   */
  public static Image render(RenderCase renderCase, Context context, int widthPx, int heightPx) {
    Bitmap scene = drawScene(renderCase.makeView(context), widthPx, heightPx);
    Paint paint = captionPaint();
    List<String> rows = new ArrayList<>(wrap(renderCase.captionLine1(), paint, widthPx));
    rows.addAll(wrap(renderCase.captionLine2(), paint, widthPx));
    int rowHeight = (int) Math.ceil(paint.getFontSpacing());
    int bandHeight = 2 * CAPTION_PADDING + rows.size() * rowHeight;
    Bitmap bitmap = Bitmap.createBitmap(widthPx, heightPx + bandHeight, Bitmap.Config.ARGB_8888);
    Canvas canvas = new Canvas(bitmap);
    canvas.drawBitmap(scene, 0f, 0f, null);
    Rect band = new Rect(0, heightPx, widthPx, heightPx + bandHeight);
    Paint background = new Paint();
    background.setColor(CAPTION_BACKGROUND);
    canvas.drawRect(band, background);
    float baseline = heightPx + CAPTION_PADDING - paint.ascent();
    for (String row : rows) {
      canvas.drawText(row, CAPTION_PADDING, baseline, paint);
      baseline += rowHeight;
    }
    return new Image(bitmap, new Rect(0, 0, widthPx, heightPx), band);
  }

  /** The caption's paint. */
  public static Paint captionPaint() {
    Paint p = new Paint();
    p.setAntiAlias(true);
    p.setColor(CAPTION_TEXT);
    p.setTextSize(18f);
    return p;
  }

  /** The separator of the fields of a caption line such as line 2: two spaces. */
  public static final String FIELD_SEPARATOR = "  ";

  /**
   * Splits text into rows that each fit the width less the band's padding on both sides. A text of fields joined by
   * FIELD_SEPARATOR, as caption line 2, is split only between its fields, never inside one; any other text at its
   * spaces. A row holds at least one field or word, even one wider than the limit.
   */
  public static List<String> wrap(String text, Paint paint, int widthPx) {
    float limit = widthPx - 2f * CAPTION_PADDING;
    String separator = text.contains(FIELD_SEPARATOR) ? FIELD_SEPARATOR : " ";
    List<String> rows = new ArrayList<>();
    StringBuilder row = new StringBuilder();
    for (String word : text.split(separator)) {
      String candidate = row.length() == 0 ? word : row + separator + word;
      if (row.length() > 0 && paint.measureText(candidate) > limit) {
        rows.add(row.toString());
        row = new StringBuilder(word);
      } else {
        row = new StringBuilder(candidate);
      }
    }
    rows.add(row.toString());
    return rows;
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
