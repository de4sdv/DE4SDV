// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
package org.de4sdv.hmidisplay.ivi;

import org.junit.Assert;
import org.junit.Test;

public final class HeartbeatPolicyTest {

    @Test
    public void emitsInstrumentClusterHeartbeatOnCommittedFramesWithMinInterval() {
        final HeartbeatPolicy policy = new HeartbeatPolicy(true, 100L);
        final HeartbeatPolicy.HeartbeatPayload p1 = policy.onFrameCommitted(1250L, 1L, 10_000_000_000L);
        Assert.assertTrue(p1 != null);
        Assert.assertEquals(HeartbeatPolicy.SOURCE_INSTRUMENT_CLUSTER, p1.source());
        Assert.assertEquals(1250L, p1.uptimeMs());
        Assert.assertEquals(1250L, p1.sceneCaptureTimeSimMs());
        Assert.assertEquals(1L, p1.sequence());

        // 50 ms later -> throttled below 100 ms min interval
        Assert.assertTrue(policy.onFrameCommitted(1300L, 2L, 10_050_000_000L) == null);

        // 120 ms after p1 -> emitted
        final HeartbeatPolicy.HeartbeatPayload p2 = policy.onFrameCommitted(1370L, 3L, 10_120_000_000L);
        Assert.assertTrue(p2 != null);
        Assert.assertEquals(1370L, p2.uptimeMs());
        Assert.assertEquals(2L, policy.sentCount());
    }

    @Test
    public void suppressesHeartbeatsWhenDisabledForOutageFaultInjection() {
        final HeartbeatPolicy policy = new HeartbeatPolicy(true, 0L);
        Assert.assertTrue(policy.onFrameCommitted(500L, 1L, 1_000_000_000L) != null);
        policy.setEnabled(false);
        Assert.assertFalse(policy.isEnabled());
        Assert.assertTrue(policy.onFrameCommitted(600L, 2L, 2_000_000_000L) == null);
        Assert.assertEquals(1L, policy.sentCount());
    }

    @Test
    public void mapsZeroCaptureTimeToPositiveUptimeAndRejectsInvalidInputs() {
        final HeartbeatPolicy policy = new HeartbeatPolicy(true, 0L);
        final HeartbeatPolicy.HeartbeatPayload zero = policy.onFrameCommitted(0L, 1L, 1_000_000L);
        Assert.assertTrue(zero != null);
        Assert.assertEquals(1L, zero.uptimeMs());
        Assert.assertTrue(policy.onFrameCommitted(-1L, 2L, 2_000_000L) == null);
        Assert.assertTrue(policy.onFrameCommitted(100L, 0L, 3_000_000L) == null);
    }
}
