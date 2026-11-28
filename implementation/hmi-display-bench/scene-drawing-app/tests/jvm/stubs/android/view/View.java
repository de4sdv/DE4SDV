// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// Stand-in (tests/test_scene_app_jvm.py): the signatures the app calls, with the platform's types. Its only
// behavior is what the view harness checks: the calls it records in de4sdv.teststubs.Calls. Never on the guest:
// the AOSP tree compiles the app against the real classes.
package android.view;

import de4sdv.teststubs.Calls;

public class View {
    private final android.content.Context context;
    private int width;
    private int height;

    public View(android.content.Context context) {
        this.context = context;
    }

    public final android.content.Context getContext() {
        return context;
    }

    public void invalidate() {
        Calls.add("view:invalidate");
    }

    public void setBackgroundColor(int color) {
        Calls.add(String.format("view:setBackgroundColor %08x", color));
    }

    public void layout(int l, int t, int r, int b) {
        width = r - l;
        height = b - t;
    }

    protected void onDraw(android.graphics.Canvas canvas) {}

    public final int getWidth() {
        return width;
    }

    public final int getHeight() {
        return height;
    }
}
