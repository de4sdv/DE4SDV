// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The rounding of the label of the object that the system acts on. The numbers are those of REQ-HMI-002
// (hmi_display_needs_requirements.sysml, REQ-HMI-002 successCriteria): the distance of the scene rounded to the whole metre, and the
// speed of the closest object of the scene x 3.6, rounded to the whole km/h, with its sign. Halves round away from
// zero; a speed that rounds to zero reads "0 km/h", never "-0"; the signs are ASCII.
package org.de4sdv.hmidisplay.scene;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

public class ActedOnLabelTest {

    @Test
    public void theDistanceIsRoundedToTheWholeMetre() {
        // REQ-HMI-002: the distance of the scene rounded to the whole metre
        assertEquals("18 m", ActedOnLabel.distanceText(18.4));
        assertEquals("19 m", ActedOnLabel.distanceText(18.5));
        assertEquals("0 m", ActedOnLabel.distanceText(0.4));
    }

    @Test
    public void theSpeedIsTheClosestObjectsSpeedTimes3Point6WithItsSign() {
        // REQ-HMI-002: m/s x 3.6, rounded to the whole km/h, with its sign
        assertEquals("-9 km/h", ActedOnLabel.speedText(-2.6)); // -2.6 x 3.6 = -9.36
        assertEquals("+5 km/h", ActedOnLabel.speedText(1.3)); // 1.3 x 3.6 = 4.68
        assertEquals("+148 km/h", ActedOnLabel.speedText(41.0)); // 41.0 x 3.6 = 147.6
    }

    @Test
    public void aSpeedThatRoundsToZeroReadsZeroWithoutASign() {
        // REQ-HMI-002: -0.08 x 3.6 = -0.288 rounds to 0, written "0 km/h", never "-0 km/h"
        assertEquals("0 km/h", ActedOnLabel.speedText(-0.08));
        assertEquals("0 km/h", ActedOnLabel.speedText(0.08));
        assertEquals("0 km/h", ActedOnLabel.speedText(0.0));
    }

    @Test
    public void halvesOfAKilometrePerHourRoundAwayFromZero() {
        // REQ-HMI-002: -1.25 x 3.6 = -4.5 and 1.25 x 3.6 = 4.5, both exact in binary64
        assertEquals(-4.5, -1.25 * 3.6, 0.0);
        assertEquals("-5 km/h", ActedOnLabel.speedText(-1.25));
        assertEquals("+5 km/h", ActedOnLabel.speedText(1.25));
    }
}
