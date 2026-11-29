// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Append-only synchronized UTF-8 JSONL writer for SceneDrawingApplication frame records.
package org.de4sdv.hmidisplay.ivi;

import java.io.BufferedWriter;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;

public final class FrameRecordWriter {

    public interface ErrorHandler {
        void onError(String what, IOException error);
    }

    private final BufferedWriter out;
    private final ErrorHandler errors;
    private boolean closed;

    public FrameRecordWriter(File file, ErrorHandler errors) throws IOException {
        this.errors = errors;
        this.out = new BufferedWriter(
                new OutputStreamWriter(new FileOutputStream(file, true), StandardCharsets.UTF_8));
    }

    public synchronized void writeLine(String jsonLine) {
        if (closed) {
            return;
        }
        try {
            out.write(jsonLine);
            out.newLine();
            out.flush();
        } catch (IOException error) {
            if (errors != null) {
                errors.onError("write", error);
            }
        }
    }

    public synchronized void close() {
        if (closed) {
            return;
        }
        closed = true;
        try {
            out.flush();
            out.close();
        } catch (IOException error) {
            if (errors != null) {
                errors.onError("close", error);
            }
        }
    }
}
