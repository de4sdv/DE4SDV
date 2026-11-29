// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
package org.de4sdv.hmidisplay.ivi;

import org.junit.Assert;
import org.junit.Test;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;

public final class FrameCommitRecordTest {

    @Test
    public void formatsDeterministicJsonWithEscaping() {
        final String line = FrameCommitRecord.line(
                "frame_committed", 123456L, 987654L,
                "sequence", 4L,
                "scene_capture_ms", 2500L,
                "look", "chase",
                "palette", "dark",
                "note", "a\"b\\c\nd",
                "ok", true);
        Assert.assertEquals(
                "{\"kind\":\"frame_committed\",\"t_mono_ns\":123456,\"t_real_ns\":987654,"
                        + "\"sequence\":4,\"scene_capture_ms\":2500,\"look\":\"chase\","
                        + "\"palette\":\"dark\",\"note\":\"a\\\"b\\\\c\\nd\",\"ok\":true}",
                line);
    }

    @Test
    public void writerAppendsAndIgnoresPostCloseWrites() throws Exception {
        final File tmp = File.createTempFile("scene_frames_test", ".jsonl");
        tmp.deleteOnExit();
        final FrameRecordWriter writer = new FrameRecordWriter(tmp, null);
        writer.writeLine(FrameCommitRecord.line("lifecycle", 1L, 2L, "phase", "start"));
        writer.writeLine(FrameCommitRecord.line("frame_committed", 3L, 4L, "sequence", 1L));
        writer.close();
        writer.writeLine(FrameCommitRecord.line("ignored", 5L, 6L));

        final List<String> lines = Files.readAllLines(tmp.toPath(), StandardCharsets.UTF_8);
        Assert.assertEquals(2, lines.size());
        Assert.assertTrue(lines.get(0).contains("\"phase\":\"start\""));
        Assert.assertTrue(lines.get(1).contains("\"sequence\":1"));
    }
}
