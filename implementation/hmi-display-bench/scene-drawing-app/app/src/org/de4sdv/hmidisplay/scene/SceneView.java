// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The scene view of the scene drawing app: it draws the scene it was last shown, in the look of its start setting,
// for its size, and nothing else. onDraw issues exactly the draw calls of SceneLayout's draw list, in its order,
// by one rule per kind: a lane point a filled circle; the path a stroked polyline; an object a filled mark, a
// circle for level 1, a diamond for level 2 and a triangle for any other level, with that level's number to its
// right; an object outside the look's range an open circle, with the number for a level other than 1 and 2; a bar
// or a scale tick a line; an outside-range bar a dashed line, one line per dash, the dashes 3 widths long with
// gaps of 2 widths from its first point on, the last dash cut at its last point; a label a centred text. The chase
// look, made with its palette (the start setting scenePalette) and refused without one, has rules of its own
// (drawChase): background rows as rectangles, the path band as a filled path, lane marks and the bar as
// round-capped lines, blocks as rounded rectangles with a darker upper band (open outside the range), the own
// vehicle's mark and the label in a pill. Before the first scene, it draws nothing. Final, so no subclass
// can draw more than the draw list. UI thread only.
package org.de4sdv.hmidisplay.scene;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;

public final class SceneView extends View {

    private static final float TRIANGLE_HALF_WIDTH = 0.8660254f;
    private static final float DASH_LENGTH = 3f;
    private static final float DASH_GAP = 2f;

    private final SceneLook look;
    private final ChasePalette palette;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private DisplayScene scene;

    public SceneView(Context context, SceneLook look) {
        this(context, look, null);
    }

    public SceneView(Context context, SceneLook look, ChasePalette palette) {
        super(context);
        if (look == null) {
            throw new IllegalArgumentException("no look");
        }
        if (look == SceneLook.CHASE && palette == null) {
            throw new IllegalArgumentException("the chase look draws in a palette (scenePalette): none given");
        }
        this.look = look;
        this.palette = palette;
        setBackgroundColor(look == SceneLook.CHASE ? palette.backgroundTop() : ScenePalette.BACKGROUND);
    }

    public void showScene(DisplayScene newScene) {
        scene = newScene;
        invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        final DisplayScene shown = scene;
        if (shown == null || getWidth() <= 0 || getHeight() <= 0) {
            return;
        }
        for (Primitive primitive : SceneLayout.layout(shown, look, palette, getWidth(), getHeight()).primitives()) {
            if (look == SceneLook.CHASE) {
                drawChase(canvas, primitive);
            } else {
                draw(canvas, primitive);
            }
        }
    }

    // The chase look's rules; the proportions of the marks are the look's own (README).
    private void drawChase(Canvas canvas, Primitive primitive) {
        final PrimitiveKind kind = primitive.kind();
        final float size = (float) primitive.size();
        paint.setColor(primitive.color());
        if (kind == PrimitiveKind.BACKGROUND) {
            paint.setStyle(Paint.Style.FILL);
            canvas.drawRect((float) primitive.x(0), (float) primitive.y(0), (float) primitive.x(1),
                    (float) primitive.y(1), paint);
        } else if (kind == PrimitiveKind.PATH) {
            final Path band = new Path();
            band.moveTo((float) primitive.x(0), (float) primitive.y(0));
            for (int i = 1; i < primitive.pointCount(); i++) {
                band.lineTo((float) primitive.x(i), (float) primitive.y(i));
            }
            band.close();
            paint.setStyle(Paint.Style.FILL);
            canvas.drawPath(band, paint);
        } else if (kind == PrimitiveKind.LANE_POINT || kind == PrimitiveKind.ACTED_ON_BAR) {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(size);
            paint.setStrokeCap(Paint.Cap.ROUND);
            canvas.drawLine((float) primitive.x(0), (float) primitive.y(0), (float) primitive.x(1),
                    (float) primitive.y(1), paint);
            paint.setStrokeCap(Paint.Cap.BUTT);
        } else if (kind == PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE) {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(size);
            drawDashed(canvas, (float) primitive.x(0), (float) primitive.y(0), (float) primitive.x(1),
                    (float) primitive.y(1), size);
        } else if (kind == PrimitiveKind.OBJECT || kind == PrimitiveKind.OBJECT_OUTSIDE_RANGE) {
            drawBlock(canvas, primitive, size);
        } else if (kind == PrimitiveKind.OWN_VEHICLE) {
            final float x = (float) primitive.x(0);
            final float left = (float) primitive.x(1);
            final float top = (float) primitive.y(1);
            final float right = (float) primitive.x(2);
            final float bottom = (float) primitive.y(2);
            final float height = bottom - top;
            paint.setStyle(Paint.Style.FILL);
            canvas.drawRoundRect(left, top + 0.42f * height, right, bottom, 0.2f * height, 0.2f * height, paint);
            canvas.drawRoundRect(x - 0.74f * size, top, x + 0.74f * size, top + 0.62f * height, 0.22f * height,
                    0.22f * height, paint);
            paint.setColor(primitive.accent());
            canvas.drawRoundRect(x - 0.6f * size, top + 0.09f * height, x + 0.6f * size, top + 0.40f * height,
                    0.12f * height, 0.12f * height, paint);
        } else {
            // ACTED_ON_LABEL: a pill in the acted-on colour, its text centred in the accent colour
            final float top = (float) primitive.y(1);
            final float bottom = (float) primitive.y(2);
            final float radius = (bottom - top) / 2f;
            paint.setStyle(Paint.Style.FILL);
            canvas.drawRoundRect((float) primitive.x(1), top, (float) primitive.x(2), bottom, radius, radius, paint);
            paint.setColor(primitive.accent());
            paint.setTextSize(size);
            paint.setTextAlign(Paint.Align.CENTER);
            canvas.drawText(primitive.text(), (float) primitive.x(0), (float) primitive.y(0), paint);
        }
    }

    // One block of the chase look: filled with a darker upper band, or open when outside the range, then the number
    // of a level other than 1 and 2 to its right.
    private void drawBlock(Canvas canvas, Primitive block, float size) {
        final float x = (float) block.x(0);
        final float y = (float) block.y(0);
        final float left = (float) block.x(1);
        final float top = (float) block.y(1);
        final float right = (float) block.x(2);
        final float bottom = (float) block.y(2);
        final float corner = 0.3f * size;
        if (block.kind() == PrimitiveKind.OBJECT) {
            paint.setStyle(Paint.Style.FILL);
            canvas.drawRoundRect(left, top, right, bottom, corner, corner, paint);
            final float height = bottom - top;
            paint.setColor(block.accent());
            canvas.drawRoundRect(x - 0.78f * size, top + 0.08f * height, x + 0.78f * size, top + 0.32f * height,
                    0.15f * size, 0.15f * size, paint);
            paint.setColor(block.color());
        } else {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(Math.max(1.5f, size / 4f));
            canvas.drawRoundRect(left, top, right, bottom, corner, corner, paint);
        }
        if (!block.text().isEmpty()) {
            final float textSize = Math.max(11f, 1.1f * size);
            paint.setStyle(Paint.Style.FILL);
            paint.setTextSize(textSize);
            paint.setTextAlign(Paint.Align.LEFT);
            canvas.drawText(block.text(), right + 0.25f * size + 2f, y + 0.35f * textSize, paint);
        }
    }

    private void draw(Canvas canvas, Primitive primitive) {
        final float x = (float) primitive.x(0);
        final float y = (float) primitive.y(0);
        final float size = (float) primitive.size();
        paint.setColor(primitive.color());
        final PrimitiveKind kind = primitive.kind();
        if (kind == PrimitiveKind.LANE_POINT) {
            paint.setStyle(Paint.Style.FILL);
            canvas.drawCircle(x, y, size, paint);
        } else if (kind == PrimitiveKind.PATH) {
            final Path path = new Path();
            path.moveTo(x, y);
            for (int i = 1; i < primitive.pointCount(); i++) {
                path.lineTo((float) primitive.x(i), (float) primitive.y(i));
            }
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(size);
            canvas.drawPath(path, paint);
        } else if (kind == PrimitiveKind.OBJECT) {
            paint.setStyle(Paint.Style.FILL);
            if (primitive.level() == 1) {
                canvas.drawCircle(x, y, size, paint);
            } else if (primitive.level() == 2) {
                final Path diamond = new Path();
                diamond.moveTo(x, y - size);
                diamond.lineTo(x + size, y);
                diamond.lineTo(x, y + size);
                diamond.lineTo(x - size, y);
                diamond.close();
                canvas.drawPath(diamond, paint);
            } else {
                final float half = TRIANGLE_HALF_WIDTH * size;
                final Path triangle = new Path();
                triangle.moveTo(x, y - size);
                triangle.lineTo(x + half, y + 0.5f * size);
                triangle.lineTo(x - half, y + 0.5f * size);
                triangle.close();
                canvas.drawPath(triangle, paint);
            }
            drawLevelNumber(canvas, primitive, x, y, size);
        } else if (kind == PrimitiveKind.OBJECT_OUTSIDE_RANGE) {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(size / 3f);
            canvas.drawCircle(x, y, size, paint);
            drawLevelNumber(canvas, primitive, x, y, size);
        } else if (kind == PrimitiveKind.ACTED_ON_BAR || kind == PrimitiveKind.SCALE_TICK) {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(size);
            canvas.drawLine(x, y, (float) primitive.x(1), (float) primitive.y(1), paint);
        } else if (kind == PrimitiveKind.ACTED_ON_BAR_OUTSIDE_RANGE) {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(size);
            drawDashed(canvas, x, y, (float) primitive.x(1), (float) primitive.y(1), size);
        } else {
            // ACTED_ON_LABEL and SCALE_LABEL
            paint.setStyle(Paint.Style.FILL);
            paint.setTextSize(size);
            paint.setTextAlign(Paint.Align.CENTER);
            canvas.drawText(primitive.text(), x, y, paint);
        }
    }

    private void drawDashed(Canvas canvas, float x0, float y0, float x1, float y1, float width) {
        final float length = (float) Math.hypot(x1 - x0, y1 - y0);
        final float period = (DASH_LENGTH + DASH_GAP) * width;
        for (int i = 0; i * period < length; i++) {
            final float from = i * period / length;
            final float to = Math.min(i * period + DASH_LENGTH * width, length) / length;
            canvas.drawLine(x0 + from * (x1 - x0), y0 + from * (y1 - y0), x0 + to * (x1 - x0), y0 + to * (y1 - y0),
                    paint);
        }
    }

    private void drawLevelNumber(Canvas canvas, Primitive mark, float x, float y, float radius) {
        if (mark.text().isEmpty()) {
            return;
        }
        paint.setStyle(Paint.Style.FILL);
        paint.setTextSize(2f * radius);
        paint.setTextAlign(Paint.Align.LEFT);
        canvas.drawText(mark.text(), x + 1.5f * radius, y + 0.7f * radius, paint);
    }
}
