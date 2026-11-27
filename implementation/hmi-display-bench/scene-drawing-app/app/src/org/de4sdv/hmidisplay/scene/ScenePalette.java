// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The colours of the scene view, as ARGB ints: one per kind, and one per level 1, level 2 and any other level.
// The look of the scene is out of the model's scope; the colours are the view's own and carry no meaning of a
// warning. Public for the pixel checks of the render cases.
package org.de4sdv.hmidisplay.scene;

public final class ScenePalette {

    public static final int BACKGROUND = 0xFF101418;
    public static final int LANE_POINT = 0xFFDDDDDD;
    public static final int PATH = 0xFF3FA9F5;
    public static final int LEVEL_1 = 0xFF4CAF50;
    public static final int LEVEL_2 = 0xFFFF9800;
    public static final int LEVEL_OTHER = 0xFFB06AD9;
    public static final int ACTED_ON = 0xFFFFE135;
    public static final int SCALE = 0xFF8A8F98;

    private ScenePalette() {}

    public static int forLevel(int level) {
        if (level == 1) {
            return LEVEL_1;
        }
        if (level == 2) {
            return LEVEL_2;
        }
        return LEVEL_OTHER;
    }
}
