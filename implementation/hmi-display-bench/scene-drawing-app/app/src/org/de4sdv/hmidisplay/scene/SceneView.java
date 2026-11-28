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
// look, made with its palette (the start setting scenePalette) and refused without one, draws exactly the paint
// operations ChasePainter makes of the draw list, one platform call each (drawChase): paths filled or stroked in a
// colour or a gradient, blurred with a BlurMaskFilter where the mockup blurs, texts, and a clip with its restore.
// Before the first scene, it draws nothing. Final, so no subclass can draw more than the draw list. UI thread only.
package org.de4sdv.hmidisplay.scene;

import android.content.Context;
import android.graphics.BlurMaskFilter;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.Typeface;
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
        setBackgroundColor(look == SceneLook.CHASE ? palette.skyTop() : ScenePalette.BACKGROUND);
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
        final DrawList list = SceneLayout.layout(shown, look, palette, getWidth(), getHeight());
        if (look == SceneLook.CHASE) {
            drawChase(canvas, list);
            return;
        }
        for (Primitive primitive : list.primitives()) {
            draw(canvas, primitive);
        }
    }

    // The chase look: one platform call per paint operation of ChasePainter, each with a fresh paint (README).
    private void drawChase(Canvas canvas, DrawList list) {
        final Typeface regularFont = ChaseTypefaces.regular(getContext());
        final Typeface boldFont = ChaseTypefaces.bold(getContext());
        final Paint measure = new Paint(Paint.ANTI_ALIAS_FLAG);
        final ChasePainter.TextWidth width = (text, size, bold) -> {
            measure.setTypeface(bold ? boldFont : regularFont);
            measure.setTextSize((float) size);
            return measure.measureText(text);
        };
        for (PaintOp op : ChasePainter.ops(list, palette, getWidth(), getHeight(), width)) {
            if (op.type() == PaintOp.Type.RESTORE) {
                canvas.restore();
                continue;
            }
            if (op.type() == PaintOp.Type.CLIP) {
                canvas.save();
                canvas.clipPath(path(op));
                continue;
            }
            final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            paint.setColor(op.color());
            if (op.type() == PaintOp.Type.TEXT) {
                paint.setStyle(Paint.Style.FILL);
                paint.setTextSize((float) op.textSize());
                paint.setTextAlign(Paint.Align.LEFT);
                paint.setTypeface(op.bold() ? boldFont : regularFont);
                canvas.drawText(op.text(), (float) op.x(), (float) op.y(), paint);
                continue;
            }
            if (op.type() == PaintOp.Type.STROKE) {
                paint.setStyle(Paint.Style.STROKE);
                paint.setStrokeWidth((float) op.strokeWidth());
                if (op.roundCap()) {
                    paint.setStrokeCap(Paint.Cap.ROUND);
                }
                if (op.roundJoin()) {
                    paint.setStrokeJoin(Paint.Join.ROUND);
                }
            } else {
                paint.setStyle(Paint.Style.FILL);
            }
            if (op.shade() != PaintOp.Shade.NONE) {
                final double[] g = op.shadeGeometry();
                final double[] stops = op.shadeStops();
                final float[] positions = new float[stops.length];
                for (int i = 0; i < stops.length; i++) {
                    positions[i] = (float) stops[i];
                }
                paint.setShader(op.shade() == PaintOp.Shade.LINEAR
                        ? new LinearGradient((float) g[0], (float) g[1], (float) g[2], (float) g[3], op.shadeColors(),
                                positions, Shader.TileMode.CLAMP)
                        : new RadialGradient((float) g[0], (float) g[1], (float) g[2], op.shadeColors(), positions,
                                Shader.TileMode.CLAMP));
            }
            if (op.blurSigma() > 0.0) {
                paint.setMaskFilter(new BlurMaskFilter(op.blurRadiusPx(), BlurMaskFilter.Blur.NORMAL));
            }
            canvas.drawPath(path(op), paint);
        }
    }

    private static Path path(PaintOp op) {
        final Path path = new Path();
        op.replay(new PaintOp.PathSink() {
            @Override
            public void moveTo(double x, double y) {
                path.moveTo((float) x, (float) y);
            }

            @Override
            public void lineTo(double x, double y) {
                path.lineTo((float) x, (float) y);
            }

            @Override
            public void quadTo(double x1, double y1, double x, double y) {
                path.quadTo((float) x1, (float) y1, (float) x, (float) y);
            }

            @Override
            public void cubicTo(double x1, double y1, double x2, double y2, double x, double y) {
                path.cubicTo((float) x1, (float) y1, (float) x2, (float) y2, (float) x, (float) y);
            }

            @Override
            public void oval(double left, double top, double right, double bottom) {
                path.addOval((float) left, (float) top, (float) right, (float) bottom, Path.Direction.CW);
            }

            @Override
            public void roundRect(double left, double top, double right, double bottom, double radius) {
                path.addRoundRect((float) left, (float) top, (float) right, (float) bottom, (float) radius,
                        (float) radius, Path.Direction.CW);
            }

            @Override
            public void close() {
                path.close();
            }
        });
        return path;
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
