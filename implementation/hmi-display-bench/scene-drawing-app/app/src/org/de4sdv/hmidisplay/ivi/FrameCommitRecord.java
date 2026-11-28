// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Deterministic JSONL record builder for SceneDrawingApplication on the IVI VM.
package org.de4sdv.hmidisplay.ivi;

public final class FrameCommitRecord {

    public static final String TAG = "DE4SDV_HMI_SCENE";
    public static final String FILE = "scene_frames.jsonl";

    private FrameCommitRecord() {}

    public static String line(String kind, long tMonoNs, long tRealNs, Object... keyValues) {
        if (keyValues.length % 2 != 0) {
            throw new IllegalArgumentException("keyValues must be key/value pairs");
        }
        final StringBuilder sb = new StringBuilder(160);
        sb.append("{\"kind\":");
        appendString(sb, kind);
        sb.append(",\"t_mono_ns\":").append(tMonoNs);
        sb.append(",\"t_real_ns\":").append(tRealNs);
        for (int i = 0; i < keyValues.length; i += 2) {
            final String key = String.valueOf(keyValues[i]);
            final Object val = keyValues[i + 1];
            sb.append(',');
            appendString(sb, key);
            sb.append(':');
            appendValue(sb, val);
        }
        sb.append('}');
        return sb.toString();
    }

    private static void appendValue(StringBuilder sb, Object val) {
        if (val == null) {
            sb.append("null");
        } else if (val instanceof Boolean || val instanceof Integer || val instanceof Long) {
            sb.append(val);
        } else if (val instanceof Double) {
            final double d = (Double) val;
            if (!Double.isFinite(d)) {
                sb.append("null");
            } else {
                sb.append(d);
            }
        } else if (val instanceof Float) {
            final float f = (Float) val;
            if (!Float.isFinite(f)) {
                sb.append("null");
            } else {
                sb.append(f);
            }
        } else {
            appendString(sb, String.valueOf(val));
        }
    }

    private static void appendString(StringBuilder sb, String s) {
        sb.append('"');
        for (int i = 0; i < s.length(); i++) {
            final char c = s.charAt(i);
            switch (c) {
                case '"': sb.append("\\\""); break;
                case '\\': sb.append("\\\\"); break;
                case '\n': sb.append("\\n"); break;
                case '\r': sb.append("\\r"); break;
                case '\t': sb.append("\\t"); break;
                default:
                    if (c < 0x20) {
                        sb.append(String.format("\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
            }
        }
        sb.append('"');
    }
}
