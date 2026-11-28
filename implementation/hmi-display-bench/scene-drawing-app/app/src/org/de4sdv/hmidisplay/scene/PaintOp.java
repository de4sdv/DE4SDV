// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// One paint operation of the chase look, as ChasePainter gives it and as SceneView issues it, one platform call per
// operation: FILL or STROKE a path, with a colour or a linear or radial gradient and an optional Gaussian blur; TEXT
// at its baseline, left-aligned; CLIP to a path until the next RESTORE. A path is a list of segments: move, line,
// quadratic and cubic curves, close, an oval and a rounded rectangle, all in px of the scene area. Its role names
// what it draws (for example "car-body", "ring", "pill"), so that tests can find it; the role is never drawn.
// Android-free.
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.List;

public final class PaintOp {

    /** What the operation does. */
    public enum Type { FILL, STROKE, TEXT, CLIP, RESTORE }

    /** How the operation is shaded: its colour alone, or a gradient. */
    public enum Shade { NONE, LINEAR, RADIAL }

    /** The receiver of a path's segments. */
    public interface PathSink {
        void moveTo(double x, double y);

        void lineTo(double x, double y);

        void quadTo(double x1, double y1, double x, double y);

        void cubicTo(double x1, double y1, double x2, double y2, double x, double y);

        void oval(double left, double top, double right, double bottom);

        void roundRect(double left, double top, double right, double bottom, double radius);

        void close();
    }

    private static final int MOVE = 0;
    private static final int LINE = 1;
    private static final int QUAD = 2;
    private static final int CUBIC = 3;
    private static final int CLOSE = 4;
    private static final int OVAL = 5;
    private static final int ROUND_RECT = 6;
    private static final int[] ARGS = {2, 2, 4, 6, 0, 4, 5};

    private final Type type;
    private final String role;
    private final double[] path;
    private final int color;
    private final Shade shade;
    private final double[] shadeGeometry;
    private final int[] shadeColors;
    private final double[] shadeStops;
    private final double blurSigma;
    private final double strokeWidth;
    private final boolean roundCap;
    private final boolean roundJoin;
    private final String text;
    private final double x;
    private final double y;
    private final double textSize;
    private final boolean bold;

    private PaintOp(Builder b) {
        this.type = b.type;
        this.role = b.role;
        this.path = b.path.stream().mapToDouble(Double::doubleValue).toArray();
        this.color = b.color;
        this.shade = b.shade;
        this.shadeGeometry = b.shadeGeometry.clone();
        this.shadeColors = b.shadeColors.clone();
        this.shadeStops = b.shadeStops.clone();
        this.blurSigma = b.blurSigma;
        this.strokeWidth = b.strokeWidth;
        this.roundCap = b.roundCap;
        this.roundJoin = b.roundJoin;
        this.text = b.text;
        this.x = b.x;
        this.y = b.y;
        this.textSize = b.textSize;
        this.bold = b.bold;
    }

    public Type type() {
        return type;
    }

    public String role() {
        return role;
    }

    /** The colour (ARGB): of the fill, the stroke or the text; opaque black under a gradient. */
    public int color() {
        return color;
    }

    public Shade shade() {
        return shade;
    }

    /** LINEAR: x0, y0, x1, y1. RADIAL: the centre's x and y and the outer radius. */
    public double[] shadeGeometry() {
        return shadeGeometry.clone();
    }

    public int[] shadeColors() {
        return shadeColors.clone();
    }

    /** The gradient's stops, from 0 to 1, one per colour. */
    public double[] shadeStops() {
        return shadeStops.clone();
    }

    /** The blur's standard deviation in px, as the mockup's canvas gives it; 0 for none. */
    public double blurSigma() {
        return blurSigma;
    }

    /**
     * The platform's blur radius for blurSigma: Skia, behind BlurMaskFilter, takes sigma = 0.57735 x radius + 0.5,
     * so radius = (sigma - 0.5) / 0.57735, and at least 0.1 px.
     */
    public float blurRadiusPx() {
        return (float) Math.max(0.1, (blurSigma - 0.5) / 0.57735);
    }

    public double strokeWidth() {
        return strokeWidth;
    }

    public boolean roundCap() {
        return roundCap;
    }

    public boolean roundJoin() {
        return roundJoin;
    }

    public String text() {
        return text;
    }

    /** TEXT: the baseline's left end. */
    public double x() {
        return x;
    }

    public double y() {
        return y;
    }

    public double textSize() {
        return textSize;
    }

    public boolean bold() {
        return bold;
    }

    /** Hands the path's segments, in order, to the sink. */
    public void replay(PathSink sink) {
        int i = 0;
        while (i < path.length) {
            final int code = (int) path[i];
            final double[] a = new double[ARGS[code]];
            System.arraycopy(path, i + 1, a, 0, a.length);
            switch (code) {
                case MOVE:
                    sink.moveTo(a[0], a[1]);
                    break;
                case LINE:
                    sink.lineTo(a[0], a[1]);
                    break;
                case QUAD:
                    sink.quadTo(a[0], a[1], a[2], a[3]);
                    break;
                case CUBIC:
                    sink.cubicTo(a[0], a[1], a[2], a[3], a[4], a[5]);
                    break;
                case CLOSE:
                    sink.close();
                    break;
                case OVAL:
                    sink.oval(a[0], a[1], a[2], a[3]);
                    break;
                default:
                    sink.roundRect(a[0], a[1], a[2], a[3], a[4]);
            }
            i += 1 + a.length;
        }
    }

    /** The box of the path's points and control points: left, top, right, bottom; for TEXT its baseline point. */
    public double[] bounds() {
        final double[] b = {Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
        if (type == Type.TEXT) {
            return new double[] {x, y, x, y};
        }
        int i = 0;
        while (i < path.length) {
            final int code = (int) path[i];
            for (int k = 0; k + 1 < ARGS[code] && (code != ROUND_RECT || k < 4); k += 2) {
                b[0] = Math.min(b[0], path[i + 1 + k]);
                b[1] = Math.min(b[1], path[i + 2 + k]);
                b[2] = Math.max(b[2], path[i + 1 + k]);
                b[3] = Math.max(b[3], path[i + 2 + k]);
            }
            i += 1 + ARGS[code];
        }
        return b;
    }

    static Builder of(Type type, String role) {
        return new Builder(type, role);
    }

    /** The builder of one operation (package only: ChasePainter makes them). */
    static final class Builder {
        private final Type type;
        private final String role;
        private final List<Double> path = new ArrayList<>();
        private int color = 0xFF000000;
        private Shade shade = Shade.NONE;
        private double[] shadeGeometry = new double[0];
        private int[] shadeColors = new int[0];
        private double[] shadeStops = new double[0];
        private double blurSigma;
        private double strokeWidth;
        private boolean roundCap;
        private boolean roundJoin;
        private String text = "";
        private double x;
        private double y;
        private double textSize;
        private boolean bold;

        private Builder(Type type, String role) {
            this.type = type;
            this.role = role;
        }

        private Builder seg(int code, double... args) {
            path.add((double) code);
            for (double v : args) {
                path.add(v);
            }
            return this;
        }

        Builder moveTo(double px, double py) {
            return seg(MOVE, px, py);
        }

        Builder lineTo(double px, double py) {
            return seg(LINE, px, py);
        }

        Builder quadTo(double x1, double y1, double px, double py) {
            return seg(QUAD, x1, y1, px, py);
        }

        Builder cubicTo(double x1, double y1, double x2, double y2, double px, double py) {
            return seg(CUBIC, x1, y1, x2, y2, px, py);
        }

        Builder close() {
            return seg(CLOSE);
        }

        Builder oval(double cx, double cy, double rx, double ry) {
            return seg(OVAL, cx - rx, cy - ry, cx + rx, cy + ry);
        }

        Builder roundRect(double left, double top, double width, double height, double radius) {
            return seg(ROUND_RECT, left, top, left + width, top + height, radius);
        }

        Builder color(int argb) {
            this.color = argb;
            return this;
        }

        Builder linear(double x0, double y0, double x1, double y1, int[] colors, double[] stops) {
            this.shade = Shade.LINEAR;
            this.shadeGeometry = new double[] {x0, y0, x1, y1};
            this.shadeColors = colors.clone();
            this.shadeStops = stops.clone();
            this.color = 0xFF000000;
            return this;
        }

        Builder radial(double cx, double cy, double radius, int[] colors, double[] stops) {
            this.shade = Shade.RADIAL;
            this.shadeGeometry = new double[] {cx, cy, radius};
            this.shadeColors = colors.clone();
            this.shadeStops = stops.clone();
            this.color = 0xFF000000;
            return this;
        }

        Builder blur(double sigma) {
            this.blurSigma = sigma;
            return this;
        }

        Builder stroke(double width, boolean cap, boolean join) {
            this.strokeWidth = width;
            this.roundCap = cap;
            this.roundJoin = join;
            return this;
        }

        Builder text(String value, double px, double py, double size, boolean isBold) {
            this.text = value;
            this.x = px;
            this.y = py;
            this.textSize = size;
            this.bold = isBold;
            return this;
        }

        PaintOp build() {
            return new PaintOp(this);
        }
    }
}
