// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// SDV Gateway subscriber for SceneDrawingApplication (MAP-HMI-SCENE).
// Subscribes by name to `de4sdv-hmi-display-scene` published by SDV Core's SOME/IP broker
// (`com.android.sdv.someip` / `SomeIpBroker`) and forwards parsed `de4sdv.hmi.v1.DisplaySceneMessage`
// payloads onto MainActivity's Sink.
package org.de4sdv.hmidisplay.ivi;

import android.util.Log;

import com.google.protobuf.Parser;

import de4sdv.hmi.v1.De4SdvHmiDisplayScene.DisplaySceneMessage;

import google.sdv.gateway.client.SdvGatewayClient;
import google.sdv.gateway.client.SdvGatewayRuntimeException;
import google.sdv.gateway.client.SdvGatewayStatusCode;
import google.sdv.gateway.client.ServiceUnitChangeEventType;
import google.sdv.gateway.client.ServiceUnitDefinition;
import google.sdv.gateway.client.Subscription;
import google.sdv.gateway.client.SubscriptionNotificationType;
import google.sdv.gateway.client.UnitNameDiscoveryArgs;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.Executors;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

final class SceneGatewaySubscriber {

    private static final String TAG = FrameCommitRecord.TAG;

    static final String SUBJECT_PACKAGE = "org.de4sdv.hmidisplay";
    static final String SUBJECT_BUNDLE = "SceneDrawingApplication";
    static final String MESSAGE_NAME = "de4sdv.hmi.v1.DisplaySceneMessage";
    static final String PUBLISHER_VM = "";
    static final String PUBLISHER_PACKAGE = "com.android.sdv.someip";
    static final String PUBLISHER_BUNDLE = "SomeIpBroker";
    static final String UNIT = "de4sdv-hmi-display-scene";

    static final String LINK_WAITING = "WAITING";
    static final String LINK_SUBSCRIBED = "SUBSCRIBED";
    static final String LINK_UNAVAILABLE = "UNAVAILABLE";

    static final long RETRY_DELAY_MS = 5000L;
    static final long POLL_PERIOD_MS = 10L;
    private static final int READ_BATCH = 16;
    private static final int MAX_BATCHES_PER_DRAIN = 8;

    private static final Parser<DisplaySceneMessage> PARSER = DisplaySceneMessage.parser();
    private static final Pattern BUNDLE_NAME = Pattern.compile("[A-Z][A-Za-z0-9]*");
    private static final Pattern UNIT_NAME = Pattern.compile("[a-z][a-z0-9-]*");

    interface Sink {
        void onSceneMessage(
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
                long tReceiptRealNs);

        void onError(String reason, long tMonoNs, long tRealNs);

        void onDataLoss(String reason, long tMonoNs, long tRealNs);

        void onLink(String state, String detail);
    }

    private final ScheduledExecutorService executor = Executors.newSingleThreadScheduledExecutor();
    private final Sink sink;

    private SdvGatewayClient client;
    private boolean clientInitCalled;
    private AutoCloseable discovery;
    private Subscription subscription;
    private ServiceUnitDefinition publisher;
    private boolean polling;
    private volatile boolean running;

    SceneGatewaySubscriber(Sink sink) {
        this.sink = sink;
    }

    void start() {
        if (running) {
            return;
        }
        running = true;
        executor.execute(this::connect);
    }

    void stop() {
        running = false;
        executor.execute(this::closeAll);
        executor.shutdown();
    }

    private void post(Runnable task) {
        try {
            executor.execute(task);
        } catch (RejectedExecutionException ignored) {
            // stop() already ran.
        }
    }

    private void later(Runnable task) {
        if (!running) {
            return;
        }
        try {
            executor.schedule(task, RETRY_DELAY_MS, TimeUnit.MILLISECONDS);
        } catch (RejectedExecutionException ignored) {
            // stop() already ran.
        }
    }

    static String describe(Throwable error) {
        if (error instanceof SdvGatewayRuntimeException) {
            return error.getMessage();
        }
        return error.getClass().getSimpleName() + ": " + error.getMessage();
    }

    static String namingProblem() {
        if (!BUNDLE_NAME.matcher(SUBJECT_BUNDLE).matches()) {
            return "subject bundle must start [A-Z]: " + SUBJECT_BUNDLE;
        }
        if (!BUNDLE_NAME.matcher(PUBLISHER_BUNDLE).matches()) {
            return "publisher bundle must start [A-Z]: " + PUBLISHER_BUNDLE;
        }
        if (!UNIT_NAME.matcher(UNIT).matches()) {
            return "service unit must be [a-z0-9-] starting [a-z]: " + UNIT;
        }
        return "";
    }

    static DisplaySceneMessage parseSlot(byte[] slot) throws IOException {
        final DisplaySceneMessage message = PARSER.parseDelimitedFrom(new ByteArrayInputStream(slot));
        if (message == null) {
            throw new IOException("empty slot");
        }
        return message;
    }

    private void connect() {
        if (!running) {
            return;
        }
        final String naming = namingProblem();
        if (!naming.isEmpty()) {
            sink.onLink(LINK_UNAVAILABLE, naming);
            return;
        }
        final SdvGatewayClient candidate = new SdvGatewayClient();
        try {
            clientInitCalled = true;
            client = candidate;
            candidate.initComms(SUBJECT_PACKAGE, SUBJECT_BUNDLE);
            final UnitNameDiscoveryArgs args = new UnitNameDiscoveryArgs(
                    PUBLISHER_VM, PUBLISHER_PACKAGE, PUBLISHER_BUNDLE, UNIT);
            discovery = candidate.addListenerForServiceUnitChangeByName(
                    args, (type, def) -> post(() -> onUnitChanged(type, def)));
            sink.onLink(LINK_WAITING, "discovery started for " + UNIT);
            if (!polling) {
                polling = true;
                executor.scheduleWithFixedDelay(this::drain, POLL_PERIOD_MS, POLL_PERIOD_MS, TimeUnit.MILLISECONDS);
            }
        } catch (Throwable error) {
            final String reason = "initComms/discovery: " + describe(error);
            Log.e(TAG, reason, error);
            closeAll();
            sink.onLink(LINK_UNAVAILABLE, reason);
            later(this::connect);
        }
    }

    private void onUnitChanged(ServiceUnitChangeEventType type, ServiceUnitDefinition definition) {
        if (!running || client == null) {
            return;
        }
        if (type == ServiceUnitChangeEventType.Registered) {
            publisher = definition;
            subscribe();
        } else {
            publisher = null;
            closeSubscription();
            sink.onLink(LINK_WAITING, "publisher unregistered");
        }
    }

    private void subscribe() {
        if (!running || client == null || publisher == null) {
            return;
        }
        closeSubscription();
        final String vm = (publisher.serviceUnitIdentifier == null
                || publisher.serviceUnitIdentifier.fqin == null)
                ? PUBLISHER_VM
                : publisher.serviceUnitIdentifier.fqin.sdvVmName;
        try {
            subscription = client.subscribeToPublicationByName(
                    vm, PUBLISHER_PACKAGE, PUBLISHER_BUNDLE, UNIT,
                    (sub, notification) -> post(() -> onNotification(sub, notification)),
                    /* fetchLastMessageOnSubscribe= */ false);
            sink.onLink(LINK_SUBSCRIBED, vm + ":" + UNIT);
            drain();
        } catch (Throwable error) {
            final String reason = "subscribe " + vm + ":" + UNIT + ": " + describe(error);
            Log.e(TAG, reason, error);
            subscription = null;
            sink.onLink(LINK_UNAVAILABLE, reason);
            later(this::subscribe);
        }
    }

    private void onNotification(Subscription sub, SubscriptionNotificationType type) {
        if (sub != subscription) {
            return;
        }
        if (type == SubscriptionNotificationType.PublicationDestroyed) {
            drain();
            closeSubscription();
            sink.onLink(LINK_WAITING, "publication destroyed");
            return;
        }
        drain();
    }

    private void drain() {
        final Subscription current = subscription;
        if (!running || current == null) {
            return;
        }
        for (int batch = 0; batch < MAX_BATCHES_PER_DRAIN; batch++) {
            final List<byte[]> slots;
            try {
                slots = current.readMessageList(READ_BATCH);
            } catch (SdvGatewayRuntimeException error) {
                final long tMonoNs = System.nanoTime();
                final long tRealNs = System.currentTimeMillis() * 1_000_000L;
                if (error.getSdvGatewayStatusCode() == SdvGatewayStatusCode.DATA_LOSS) {
                    sink.onDataLoss("DATA_LOSS " + UNIT + ": " + error.getMessage(), tMonoNs, tRealNs);
                    continue;
                }
                final String reason = "read " + UNIT + ": " + describe(error);
                sink.onError(reason, tMonoNs, tRealNs);
                closeSubscription();
                sink.onLink(LINK_UNAVAILABLE, reason);
                later(this::subscribe);
                return;
            }
            if (slots == null || slots.isEmpty()) {
                return;
            }
            for (byte[] slot : slots) {
                final long tMonoNs = System.nanoTime();
                final long tRealNs = System.currentTimeMillis() * 1_000_000L;
                final DisplaySceneMessage msg;
                try {
                    msg = parseSlot(slot);
                } catch (IOException error) {
                    sink.onError(
                            String.format(Locale.US, "parse: %s (%d bytes)", describe(error), slot.length),
                            tMonoNs, tRealNs);
                    continue;
                }
                sink.onSceneMessage(
                        msg.getSchemaVersion(),
                        Integer.toUnsignedLong(msg.getSequence()),
                        Integer.toUnsignedLong(msg.getCaptureTimeSimMs()),
                        msg.getLaneAheadMList(),
                        msg.getLaneLeftMList(),
                        msg.getPathAheadMList(),
                        msg.getPathLeftMList(),
                        msg.getObjectAheadMList(),
                        msg.getObjectLeftMList(),
                        msg.getObjectLevelList(),
                        msg.getHasActedOn(),
                        msg.getActedOnDistanceM(),
                        msg.getActedOnSpeedMps(),
                        tMonoNs,
                        tRealNs);
            }
            if (slots.size() < READ_BATCH) {
                return;
            }
        }
    }

    private void closeSubscription() {
        final Subscription sub = subscription;
        subscription = null;
        if (sub != null) {
            try {
                sub.close();
            } catch (Throwable ignored) {
                // best effort
            }
        }
    }

    private void closeAll() {
        closeSubscription();
        final AutoCloseable disc = discovery;
        discovery = null;
        if (disc != null) {
            try {
                disc.close();
            } catch (Throwable ignored) {
                // best effort
            }
        }
        final SdvGatewayClient c = client;
        client = null;
        if (c != null && clientInitCalled) {
            try {
                c.close();
            } catch (Throwable ignored) {
                // best effort
            }
        }
        clientInitCalled = false;
        publisher = null;
    }
}
