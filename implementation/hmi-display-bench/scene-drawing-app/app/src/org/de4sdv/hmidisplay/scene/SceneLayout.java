// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The layout of a scene: the draw list of one scene in one look for one size of the scene area.
package org.de4sdv.hmidisplay.scene;

import java.util.Collections;

public final class SceneLayout {

    private SceneLayout() {}

    public static DrawList layout(DisplayScene scene, SceneLook look, int widthPx, int heightPx) {
        return new DrawList(Collections.<Primitive>emptyList());
    }
}
