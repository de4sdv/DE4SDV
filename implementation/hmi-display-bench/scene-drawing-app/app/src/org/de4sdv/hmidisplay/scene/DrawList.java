// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The ordered primitives of one scene in one look and one size of the scene area.
package org.de4sdv.hmidisplay.scene;

import java.util.Collections;
import java.util.List;

public final class DrawList {

    DrawList(List<Primitive> primitives) {
    }

    public List<Primitive> primitives() {
        return Collections.emptyList();
    }

    public int size() {
        return 0;
    }

    public Primitive get(int index) {
        return null;
    }

    public List<Primitive> ofKind(PrimitiveKind kind) {
        return Collections.emptyList();
    }

    public int count(PrimitiveKind kind) {
        return 0;
    }

    public int outsideRange() {
        return 0;
    }
}
