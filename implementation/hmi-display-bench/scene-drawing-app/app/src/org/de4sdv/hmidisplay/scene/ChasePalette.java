// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The two palettes of the chase look, the start setting scenePalette: dark or light. Their colours are the lead's
// chase2 mockups' (render.js, its two pal objects), as ARGB ints: an rgb triple is opaque, an rgba colour has the
// alpha round(alpha x 255). The roles: the sky and the ground (with the ground's stop at 0.35, the mockup's
// mix(fog, ..., 0.6) truncated), the fog the far ends fade into, the lane's road fill and its lines, the ticks
// (grid) and their labels (center), the path's fill and edges, the accent of the acted-on mark and its pill with
// the pill's text, the own car, its glass and the light bars, one colour per level 1, level 2 and any other level,
// the other cars' glass, the cars' shadow and the vignette. The look of the scene is out of the model's scope; the
// colours are the view's own and carry no meaning of a warning. The plan, road and strip looks draw in
// ScenePalette's colours.
package org.de4sdv.hmidisplay.scene;

public enum ChasePalette {
    DARK("dark", new int[] {
        0xFF05070B, 0xFF18202B, 0xFF0F141C, 0xFF0A0D12, 0xFF18202B, 0xFF212832, 0xFF5C687A, 0xFF283240, 0xFF788496,
        0xFF388CFF, 0xFF78B4FF, 0xFF3B8BFF, 0xFFFFFFFF, 0xFFECEFF4, 0xFF161C26, 0xFFFF3B3B, 0xFFC8CED7, 0xFFECA43A,
        0xFF768090, 0xFF121821, 0x8C000000, 0x73000000}, 0.42),
    LIGHT("light", new int[] {
        0xFFF4F6F9, 0xFFDFE4EA, 0xFFD7DDE4, 0xFFD3D9E0, 0xFFDFE4EA, 0xFFC4CBD4, 0xFF96A0AE, 0xFFBEC5CE, 0xFF808A98,
        0xFF2470F0, 0xFF2470F0, 0xFF1F6FE5, 0xFFFFFFFF, 0xFFFFFFFF, 0xFF303A48, 0xFFE5383B, 0xFF76808E, 0xFFE28C1E,
        0xFFAAB2BE, 0xFF3C4654, 0x59283240, 0x1F3C4655}, 0.34);

    /** The default chase palette for first-look renders and previews. */
    public static final ChasePalette DEFAULT = LIGHT;

    private static final int SKY_TOP = 0;
    private static final int HORIZON = 1;
    private static final int GROUND_MID = 2;
    private static final int GROUND_NEAR = 3;
    private static final int FOG = 4;
    private static final int ROAD = 5;
    private static final int ROAD_EDGE = 6;
    private static final int GRID = 7;
    private static final int CENTER = 8;
    private static final int PATH = 9;
    private static final int PATH_EDGE = 10;
    private static final int ACCENT = 11;
    private static final int PILL_TEXT = 12;
    private static final int EGO = 13;
    private static final int EGO_GLASS = 14;
    private static final int TAIL = 15;
    private static final int LEVEL_1 = 16;
    private static final int LEVEL_2 = 17;
    private static final int LEVEL_OTHER = 18;
    private static final int GLASS = 19;
    private static final int SHADOW = 20;
    private static final int VIGNETTE = 21;

    private final String setting;
    private final int[] colors;
    private final double pathAlpha;

    ChasePalette(String setting, int[] colors, double pathAlpha) {
        this.setting = setting;
        this.colors = colors.clone();
        this.pathAlpha = pathAlpha;
    }

    /** The start setting string of this palette ("dark" or "light"). */
    public String setting() {
        return setting;
    }

    /** The palette of the start setting scenePalette: "dark" or "light", verbatim; any other value is refused. */
    public static ChasePalette fromSetting(String value) {
        if ("dark".equals(value)) {
            return DARK;
        }
        if ("light".equals(value)) {
            return LIGHT;
        }
        throw new IllegalArgumentException("scenePalette must be dark or light, got "
                + (value == null ? "none" : "\"" + value + "\""));
    }

    public int skyTop() {
        return colors[SKY_TOP];
    }

    public int horizon() {
        return colors[HORIZON];
    }

    /** The ground gradient's stop at 0.35 between the horizon and the near ground. */
    public int groundMid() {
        return colors[GROUND_MID];
    }

    public int groundNear() {
        return colors[GROUND_NEAR];
    }

    public int fog() {
        return colors[FOG];
    }

    public int road() {
        return colors[ROAD];
    }

    public int roadEdge() {
        return colors[ROAD_EDGE];
    }

    public int grid() {
        return colors[GRID];
    }

    public int center() {
        return colors[CENTER];
    }

    public int path() {
        return colors[PATH];
    }

    public int pathEdge() {
        return colors[PATH_EDGE];
    }

    /** The alpha of the path ribbon's fill at its near end: 0.42 dark, 0.34 light. */
    public double pathAlpha() {
        return pathAlpha;
    }

    public int accent() {
        return colors[ACCENT];
    }

    public int pillText() {
        return colors[PILL_TEXT];
    }

    public int ego() {
        return colors[EGO];
    }

    public int egoGlass() {
        return colors[EGO_GLASS];
    }

    public int tail() {
        return colors[TAIL];
    }

    public int level1() {
        return colors[LEVEL_1];
    }

    public int level2() {
        return colors[LEVEL_2];
    }

    public int levelOther() {
        return colors[LEVEL_OTHER];
    }

    /** The colour of a car of the level: level 1, level 2, or the third for any other level. */
    public int forLevel(int level) {
        return level == 1 ? level1() : level == 2 ? level2() : levelOther();
    }

    public int glass() {
        return colors[GLASS];
    }

    public int shadow() {
        return colors[SHADOW];
    }

    /** The vignette's colour at its outer edge. */
    public int vignette() {
        return colors[VIGNETTE];
    }
}
