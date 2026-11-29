// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Pure DrawnSceneHeartbeat emission policy (MAP-HMI-DRAWN-SCENE-HEARTBEAT).
// Emits HAR DriverUIService HeartbeatRequest payloads (source = SOURCE_INSTRUMENT_CLUSTER = 2)
// when SceneDrawingApplication commits drawn scene frames, enforcing minimum spacing and
// stopping cleanly on fault-injection disable or lifecycle pause so HAR's 2 s watchdog fires.
package org.de4sdv.hmidisplay.ivi;

public final class HeartbeatPolicy {

    /** DriverUIService.HeartbeatRequest.Source.SOURCE_INSTRUMENT_CLUSTER */
    public static final int SOURCE_INSTRUMENT_CLUSTER = 2;
    /** Default minimum interval between consecutive heartbeats to avoid flooding the gRPC proxy. */
    public static final long DEFAULT_MIN_INTERVAL_MS = 100L;
    /** HAR watchdog timeout in display_safety (reference/harry-app-core/src/heartbeat_watchdog.rs). */
    public static final long HAR_WATCHDOG_TIMEOUT_MS = 2000L;

    public static final class HeartbeatPayload {
        private final long uptimeMs;
        private final int source;
        private final long sceneCaptureTimeSimMs;
        private final long sequence;

        public HeartbeatPayload(long uptimeMs, int source, long sceneCaptureTimeSimMs, long sequence) {
            this.uptimeMs = uptimeMs;
            this.source = source;
            this.sceneCaptureTimeSimMs = sceneCaptureTimeSimMs;
            this.sequence = sequence;
        }

        public long uptimeMs() {
            return uptimeMs;
        }

        public int source() {
            return source;
        }

        public long sceneCaptureTimeSimMs() {
            return sceneCaptureTimeSimMs;
        }

        public long sequence() {
            return sequence;
        }
    }

    private final long minIntervalNs;
    private boolean enabled;
    private long lastSentMonoNs = Long.MIN_VALUE;
    private long sentCount = 0L;

    public HeartbeatPolicy(boolean enabled, long minIntervalMs) {
        if (minIntervalMs < 0L) {
            throw new IllegalArgumentException("minIntervalMs must be >= 0");
        }
        this.enabled = enabled;
        this.minIntervalNs = minIntervalMs * 1_000_000L;
    }

    public HeartbeatPolicy(boolean enabled) {
        this(enabled, DEFAULT_MIN_INTERVAL_MS);
    }

    public synchronized void setEnabled(boolean enabled) {
        this.enabled = enabled;
    }

    public synchronized boolean isEnabled() {
        return enabled;
    }

    /**
     * Decide whether a committed scene frame should emit a DrawnSceneHeartbeat to HAR.
     * Returns null when disabled or throttled below minIntervalNs.
     */
    public synchronized HeartbeatPayload onFrameCommitted(
            long sceneCaptureTimeSimMs, long sequence, long tCommitMonoNs) {
        if (!enabled) {
            return null;
        }
        if (sceneCaptureTimeSimMs < 0L || sequence < 1L) {
            return null;
        }
        if (lastSentMonoNs != Long.MIN_VALUE && (tCommitMonoNs - lastSentMonoNs) < minIntervalNs) {
            return null;
        }
        lastSentMonoNs = tCommitMonoNs;
        sentCount++;
        final long uptimeMs = Math.max(1L, sceneCaptureTimeSimMs);
        return new HeartbeatPayload(uptimeMs, SOURCE_INSTRUMENT_CLUSTER, sceneCaptureTimeSimMs, sequence);
    }

    public synchronized long sentCount() {
        return sentCount;
    }
}
