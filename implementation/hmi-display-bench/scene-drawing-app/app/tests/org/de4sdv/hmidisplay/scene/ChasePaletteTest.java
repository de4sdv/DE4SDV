// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The start setting scenePalette of the chase look: dark or light, verbatim; any other value is refused, so a start
// with a mistyped setting never draws in a palette that nobody chose. Each palette's colour per role.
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
    public void theDarkPaletteGivesItsColourPerRole() {
        final ChasePalette p = ChasePalette.DARK;
        assertEquals("background top", "FF14161A", hex(p.backgroundTop()));
        assertEquals("background bottom", "FF2A2E34", hex(p.backgroundBottom()));
        assertEquals("lane points", "FFA9B0BA", hex(p.lanePoint()));
        assertEquals("path band, 35 % opaque", "593D8BFD", hex(p.pathBand()));
        assertEquals("level 1", "FFE4E7EB", hex(p.level1()));
        assertEquals("level 2", "FFF2A23A", hex(p.level2()));
        assertEquals("other levels", "FF868D97", hex(p.levelOther()));
        assertEquals("level 1 upper band", "FFA9AFB8", hex(p.levelBand(1)));
        assertEquals("level 2 upper band", "FFB87420", hex(p.levelBand(2)));
        assertEquals("other levels' upper band", "FF5C626B", hex(p.levelBand(3)));
        assertEquals("acted-on bar and label", "FF4AA3FF", hex(p.actedOn()));
        assertEquals("label text", "FFFFFFFF", hex(p.labelText()));
        assertEquals("own vehicle", "FFF4F6F8", hex(p.ownVehicle()));
        assertEquals("own vehicle's window", "FF3A4048", hex(p.ownVehicleAccent()));
    }

    @Test
    public void theLightPaletteGivesItsColourPerRole() {
        final ChasePalette p = ChasePalette.LIGHT;
        assertEquals("background top", "FFF3F4F6", hex(p.backgroundTop()));
        assertEquals("background bottom", "FFCDD1D7", hex(p.backgroundBottom()));
        assertEquals("lane points, dark enough to show on the band", "FF4A525E", hex(p.lanePoint()));
        assertEquals("path band, 30 % opaque", "4D1F6FE0", hex(p.pathBand()));
        assertEquals("level 1", "FF3B4250", hex(p.level1()));
        assertEquals("level 2", "FFD9800F", hex(p.level2()));
        assertEquals("other levels", "FF6F7784", hex(p.levelOther()));
        assertEquals("level 1 upper band", "FF20252E", hex(p.levelBand(1)));
        assertEquals("level 2 upper band", "FF9A5600", hex(p.levelBand(2)));
        assertEquals("other levels' upper band", "FF4A515C", hex(p.levelBand(3)));
        assertEquals("acted-on bar and label", "FF0A6FE8", hex(p.actedOn()));
        assertEquals("label text", "FFFFFFFF", hex(p.labelText()));
        assertEquals("own vehicle", "FF2E333A", hex(p.ownVehicle()));
        assertEquals("own vehicle's window", "FF9BA2AC", hex(p.ownVehicleAccent()));
    }

    @Test
    public void eachLevelHasItsColourAndTheActedOnColourIsNoOtherRolesColour() {
        for (ChasePalette p : ChasePalette.values()) {
            assertEquals(p + " level 1", hex(p.level1()), hex(p.forLevel(1)));
            assertEquals(p + " level 2", hex(p.level2()), hex(p.forLevel(2)));
            for (int level : new int[] {0, 3, 7, -1}) {
                assertEquals(p + " level " + level, hex(p.levelOther()), hex(p.forLevel(level)));
                assertEquals(p + " band of level " + level, hex(p.levelBand(3)), hex(p.levelBand(level)));
            }
            final int[] opaque = {p.backgroundTop(), p.backgroundBottom(), p.lanePoint(), p.level1(), p.level2(),
                p.levelOther(), p.actedOn(), p.ownVehicle()};
            final Set<Integer> distinct = new HashSet<>();
            for (int color : opaque) {
                assertEquals(p + " opaque " + hex(color), 0xFF, color >>> 24);
                distinct.add(color);
            }
            assertEquals(p + ": the roles' colours are distinct", opaque.length, distinct.size());
            final int alpha = p.pathBand() >>> 24;
            assertTrue(p + ": the path band is translucent, 30 % to 40 %", alpha >= 0x4C && alpha <= 0x66);
        }
    }

    @Test
    public void theBackgroundRunsFromItsTopColourToItsBottomColour() {
        // Row 360 of 720: share 360.5 / 720; dark 14 + round(22 x 0.5007) = 1F, 16 + 12 = 22, 1A + 13 = 27; light
        // F3 + round(-38 x 0.5007) = E0, F4 + round(-17.52) = E2, F6 + round(-15.52) = E6.
        final String[][] expected = {{"FF14161A", "FF1F2227", "FF2A2E34"}, {"FFF3F4F6", "FFE0E2E6", "FFCDD1D7"}};
        final ChasePalette[] palettes = {ChasePalette.DARK, ChasePalette.LIGHT};
        for (int i = 0; i < 2; i++) {
            final ChasePalette p = palettes[i];
            assertEquals(p + " row 0", expected[i][0], hex(p.backgroundAt(0, 720)));
            assertEquals(p + " row 2", expected[i][0], hex(p.backgroundAt(2, 720)));
            assertEquals(p + " row 360", expected[i][1], hex(p.backgroundAt(360, 720)));
            assertEquals(p + " row 717", expected[i][2], hex(p.backgroundAt(717, 720)));
            assertEquals(p + " row 719", expected[i][2], hex(p.backgroundAt(719, 720)));
            assertEquals(p + " row 479 of 480", expected[i][2], hex(p.backgroundAt(479, 480)));
            for (int row : new int[] {-1, 720}) {
                try {
                    p.backgroundAt(row, 720);
                    fail("row " + row + " of 720 was read");
                } catch (IllegalArgumentException expectedRefusal) {
                    // refused
                }
            }
        }
    }
}
