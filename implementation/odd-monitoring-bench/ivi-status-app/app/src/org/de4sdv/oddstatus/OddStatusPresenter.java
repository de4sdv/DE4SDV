package org.de4sdv.oddstatus;

/**
 * Pure presentation model for ODDStatusPresentationApplication (INC-ODD-001, GAP-ODD-002).
 *
 * Consumes de4sdv.odd.v1.MonitorStatusNotification (unit de4sdv-odd-monitor-status, SOME/IP 0x4df4)
 * strictly one-way and renders ODD availability, pre-activation inhibition reason, or runtime exit
 * handover status distinctly from independent AEBS collision warnings (0x4df1).
 */
public final class OddStatusPresenter {
    public static final int STATE_UNKNOWN_FAIL_CLOSED = 0;
    public static final int STATE_IN_ODD = 1;
    public static final int STATE_BOUNDARY_WARNING = 2;
    public static final int STATE_OUT_OF_ODD = 3;

    public static final String DATA_TUNNEL_TOPIC = "de4sdv.odd.v1.MonitorStatusNotification";
    public static final String DATA_TUNNEL_UNIT = "de4sdv-odd-monitor-status";

    public static final class DisplayState {
        public final String complianceStateLabel;
        public final String causeLabel;
        public final String driverBanner;
        public final long issueTimeSimMs;
        public final long sequenceCount;
        public final boolean assistanceEligible;

        public DisplayState(String complianceStateLabel, String causeLabel, String driverBanner,
                            long issueTimeSimMs, long sequenceCount, boolean assistanceEligible) {
            this.complianceStateLabel = complianceStateLabel;
            this.causeLabel = causeLabel;
            this.driverBanner = driverBanner;
            this.issueTimeSimMs = issueTimeSimMs;
            this.sequenceCount = sequenceCount;
            this.assistanceEligible = assistanceEligible;
        }
    }

    private long lastSequenceCount = 0;
    private DisplayState current = new DisplayState(
            "unknownFailClosed",
            "startupWarmup",
            "Highway assistance unavailable: monitor starting up",
            0,
            0,
            false);

    public boolean onNotification(int complianceState, int cause, long issueTimeSimMs, long sequenceCount) {
        if (sequenceCount <= 0 || sequenceCount <= lastSequenceCount) {
            return false;
        }
        String stateLabel = mapComplianceState(complianceState);
        String causeLabel = mapCause(cause);
        if (stateLabel == null || causeLabel == null) {
            // Fail closed on unknown wire codes.
            current = new DisplayState(
                    "unknownFailClosed",
                    "observationInvalid",
                    "Highway assistance unavailable: invalid monitor status",
                    issueTimeSimMs,
                    sequenceCount,
                    false);
            lastSequenceCount = sequenceCount;
            return false;
        }
        boolean eligible = (complianceState == STATE_IN_ODD || complianceState == STATE_BOUNDARY_WARNING);
        String banner = buildBanner(complianceState, causeLabel);
        current = new DisplayState(stateLabel, causeLabel, banner, issueTimeSimMs, sequenceCount, eligible);
        lastSequenceCount = sequenceCount;
        return true;
    }

    public DisplayState currentState() {
        return current;
    }

    public static String mapComplianceState(int code) {
        switch (code) {
            case STATE_UNKNOWN_FAIL_CLOSED: return "unknownFailClosed";
            case STATE_IN_ODD: return "inODD";
            case STATE_BOUNDARY_WARNING: return "boundaryWarning";
            case STATE_OUT_OF_ODD: return "outOfODD";
            default: return null;
        }
    }

    public static String mapCause(int code) {
        switch (code) {
            case 0: return "startupWarmup";
            case 1: return "nominalInsideEnvelope";
            case 2: return "approachingZoneBoundary";
            case 3: return "outsideRoadwayClass";
            case 4: return "outsideLaneMarkings";
            case 5: return "outsideAuthorizedZone";
            case 6: return "outsidePrecipitation";
            case 7: return "outsideVisibility";
            case 8: return "outsideIllumination";
            case 9: return "outsideEgoSpeed";
            case 10: return "observationInvalid";
            case 11: return "observationStale";
            case 12: return "awaitingDriverRequest";
            default: return null;
        }
    }

    private static String buildBanner(int complianceState, String causeLabel) {
        if (complianceState == STATE_IN_ODD) {
            if ("awaitingDriverRequest".equals(causeLabel)) {
                return "Highway envelope restored: driver request required to re-engage";
            }
            return "Highway assistance available inside declared ODD";
        }
        if (complianceState == STATE_BOUNDARY_WARNING) {
            return "Approaching highway corridor boundary (" + causeLabel + ")";
        }
        if (complianceState == STATE_OUT_OF_ODD) {
            return "Outside highway ODD (" + causeLabel + "): take control";
        }
        return "ODD observations unavailable (" + causeLabel + "): fail-closed";
    }
}
