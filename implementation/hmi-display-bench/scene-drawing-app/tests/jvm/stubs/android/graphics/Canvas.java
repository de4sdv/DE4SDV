// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

import de4sdv.teststubs.Calls;

public class Canvas {

    private static String style(Paint paint) {
        return String.format("c=%08x %s", paint.getColor(), paint.getStyle())
                + (paint.getStyle() == Paint.Style.STROKE ? " w=" + paint.getStrokeWidth() : "")
                + extras(paint);
    }

    // What the chase look sets beyond the colour, style and width; nothing for a paint that keeps the defaults.
    private static String extras(Paint paint) {
        return (paint.getStyle() == Paint.Style.STROKE && paint.getStrokeCap() != Paint.Cap.BUTT
                ? " cap=" + paint.getStrokeCap() : "")
                + (paint.getStyle() == Paint.Style.STROKE && paint.getStrokeJoin() != Paint.Join.MITER
                ? " join=" + paint.getStrokeJoin() : "")
                + (paint.getShader() == null ? "" : " shader=" + paint.getShader().describe())
                + (paint.getMaskFilter() == null ? "" : " mask=" + paint.getMaskFilter().describe());
    }

    public void drawCircle(float cx, float cy, float radius, Paint paint) {
        Calls.add("circle " + cx + " " + cy + " " + radius + " | " + style(paint));
    }

    public void drawLine(float startX, float startY, float stopX, float stopY, Paint paint) {
        Calls.add("line " + startX + " " + startY + " " + stopX + " " + stopY + " | "
                + String.format("c=%08x w=", paint.getColor()) + paint.getStrokeWidth()
                + (paint.getStrokeCap() == Paint.Cap.BUTT ? "" : " cap=" + paint.getStrokeCap()));
    }

    public void drawRect(float left, float top, float right, float bottom, Paint paint) {
        Calls.add("rect " + left + " " + top + " " + right + " " + bottom + " | " + style(paint));
    }

    public void drawRoundRect(float left, float top, float right, float bottom, float rx, float ry, Paint paint) {
        Calls.add("roundrect " + left + " " + top + " " + right + " " + bottom + " " + rx + " " + ry + " | "
                + style(paint));
    }

    public void drawPath(Path path, Paint paint) {
        Calls.add("path " + path.recordedOps() + " | " + style(paint));
    }

    public void drawText(String text, float x, float y, Paint paint) {
        final Typeface tf = paint.getTypeface();
        final String font = tf == null ? "" : tf == Typeface.DEFAULT_BOLD ? " bold"
                : tf == Typeface.DEFAULT ? "" : " font=" + tf;
        Calls.add("text '" + text + "' " + x + " " + y + " | "
                + String.format("c=%08x %s size=", paint.getColor(), paint.getStyle()) + paint.getTextSize()
                + " " + paint.getTextAlign() + font);
    }

    public int save() {
        Calls.add("save");
        return 1;
    }

    public boolean clipPath(Path path) {
        Calls.add("clip " + path.recordedOps());
        return true;
    }

    public void restore() {
        Calls.add("restore");
    }
}
