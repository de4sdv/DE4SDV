// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// The ordered primitives of one scene in one look and one size of the scene area, in the order in which the
// scene view draws them.
package org.de4sdv.hmidisplay.scene;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public final class DrawList {

    private final List<Primitive> primitives;

    DrawList(List<Primitive> primitives) {
        this.primitives = Collections.unmodifiableList(new ArrayList<>(primitives));
    }

    public List<Primitive> primitives() {
        return primitives;
    }

    public int size() {
        return primitives.size();
    }

    public Primitive get(int index) {
        return primitives.get(index);
    }

    public List<Primitive> ofKind(PrimitiveKind kind) {
        final List<Primitive> out = new ArrayList<>();
        for (Primitive primitive : primitives) {
            if (primitive.kind() == kind) {
                out.add(primitive);
            }
        }
        return Collections.unmodifiableList(out);
    }

    public int count(PrimitiveKind kind) {
        return ofKind(kind).size();
    }

    /** The objects outside the look's range, each drawn as an OBJECT_OUTSIDE_RANGE mark at the range's edge. */
    public int outsideRange() {
        return count(PrimitiveKind.OBJECT_OUTSIDE_RANGE);
    }
}
