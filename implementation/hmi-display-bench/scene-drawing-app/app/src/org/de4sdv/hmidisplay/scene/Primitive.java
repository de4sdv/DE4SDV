// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// One element of a draw list: its kind, its colour (ARGB), its points in px, and, by kind, the level of its
// object, its text and its size in px (the radius of a point or a mark, the width of a line, the size of a text).
// The level is that of the object for OBJECT and OBJECT_OUTSIDE_RANGE and 0 for the other kinds; the text is
// the level's number for a level other than 1 and 2, the label's text for a label, and empty otherwise. A primitive
// of the chase look may carry a second colour, its accent.
package org.de4sdv.hmidisplay.scene;

public final class Primitive {

    private final PrimitiveKind kind;
    private final int color;
    private final double[] xy;
    private final int level;
    private final String text;
    private final double size;
    private final int accent;

    Primitive(PrimitiveKind kind, int color, double[] xy, int level, String text, double size) {
        this(kind, color, xy, level, text, size, 0);
    }

    Primitive(PrimitiveKind kind, int color, double[] xy, int level, String text, double size, int accent) {
        this.kind = kind;
        this.color = color;
        this.xy = xy.clone();
        this.level = level;
        this.text = text;
        this.size = size;
        this.accent = accent;
    }

    public PrimitiveKind kind() {
        return kind;
    }

    public int color() {
        return color;
    }

    public int pointCount() {
        return xy.length / 2;
    }

    public double x(int index) {
        return xy[2 * index];
    }

    public double y(int index) {
        return xy[2 * index + 1];
    }

    public int level() {
        return level;
    }

    public String text() {
        return text;
    }

    public double size() {
        return size;
    }

    /** The second colour of a chase look primitive (a block's upper band, the label's text, the own vehicle's
     *  window); 0 for the other kinds and looks. */
    public int accent() {
        return accent;
    }

    /** Skeleton: the numbers of a chase look primitive (none yet). */
    public double aux(int index) {
        return 0.0;
    }

    public int auxCount() {
        return 0;
    }
}
