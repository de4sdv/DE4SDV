// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.graphics;

import java.io.File;

public class Typeface {
    public static final Typeface DEFAULT = new Typeface("normal");
    public static final Typeface DEFAULT_BOLD = new Typeface("bold");

    private final String name;

    private Typeface(String name) {
        this.name = name;
    }

    public static Typeface createFromFile(File path) {
        if (path == null || !path.isFile() || path.length() == 0) {
            throw new RuntimeException("missing font file: " + path);
        }
        return new Typeface(path.getName());
    }

    @Override
    public String toString() {
        return name;
    }
}
