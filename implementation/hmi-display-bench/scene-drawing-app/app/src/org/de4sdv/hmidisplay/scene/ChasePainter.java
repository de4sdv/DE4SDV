// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The paint operations of the chase look (skeleton: the tests of the chase2 look compile against it; it paints
// nothing yet). Android-free.
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.List;

public final class ChasePainter {

    /** The width in px of a text in the view's font, bold or not, at a size in px. */
    public interface TextWidth {
        double width(String text, double size, boolean bold);
    }

    private ChasePainter() {}

    public static List<PaintOp> ops(DrawList list, ChasePalette palette, int widthPx, int heightPx,
            TextWidth measure) {
        return new ArrayList<>();
    }
}
