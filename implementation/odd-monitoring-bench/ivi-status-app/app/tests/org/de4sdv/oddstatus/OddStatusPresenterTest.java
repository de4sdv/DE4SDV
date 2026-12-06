package org.de4sdv.oddstatus;

public final class OddStatusPresenterTest {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError("FAIL: " + msg);
        }
    }

    public static void main(String[] args) {
        OddStatusPresenter p = new OddStatusPresenter();
        check("unknownFailClosed".equals(p.currentState().complianceStateLabel), "initial state must be fail-closed");
        check(!p.currentState().assistanceEligible, "initially not eligible");

        check(p.onNotification(OddStatusPresenter.STATE_IN_ODD, 1, 3100, 1), "accept seq 1");
        check("inODD".equals(p.currentState().complianceStateLabel), "state inODD");
        check(p.currentState().assistanceEligible, "eligible inODD");

        // Stale/duplicate sequence count rejected.
        check(!p.onNotification(OddStatusPresenter.STATE_OUT_OF_ODD, 9, 3200, 1), "reject duplicate seq");
        check("inODD".equals(p.currentState().complianceStateLabel), "state unchanged on duplicate seq");

        // Runtime exit cause displayed cleanly.
        check(p.onNotification(OddStatusPresenter.STATE_OUT_OF_ODD, 9, 5100, 2), "accept overspeed exit");
        check("outsideEgoSpeed".equals(p.currentState().causeLabel), "cause outsideEgoSpeed");
        check(!p.currentState().assistanceEligible, "not eligible outOfODD");
        check(p.currentState().driverBanner.contains("outsideEgoSpeed"), "banner names cause");

        // Post-exit recovery awaiting driver request.
        check(p.onNotification(OddStatusPresenter.STATE_IN_ODD, 12, 8200, 3), "accept awaitingDriverRequest");
        check(p.currentState().driverBanner.contains("driver request required"), "banner notes manual latch");

        // Malformed wire enum fails closed.
        check(!p.onNotification(99, 0, 9000, 4), "reject unknown state code");
        check("unknownFailClosed".equals(p.currentState().complianceStateLabel), "fail closed on invalid code");

        System.out.println("All GAP-ODD-002 ODDStatusPresentationApplication JVM tests passed!");
    }
}
