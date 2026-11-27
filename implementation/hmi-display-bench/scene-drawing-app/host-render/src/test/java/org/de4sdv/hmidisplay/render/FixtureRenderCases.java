package org.de4sdv.hmidisplay.render;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;
import java.util.List;

/**
 * The harness's own fixture: a view with shapes, a polyline and text in known colours at known places. It is no scene
 * of the scene drawing app; it proves that the harness turns view code into real pixels.
 */
public final class FixtureRenderCases {
  public static final int BACKGROUND = 0xFF101418;
  public static final int RECT = 0xFFE53935;
  public static final int POLYLINE = 0xFF43A047;
  public static final int TEXT = 0xFFFFFFFF;

  /** The filled rectangle: left, top, right, bottom. */
  public static final int[] RECT_LTRB = {40, 40, 240, 200};
  /** The polyline's three points, joined in order. */
  public static final float[] POLYLINE_XY = {300f, 100f, 500f, 300f, 700f, 100f};
  public static final float POLYLINE_WIDTH = 12f;
  /** The single glyph whose inside the tests read, its origin and size. */
  public static final String GLYPH = "I";
  public static final float GLYPH_X = 300f;
  public static final float GLYPH_Y = 460f;
  public static final float GLYPH_SIZE = 160f;
  public static final String LABEL = "Fixture 12 m +5 km/h";

  public static final String CAPTION_LINE_1 =
      "Stand-in fixture view of the render harness, not a scene and not the car's display. "
          + "No vehicle speed, no warning, no timing meaning.";

  private FixtureRenderCases() {}

  /** The fixture cases, in render order. */
  public static List<RenderCase> all() {
    return List.of(shapesAndText(), plain());
  }

  public static RenderCase shapesAndText() {
    return new Fixture("fixture-shapes-and-text", true);
  }

  public static RenderCase plain() {
    return new Fixture("fixture-plain", false);
  }

  public static Paint glyphPaint() {
    Paint p = new Paint();
    p.setAntiAlias(true);
    p.setColor(TEXT);
    p.setTextSize(GLYPH_SIZE);
    return p;
  }

  private static final class Fixture implements RenderCase {
    private final String id;
    private final boolean shapes;

    Fixture(String id, boolean shapes) {
      this.id = id;
      this.shapes = shapes;
    }

    @Override
    public String caseId() {
      return id;
    }

    @Override
    public View makeView(Context context) {
      return new FixtureView(context, shapes);
    }

    @Override
    public String captionLine1() {
      return CAPTION_LINE_1;
    }

    @Override
    public String captionLine2() {
      String commit = System.getProperty("de4sdv.render.codeCommit", "uncommitted");
      String commit8 = commit.length() >= 8 ? commit.substring(0, 8) : commit;
      return "case " + id + "  code " + commit8 + "  input none (fixture)";
    }
  }

  /** Draws the fixture; with shapes off, the background alone. */
  static final class FixtureView extends View {
    private final boolean shapes;

    FixtureView(Context context, boolean shapes) {
      super(context);
      this.shapes = shapes;
    }

    @Override
    protected void onDraw(Canvas canvas) {
      canvas.drawColor(BACKGROUND);
      if (!shapes) {
        return;
      }
      Paint fill = new Paint();
      fill.setAntiAlias(false);
      fill.setStyle(Paint.Style.FILL);
      fill.setColor(RECT);
      canvas.drawRect(RECT_LTRB[0], RECT_LTRB[1], RECT_LTRB[2], RECT_LTRB[3], fill);
      Paint line = new Paint();
      line.setAntiAlias(false);
      line.setStyle(Paint.Style.STROKE);
      line.setStrokeWidth(POLYLINE_WIDTH);
      line.setColor(POLYLINE);
      Path path = new Path();
      path.moveTo(POLYLINE_XY[0], POLYLINE_XY[1]);
      for (int i = 2; i < POLYLINE_XY.length; i += 2) {
        path.lineTo(POLYLINE_XY[i], POLYLINE_XY[i + 1]);
      }
      canvas.drawPath(path, line);
      canvas.drawText(GLYPH, GLYPH_X, GLYPH_Y, glyphPaint());
      Paint label = new Paint();
      label.setAntiAlias(true);
      label.setColor(TEXT);
      label.setTextSize(40f);
      canvas.drawText(LABEL, 40f, 300f, label);
    }
  }
}
