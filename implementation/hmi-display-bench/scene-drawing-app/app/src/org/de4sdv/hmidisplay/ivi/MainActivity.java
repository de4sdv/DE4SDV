// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// SceneDrawingApplication (DE4SDV INC-HMI-001) on the AAOS IVI VM.
// Subscribes to de4sdv.hmi.v1.DisplaySceneMessage via SDV Gateway, draws the scene onto
// SceneView (default: chase look, dark palette), records each receipt and frame commit as JSONL,
// and emits DrawnSceneHeartbeat RPCs to HAR's DriverUIService proxy.
package org.de4sdv.hmidisplay.ivi;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;
import android.util.Log;
import android.view.WindowManager;

import org.de4sdv.hmidisplay.scene.ChasePalette;
import org.de4sdv.hmidisplay.scene.SceneLook;
import org.de4sdv.hmidisplay.scene.SceneView;

import java.io.File;
import java.io.IOException;
import java.util.List;

public final class MainActivity extends Activity
        implements SceneGatewaySubscriber.Sink, HarHeartbeatSender.Listener {

    public static final String EXTRA_SCENE_LOOK = "sceneLook";
    public static final String EXTRA_SCENE_PALETTE = "scenePalette";
    public static final String EXTRA_HAR_HEARTBEAT_TARGET = "harHeartbeatTarget";
    public static final String EXTRA_HEARTBEAT_ENABLED = "heartbeatEnabled";

    private static final String DEFAULT_LOOK = "chase";
    private static final String DEFAULT_PALETTE = "dark";
    private static final long STATUS_PERIOD_MS = 1000L;
    private static final long STATUS_LOG_EVERY = 5L;

    private final Handler main = new Handler(Looper.getMainLooper());
    private final SceneMessageMapper mapper = new SceneMessageMapper();

    private SceneView view;
    private SceneGatewaySubscriber subscriber;
    private HarHeartbeatSender heartbeatSender;
    private volatile FrameRecordWriter record;

    private String lookSetting = DEFAULT_LOOK;
    private String paletteSetting = DEFAULT_PALETTE;
    private volatile long receipts;
    private volatile long committed;
    private volatile String link = SceneGatewaySubscriber.LINK_WAITING;
    private long statusTicks;

    private final Runnable statusTick = new Runnable() {
        @Override
        public void run() {
            if (++statusTicks % STATUS_LOG_EVERY == 0L) {
                record("status",
                        "link", link,
                        "receipts", receipts,
                        "accepted", mapper.acceptedCount(),
                        "refused", mapper.refusedCount(),
                        "committed", committed);
            }
            main.postDelayed(this, STATUS_PERIOD_MS);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        final Intent intent = getIntent();
        final String requestedLook = intent != null ? intent.getStringExtra(EXTRA_SCENE_LOOK) : null;
        final String requestedPalette = intent != null ? intent.getStringExtra(EXTRA_SCENE_PALETTE) : null;
        final String heartbeatTarget = intent != null ? intent.getStringExtra(EXTRA_HAR_HEARTBEAT_TARGET) : null;
        final boolean heartbeatEnabled = intent == null || intent.getBooleanExtra(EXTRA_HEARTBEAT_ENABLED, true);

        lookSetting = (requestedLook == null || requestedLook.isEmpty()) ? DEFAULT_LOOK : requestedLook;
        paletteSetting = (requestedPalette == null || requestedPalette.isEmpty()) ? DEFAULT_PALETTE : requestedPalette;

        final SceneLook look = SceneLook.fromSetting(lookSetting);
        final ChasePalette palette = look == SceneLook.CHASE ? ChasePalette.fromSetting(paletteSetting) : null;

        view = new SceneView(this, look, palette);
        setContentView(view);

        try {
            final File file = new File(getFilesDir(), FrameCommitRecord.FILE);
            record = new FrameRecordWriter(file,
                    (what, err) -> Log.e(FrameCommitRecord.TAG, "record " + what + " failed", err));
            Log.i(FrameCommitRecord.TAG, "record file " + file.getAbsolutePath());
        } catch (IOException error) {
            Log.e(FrameCommitRecord.TAG, "cannot open record file", error);
        }

        heartbeatSender = new HarHeartbeatSender(heartbeatTarget, heartbeatEnabled, this);
        record("lifecycle",
                "phase", "start",
                "pid", Process.myPid(),
                "subject", SceneGatewaySubscriber.SUBJECT_PACKAGE + "." + SceneGatewaySubscriber.SUBJECT_BUNDLE,
                "message", SceneGatewaySubscriber.MESSAGE_NAME,
                "unit", SceneGatewaySubscriber.UNIT,
                "sceneLook", lookSetting,
                "scenePalette", palette != null ? paletteSetting : "none",
                "harHeartbeatTarget", heartbeatSender.target(),
                "heartbeatEnabled", heartbeatEnabled);

        heartbeatSender.start();
        subscriber = new SceneGatewaySubscriber(this);
        subscriber.start();
        main.post(statusTick);
    }

    @Override
    protected void onDestroy() {
        record("lifecycle",
                "phase", "stop",
                "receipts", receipts,
                "accepted", mapper.acceptedCount(),
                "refused", mapper.refusedCount(),
                "committed", committed);
        if (subscriber != null) {
            subscriber.stop();
        }
        if (heartbeatSender != null) {
            heartbeatSender.stop();
        }
        main.removeCallbacksAndMessages(null);
        final FrameRecordWriter writer = record;
        record = null;
        if (writer != null) {
            writer.close();
        }
        super.onDestroy();
    }

    @Override
    public void onSceneMessage(
            int schemaVersion,
            long sequence,
            long captureTimeSimMs,
            List<Float> laneAheadM,
            List<Float> laneLeftM,
            List<Float> pathAheadM,
            List<Float> pathLeftM,
            List<Float> objectAheadM,
            List<Float> objectLeftM,
            List<Integer> objectLevel,
            int hasActedOn,
            float actedOnDistanceM,
            float actedOnSpeedMps,
            long tReceiptMonoNs,
            long tReceiptRealNs) {
        receipts++;
        final SceneMessageMapper.Outcome outcome = mapper.accept(
                schemaVersion, sequence, captureTimeSimMs,
                laneAheadM, laneLeftM, pathAheadM, pathLeftM,
                objectAheadM, objectLeftM, objectLevel,
                hasActedOn, actedOnDistanceM, actedOnSpeedMps);
        if (!outcome.accepted()) {
            recordAt(tReceiptMonoNs, tReceiptRealNs, "refused",
                    "sequence", sequence,
                    "scene_capture_ms", captureTimeSimMs,
                    "reason", outcome.refusalReason());
            return;
        }
        recordAt(tReceiptMonoNs, tReceiptRealNs, "scene_received",
                "sequence", sequence,
                "scene_capture_ms", captureTimeSimMs,
                "has_acted_on", outcome.scene().hasActedOnObject(),
                "objects", outcome.scene().sceneObjects().size());

        main.postAtFrontOfQueue(() -> {
            if (view == null) {
                return;
            }
            view.showScene(outcome.scene());
            view.getViewTreeObserver().registerFrameCommitCallback(() -> {
                final long tCommitMonoNs = System.nanoTime();
                final long tCommitRealNs = System.currentTimeMillis() * 1_000_000L;
                committed++;
                recordAt(tCommitMonoNs, tCommitRealNs, "frame_committed",
                        "sequence", sequence,
                        "scene_capture_ms", captureTimeSimMs,
                        "t_receipt_mono_ns", tReceiptMonoNs,
                        "look", lookSetting,
                        "palette", paletteSetting);
                if (heartbeatSender != null) {
                    heartbeatSender.onFrameCommitted(captureTimeSimMs, sequence, tCommitMonoNs);
                }
            });
        });
    }

    @Override
    public void onError(String reason, long tMonoNs, long tRealNs) {
        recordAt(tMonoNs, tRealNs, "error", "reason", reason);
    }

    @Override
    public void onDataLoss(String reason, long tMonoNs, long tRealNs) {
        recordAt(tMonoNs, tRealNs, "drop", "reason", reason);
    }

    @Override
    public void onLink(String state, String detail) {
        link = state;
        record("lifecycle", "phase", "link", "state", state, "detail", detail);
    }

    @Override
    public void onHeartbeatResult(long sequence, long sceneCaptureTimeSimMs, boolean ok, String detail) {
        record("heartbeat",
                "sequence", sequence,
                "scene_capture_ms", sceneCaptureTimeSimMs,
                "ok", ok,
                "detail", detail);
    }

    private void record(String kind, Object... kv) {
        recordAt(System.nanoTime(), System.currentTimeMillis() * 1_000_000L, kind, kv);
    }

    private void recordAt(long tMonoNs, long tRealNs, String kind, Object... kv) {
        final String line = FrameCommitRecord.line(kind, tMonoNs, tRealNs, kv);
        Log.i(FrameCommitRecord.TAG, line);
        final FrameRecordWriter writer = record;
        if (writer != null) {
            writer.writeLine(line);
        }
    }
}
