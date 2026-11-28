// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

public class Paint {
    public static final int ANTI_ALIAS_FLAG = 1;

    public enum Style { FILL, STROKE, FILL_AND_STROKE }

    public enum Align { LEFT, CENTER, RIGHT }

    public enum Cap { BUTT, ROUND, SQUARE }

    public enum Join { MITER, ROUND, BEVEL }

    private int color;
    private Style style = Style.FILL;
    private float strokeWidth;
    private float textSize = 12f;
    private Align textAlign = Align.LEFT;
    private Cap strokeCap = Cap.BUTT;
    private Join strokeJoin = Join.MITER;
    private Shader shader;
    private MaskFilter maskFilter;
    private Typeface typeface;

    public Paint(int flags) {}

    public void setColor(int color) {
        this.color = color;
    }

    public int getColor() {
        return color;
    }

    public void setStyle(Style style) {
        this.style = style;
    }

    public Style getStyle() {
        return style;
    }

    public void setStrokeWidth(float width) {
        this.strokeWidth = width;
    }

    public float getStrokeWidth() {
        return strokeWidth;
    }

    public void setTextSize(float textSize) {
        this.textSize = textSize;
    }

    public float getTextSize() {
        return textSize;
    }

    public void setTextAlign(Align align) {
        this.textAlign = align;
    }

    public Align getTextAlign() {
        return textAlign;
    }

    public void setStrokeCap(Cap cap) {
        this.strokeCap = cap;
    }

    public Cap getStrokeCap() {
        return strokeCap;
    }

    public void setStrokeJoin(Join join) {
        this.strokeJoin = join;
    }

    public Join getStrokeJoin() {
        return strokeJoin;
    }

    public Shader setShader(Shader shader) {
        this.shader = shader;
        return shader;
    }

    public Shader getShader() {
        return shader;
    }

    public MaskFilter setMaskFilter(MaskFilter maskFilter) {
        this.maskFilter = maskFilter;
        return maskFilter;
    }

    public MaskFilter getMaskFilter() {
        return maskFilter;
    }

    public Typeface setTypeface(Typeface typeface) {
        this.typeface = typeface;
        return typeface;
    }

    public Typeface getTypeface() {
        return typeface;
    }

    /** The stand-in's text width: 0.6 x the text size per character. */
    public float measureText(String text) {
        return 0.6f * textSize * text.length();
    }
}
