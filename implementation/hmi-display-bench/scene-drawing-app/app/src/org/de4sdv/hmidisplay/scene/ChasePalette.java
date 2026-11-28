// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The two palettes of the chase look, the start setting scenePalette: dark or light. Each gives one colour per
// role, as ARGB ints: the background's vertical gradient (its top and bottom colours, and the colour of each row),
// the lane points, the path band (translucent), one colour per level 1, level 2 and any other level with the
// darker colour of a block's upper band, the acted-on bar and label with the label's text colour, and the own
// vehicle's mark with its window. The look of the scene is out of the model's scope; the colours are the view's
// own and carry no meaning of a warning. The plan, road and strip looks draw in ScenePalette's colours.
package org.de4sdv.hmidisplay.scene;

public enum ChasePalette {
    DARK(0xFF14161A, 0xFF2A2E34, 0xFFA9B0BA, 0x593D8BFD,
            new int[] {0xFFE4E7EB, 0xFFF2A23A, 0xFF868D97}, new int[] {0xFFA9AFB8, 0xFFB87420, 0xFF5C626B},
            0xFF4AA3FF, 0xFFFFFFFF, 0xFFF4F6F8, 0xFF3A4048),
    LIGHT(0xFFF3F4F6, 0xFFCDD1D7, 0xFF4A525E, 0x4D1F6FE0,
            new int[] {0xFF3B4250, 0xFFD9800F, 0xFF6F7784}, new int[] {0xFF20252E, 0xFF9A5600, 0xFF4A515C},
            0xFF0A6FE8, 0xFFFFFFFF, 0xFF2E333A, 0xFF9BA2AC);

    private final int backgroundTop;
    private final int backgroundBottom;
    private final int lanePoint;
    private final int pathBand;
    private final int[] levels;
    private final int[] levelBands;
    private final int actedOn;
    private final int labelText;
    private final int ownVehicle;
    private final int ownVehicleAccent;

    ChasePalette(int backgroundTop, int backgroundBottom, int lanePoint, int pathBand, int[] levels,
            int[] levelBands, int actedOn, int labelText, int ownVehicle, int ownVehicleAccent) {
        this.backgroundTop = backgroundTop;
        this.backgroundBottom = backgroundBottom;
        this.lanePoint = lanePoint;
        this.pathBand = pathBand;
        this.levels = levels.clone();
        this.levelBands = levelBands.clone();
        this.actedOn = actedOn;
        this.labelText = labelText;
        this.ownVehicle = ownVehicle;
        this.ownVehicleAccent = ownVehicleAccent;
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

    public int backgroundTop() {
        return backgroundTop;
    }

    public int backgroundBottom() {
        return backgroundBottom;
    }

    /**
     * The background's colour at a row of an area heightPx high: per channel, the top colour plus the difference to
     * the bottom colour times (row + 0.5) / heightPx, rounded by Math.round.
     */
    public int backgroundAt(int row, int heightPx) {
        if (heightPx <= 0 || row < 0 || row >= heightPx) {
            throw new IllegalArgumentException("row " + row + " lies outside an area of " + heightPx + " rows");
        }
        final double share = (row + 0.5) / heightPx;
        int color = 0xFF000000;
        for (int shift = 0; shift <= 16; shift += 8) {
            final int top = (backgroundTop >>> shift) & 0xFF;
            final int bottom = (backgroundBottom >>> shift) & 0xFF;
            color |= ((int) (top + Math.round((bottom - top) * share))) << shift;
        }
        return color;
    }

    public int lanePoint() {
        return lanePoint;
    }

    public int pathBand() {
        return pathBand;
    }

    public int level1() {
        return levels[0];
    }

    public int level2() {
        return levels[1];
    }

    public int levelOther() {
        return levels[2];
    }

    public int forLevel(int level) {
        return levels[index(level)];
    }

    /** The darker colour of the upper band of a block of the level. */
    public int levelBand(int level) {
        return levelBands[index(level)];
    }

    private static int index(int level) {
        return level == 1 ? 0 : level == 2 ? 1 : 2;
    }

    public int actedOn() {
        return actedOn;
    }

    public int labelText() {
        return labelText;
    }

    public int ownVehicle() {
        return ownVehicle;
    }

    /** The colour of the own vehicle mark's window. */
    public int ownVehicleAccent() {
        return ownVehicleAccent;
    }

    // Skeleton of the chase2 roles (the tests compile against them; the colours are not yet render.js's).
    public int skyTop() {
        return backgroundTop;
    }

    public int horizon() {
        return 0;
    }

    public int groundMid() {
        return 0;
    }

    public int groundNear() {
        return backgroundBottom;
    }

    public int fog() {
        return 0;
    }

    public int road() {
        return 0;
    }

    public int roadEdge() {
        return 0;
    }

    public int grid() {
        return 0;
    }

    public int center() {
        return 0;
    }

    public int path() {
        return pathBand;
    }

    public int pathEdge() {
        return 0;
    }

    public double pathAlpha() {
        return 0.0;
    }

    public int accent() {
        return actedOn;
    }

    public int pillText() {
        return labelText;
    }

    public int ego() {
        return ownVehicle;
    }

    public int egoGlass() {
        return ownVehicleAccent;
    }

    public int tail() {
        return 0;
    }

    public int glass() {
        return 0;
    }

    public int shadow() {
        return 0;
    }

    public int vignette() {
        return 0;
    }
}
