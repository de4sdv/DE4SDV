// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The text of the label of the object that the system acts on (REQ-HMI-002): its distance to the whole
// metre and the speed of the closest object to the whole km/h, with its sign. Both round half away from zero
// on the exact binary value (BigDecimal of the double), so no float detour moves a value across a half.
package org.de4sdv.hmidisplay.scene;

import java.math.BigDecimal;
import java.math.RoundingMode;

public final class ActedOnLabel {

    private ActedOnLabel() {}

    public static String distanceText(double metres) {
        return wholeHalfAwayFromZero(metres) + " m";
    }

    public static String speedText(double metresPerSecond) {
        final double kilometresPerHour = metresPerSecond * 3.6;
        final long whole = wholeHalfAwayFromZero(kilometresPerHour);
        if (whole == 0) {
            return "0 km/h";
        }
        return (whole > 0 ? "+" : "-") + Math.abs(whole) + " km/h";
    }

    private static long wholeHalfAwayFromZero(double value) {
        return new BigDecimal(value).setScale(0, RoundingMode.HALF_UP).longValueExact();
    }
}
