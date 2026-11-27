// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The scene view of the scene drawing app.
package org.de4sdv.hmidisplay.scene;

import android.content.Context;
import android.graphics.Canvas;
import android.view.View;

public final class SceneView extends View {

    public SceneView(Context context, SceneLook look) {
        super(context);
    }

    public void showScene(DisplayScene scene) {
    }

    @Override
    protected void onDraw(Canvas canvas) {
    }
}
