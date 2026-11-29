// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Sends DrawnSceneHeartbeat frames to HAR via DriverUIService.Heartbeat gRPC
// (com.google.displaysafety.harry.DriverUIServiceGrpc, default target 192.168.98.5:7000).
// Runs all network I/O on one single-threaded executor so MainActivity's frame commits never block.
package org.de4sdv.hmidisplay.ivi;

import android.util.Log;

import com.google.displaysafety.harry.DriverUIServiceGrpc;
import com.google.displaysafety.harry.HeartbeatRequest;
import com.google.displaysafety.harry.HeartbeatResponse;

import io.grpc.ManagedChannel;
import io.grpc.okhttp.OkHttpChannelBuilder;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

public final class HarHeartbeatSender {

    public static final String DEFAULT_TARGET = "192.168.98.5:7000";
    private static final long RPC_DEADLINE_MS = 1000L;

    public interface Listener {
        void onHeartbeatResult(long sequence, long sceneCaptureTimeSimMs, boolean ok, String detail);
    }

    private final String host;
    private final int port;
    private final HeartbeatPolicy policy;
    private final Listener listener;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private ManagedChannel channel;
    private DriverUIServiceGrpc.DriverUIServiceBlockingStub stub;
    private volatile boolean stopped;

    public HarHeartbeatSender(String target, boolean enabled, Listener listener) {
        final String effective = (target == null || target.trim().isEmpty()) ? DEFAULT_TARGET : target.trim();
        final int sep = effective.lastIndexOf(':');
        if (sep <= 0 || sep == effective.length() - 1) {
            throw new IllegalArgumentException("harHeartbeatTarget must be host:port, got " + effective);
        }
        this.host = effective.substring(0, sep);
        this.port = Integer.parseInt(effective.substring(sep + 1));
        this.policy = new HeartbeatPolicy(enabled);
        this.listener = listener;
    }

    public String target() {
        return host + ":" + port;
    }

    public void setEnabled(boolean enabled) {
        policy.setEnabled(enabled);
    }

    public boolean isEnabled() {
        return policy.isEnabled();
    }

    public void start() {
        if (stopped) {
            return;
        }
        executor.execute(() -> {
            channel = OkHttpChannelBuilder.forAddress(host, port).usePlaintext().build();
            stub = DriverUIServiceGrpc.newBlockingStub(channel);
            Log.i(FrameCommitRecord.TAG, "HAR heartbeat channel opened to " + target());
        });
    }

    public void onFrameCommitted(long sceneCaptureTimeSimMs, long sequence, long tCommitMonoNs) {
        if (stopped) {
            return;
        }
        final HeartbeatPolicy.HeartbeatPayload payload =
                policy.onFrameCommitted(sceneCaptureTimeSimMs, sequence, tCommitMonoNs);
        if (payload == null) {
            return;
        }
        executor.execute(() -> sendNow(payload));
    }

    private void sendNow(HeartbeatPolicy.HeartbeatPayload payload) {
        if (stopped || stub == null) {
            return;
        }
        try {
            final HeartbeatRequest request = HeartbeatRequest.newBuilder()
                    .setUptime(payload.uptimeMs())
                    .setSource(HeartbeatRequest.Source.SOURCE_INSTRUMENT_CLUSTER)
                    .build();
            final HeartbeatResponse response =
                    stub.withDeadlineAfter(RPC_DEADLINE_MS, TimeUnit.MILLISECONDS).heartbeat(request);
            final boolean ok = response != null
                    && response.getStatus() == HeartbeatResponse.Status.STATUS_OK;
            if (listener != null) {
                listener.onHeartbeatResult(
                        payload.sequence(),
                        payload.sceneCaptureTimeSimMs(),
                        ok,
                        ok ? "STATUS_OK" : String.valueOf(response));
            }
        } catch (RuntimeException error) {
            Log.w(FrameCommitRecord.TAG, "HAR heartbeat RPC failed: " + error.getMessage());
            if (listener != null) {
                listener.onHeartbeatResult(
                        payload.sequence(),
                        payload.sceneCaptureTimeSimMs(),
                        false,
                        error.getClass().getSimpleName() + ": " + error.getMessage());
            }
        }
    }

    public void stop() {
        stopped = true;
        policy.setEnabled(false);
        executor.execute(() -> {
            if (channel != null) {
                channel.shutdownNow();
            }
        });
        executor.shutdown();
    }
}
