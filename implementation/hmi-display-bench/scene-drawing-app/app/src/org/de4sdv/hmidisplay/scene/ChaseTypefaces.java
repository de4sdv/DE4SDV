// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Bundled typefaces of the chase look: loads DejaVu Sans Regular and Bold from classpath resources so the app draws
// the same glyphs as the approved chase2 mockups instead of the platform default font.
package org.de4sdv.hmidisplay.scene;

import android.content.Context;
import android.graphics.Typeface;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;

public final class ChaseTypefaces {

    static final String REGULAR_RESOURCE = "/org/de4sdv/hmidisplay/scene/fonts/DejaVuSans.ttf";
    static final String BOLD_RESOURCE = "/org/de4sdv/hmidisplay/scene/fonts/DejaVuSans-Bold.ttf";

    private static Typeface regular;
    private static Typeface bold;

    private ChaseTypefaces() {}

    public static synchronized Typeface regular(Context context) {
        if (regular == null) {
            regular = load(context, REGULAR_RESOURCE, "DejaVuSans.ttf");
        }
        return regular;
    }

    public static synchronized Typeface bold(Context context) {
        if (bold == null) {
            bold = load(context, BOLD_RESOURCE, "DejaVuSans-Bold.ttf");
        }
        return bold;
    }

    private static Typeface load(Context context, String resource, String fileName) {
        final File target = extract(context, resource, fileName);
        final Typeface loaded = Typeface.createFromFile(target);
        if (loaded == null) {
            throw new IllegalStateException("could not load bundled font: " + target);
        }
        return loaded;
    }

    private static File extract(Context context, String resource, String fileName) {
        File base = context != null ? context.getCacheDir() : null;
        if (base == null) {
            base = new File(System.getProperty("java.io.tmpdir", "/tmp"));
        }
        final File dir = new File(base, "de4sdv-chase-fonts");
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IllegalStateException("could not create font cache dir: " + dir);
        }
        final File target = new File(dir, fileName);
        if (target.isFile() && target.length() > 0L) {
            return target;
        }
        final InputStream in = ChaseTypefaces.class.getResourceAsStream(resource);
        if (in == null) {
            throw new IllegalStateException("missing bundled font resource: " + resource);
        }
        try (InputStream stream = in) {
            final File tmp = File.createTempFile(fileName + ".", ".tmp", dir);
            try (OutputStream out = new FileOutputStream(tmp)) {
                final byte[] buf = new byte[8192];
                int n;
                while ((n = stream.read(buf)) >= 0) {
                    out.write(buf, 0, n);
                }
            }
            if (!tmp.renameTo(target)) {
                if (!target.isFile() || target.length() == 0L) {
                    return tmp;
                }
                if (!tmp.delete()) {
                    tmp.deleteOnExit();
                }
            }
            return target;
        } catch (IOException e) {
            throw new IllegalStateException("could not unpack bundled font " + resource + ": " + e.getMessage(), e);
        }
    }
}
