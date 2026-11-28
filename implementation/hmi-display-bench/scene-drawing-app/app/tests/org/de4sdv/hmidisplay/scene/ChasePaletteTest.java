// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The start setting scenePalette of the chase look: dark or light, verbatim; any other value is refused, so a start
// with a mistyped setting never draws in a palette that nobody chose. Each palette's colour per role, as the lead's
// chase2 mockups give them (render.js, its two pal objects): an rgb triple is opaque, an rgba colour's alpha is
// round(alpha x 255).
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.util.HashSet;
import java.util.Set;
import org.junit.Test;

public class ChasePaletteTest {

    private static String hex(int color) {
        return String.format("%08X", color);
    }

    @Test
    public void theTwoSettingsReadVerbatim() {
        assertEquals(ChasePalette.DARK, ChasePalette.fromSetting("dark"));
        assertEquals(ChasePalette.LIGHT, ChasePalette.fromSetting("light"));
        assertEquals("dark", ChasePalette.DARK.setting());
        assertEquals("light", ChasePalette.LIGHT.setting());
    }

    @Test
    public void theDefaultPaletteIsDark() {
        assertEquals(ChasePalette.DARK, ChasePalette.DEFAULT);
        assertEquals("dark", ChasePalette.DEFAULT.setting());
    }

    @Test
    public void anyOtherSettingIsRefused() {
        final String[] bad = {"Dark", "DARK", " dark", "dark ", "", "grey", "night", "light-grey", null};
        for (String value : bad) {
            try {
                final ChasePalette read = ChasePalette.fromSetting(value);
                fail("expected a refusal of " + (value == null ? "null" : "\"" + value + "\"") + ", read " + read);
            } catch (IllegalArgumentException expected) {
                assertTrue(expected.getMessage(), expected.getMessage().contains("scenePalette"));
            }
        }
    }

    @Test
    public void theDarkPaletteGivesRenderJsColourPerRole() {
        final ChasePalette p = ChasePalette.DARK;
        assertEquals("sky top hex 05070b", "FF05070B", hex(p.skyTop()));
        assertEquals("horizon hex 18202b", "FF18202B", hex(p.horizon()));
        assertEquals("ground stop at 0.35: mix(fog, [10,13,18], 0.6), truncated", "FF0F141C", hex(p.groundMid()));
        assertEquals("ground near hex 0a0d12", "FF0A0D12", hex(p.groundNear()));
        assertEquals("fog [24,32,43]", "FF18202B", hex(p.fog()));
        assertEquals("road [33,40,50]", "FF212832", hex(p.road()));
        assertEquals("road edge [92,104,122]", "FF5C687A", hex(p.roadEdge()));
        assertEquals("grid [40,50,64]", "FF283240", hex(p.grid()));
        assertEquals("center [120,132,150]", "FF788496", hex(p.center()));
        assertEquals("path [56,140,255]", "FF388CFF", hex(p.path()));
        assertEquals("path edge [120,180,255]", "FF78B4FF", hex(p.pathEdge()));
        assertEquals("accent hex 3b8bff", "FF3B8BFF", hex(p.accent()));
        assertEquals("pill text hex ffffff", "FFFFFFFF", hex(p.pillText()));
        assertEquals("own car [236,239,244]", "FFECEFF4", hex(p.ego()));
        assertEquals("own car's glass [22,28,38]", "FF161C26", hex(p.egoGlass()));
        assertEquals("light bar hex ff3b3b", "FFFF3B3B", hex(p.tail()));
        assertEquals("level 1 [200,206,215]", "FFC8CED7", hex(p.level1()));
        assertEquals("level 2 [236,164,58]", "FFECA43A", hex(p.level2()));
        assertEquals("other levels [118,128,144]", "FF768090", hex(p.levelOther()));
        assertEquals("glass [18,24,33]", "FF121821", hex(p.glass()));
        assertEquals("shadow rgba(0,0,0,0.55)", "8C000000", hex(p.shadow()));
        assertEquals("vignette rgba(0,0,0,0.45)", "73000000", hex(p.vignette()));
    }

    @Test
    public void theLightPaletteGivesRenderJsColourPerRole() {
        final ChasePalette p = ChasePalette.LIGHT;
        assertEquals("sky top hex f4f6f9", "FFF4F6F9", hex(p.skyTop()));
        assertEquals("horizon hex dfe4ea", "FFDFE4EA", hex(p.horizon()));
        assertEquals("ground stop at 0.35: mix(fog, [211,217,224], 0.6), truncated", "FFD7DDE4", hex(p.groundMid()));
        assertEquals("ground near hex d3d9e0", "FFD3D9E0", hex(p.groundNear()));
        assertEquals("fog [223,228,234]", "FFDFE4EA", hex(p.fog()));
        assertEquals("road [196,203,212]", "FFC4CBD4", hex(p.road()));
        assertEquals("road edge [150,160,174]", "FF96A0AE", hex(p.roadEdge()));
        assertEquals("grid [190,197,206]", "FFBEC5CE", hex(p.grid()));
        assertEquals("center [128,138,152]", "FF808A98", hex(p.center()));
        assertEquals("path [36,112,240]", "FF2470F0", hex(p.path()));
        assertEquals("path edge [36,112,240]", "FF2470F0", hex(p.pathEdge()));
        assertEquals("accent hex 1f6fe5", "FF1F6FE5", hex(p.accent()));
        assertEquals("pill text hex ffffff", "FFFFFFFF", hex(p.pillText()));
        assertEquals("own car [255,255,255]", "FFFFFFFF", hex(p.ego()));
        assertEquals("own car's glass [48,58,72]", "FF303A48", hex(p.egoGlass()));
        assertEquals("light bar hex e5383b", "FFE5383B", hex(p.tail()));
        assertEquals("level 1 [118,128,142]", "FF76808E", hex(p.level1()));
        assertEquals("level 2 [226,140,30]", "FFE28C1E", hex(p.level2()));
        assertEquals("other levels [170,178,190]", "FFAAB2BE", hex(p.levelOther()));
        assertEquals("glass [60,70,84]", "FF3C4654", hex(p.glass()));
        assertEquals("shadow rgba(40,50,64,0.35)", "59283240", hex(p.shadow()));
        assertEquals("vignette rgba(60,70,85,0.12)", "1F3C4655", hex(p.vignette()));
    }

    @Test
    public void eachLevelHasItsRoleColourAndEveryOtherLevelTheThird() {
        for (ChasePalette p : ChasePalette.values()) {
            assertEquals(p + " level 1", p.level1(), p.forLevel(1));
            assertEquals(p + " level 2", p.level2(), p.forLevel(2));
            for (int level : new int[] {0, 3, 4, -1, 7, Integer.MAX_VALUE}) {
                assertEquals(p + " level " + level, p.levelOther(), p.forLevel(level));
            }
            final Set<Integer> levels = new HashSet<>();
            levels.add(p.level1());
            levels.add(p.level2());
            levels.add(p.levelOther());
            assertEquals(p + ": three different level colours", 3, levels.size());
            assertTrue(p + ": no level in the accent colour", !levels.contains(p.accent()));
        }
    }

    @Test
    public void theTwoPalettesDifferInEveryBackgroundRole() {
        final ChasePalette d = ChasePalette.DARK;
        final ChasePalette l = ChasePalette.LIGHT;
        assertTrue("sky", d.skyTop() != l.skyTop());
        assertTrue("horizon", d.horizon() != l.horizon());
        assertTrue("ground", d.groundNear() != l.groundNear());
        assertTrue("accent", d.accent() != l.accent());
    }
}
