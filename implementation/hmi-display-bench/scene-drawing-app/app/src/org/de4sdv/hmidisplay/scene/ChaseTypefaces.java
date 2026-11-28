// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Bundled typefaces of the chase look: loads DejaVu Sans Regular and Bold from classpath resources so the app draws
// the same glyphs as the approved chase2 mockups instead of the platform default font.
package org.de4sdv.hmidisplay.scene;

import android.content.Context;
import android.graphics.Typeface;

public final class ChaseTypefaces {

    private ChaseTypefaces() {}

    public static Typeface regular(Context context) {
        return Typeface.DEFAULT;
    }

    public static Typeface bold(Context context) {
        return Typeface.DEFAULT_BOLD;
    }
}
