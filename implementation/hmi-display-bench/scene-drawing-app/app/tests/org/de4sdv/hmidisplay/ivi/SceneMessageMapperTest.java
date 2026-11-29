// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
package org.de4sdv.hmidisplay.ivi;

import org.junit.Assert;
import org.junit.Test;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;

public final class SceneMessageMapperTest {

    private static List<Float> f(float... vals) {
        final Float[] boxed = new Float[vals.length];
        for (int i = 0; i < vals.length; i++) {
            boxed[i] = vals[i];
        }
        return Arrays.asList(boxed);
    }

    private static List<Integer> u(int... vals) {
        final Integer[] boxed = new Integer[vals.length];
        for (int i = 0; i < vals.length; i++) {
            boxed[i] = vals[i];
        }
        return Arrays.asList(boxed);
    }

    @Test
    public void acceptsValidActedOnAndClearScenesInIncreasingTimeOrder() {
        final SceneMessageMapper mapper = new SceneMessageMapper();
        final SceneMessageMapper.Outcome first = mapper.accept(
                1, 1L, 1000L,
                f(5.0f, 20.0f), f(1.75f, 1.75f),
                f(0.0f, 15.0f), f(0.0f, 0.0f),
                f(32.5f), f(0.0f), u(1),
                1, 32.5f, -9.5f);
        Assert.assertTrue(first.accepted());
        Assert.assertEquals(1.0, first.scene().captureTime(), 1e-6);
        Assert.assertTrue(first.scene().hasActedOnObject());
        Assert.assertEquals(32.5, first.scene().actedOnObjectDistance(), 1e-6);
        Assert.assertEquals(-9.5, first.scene().actedOnObjectSpeed(), 1e-6);

        final SceneMessageMapper.Outcome second = mapper.accept(
                1, 2L, 1100L,
                Collections.emptyList(), Collections.emptyList(),
                Collections.emptyList(), Collections.emptyList(),
                Collections.emptyList(), Collections.emptyList(), Collections.emptyList(),
                0, 0.0f, 0.0f);
        Assert.assertTrue(second.accepted());
        Assert.assertFalse(second.scene().hasActedOnObject());
        Assert.assertEquals(2L, mapper.acceptedCount());
        Assert.assertEquals(0L, mapper.refusedCount());
    }

    @Test
    public void refusesNonIncreasingCaptureTimeAndBadSchema() {
        final SceneMessageMapper mapper = new SceneMessageMapper();
        Assert.assertTrue(mapper.accept(
                1, 1L, 2000L, f(10.0f), f(1.5f), f(5.0f), f(0.0f),
                Collections.emptyList(), Collections.emptyList(), Collections.emptyList(),
                0, 0.0f, 0.0f).accepted());

        final SceneMessageMapper.Outcome sameTime = mapper.accept(
                1, 2L, 2000L, f(10.0f), f(1.5f), f(5.0f), f(0.0f),
                Collections.emptyList(), Collections.emptyList(), Collections.emptyList(),
                0, 0.0f, 0.0f);
        Assert.assertFalse(sameTime.accepted());
        Assert.assertTrue(sameTime.refusalReason().contains("strictly increasing"));

        final SceneMessageMapper.Outcome badSchema = mapper.accept(
                2, 3L, 2100L, f(10.0f), f(1.5f), f(5.0f), f(0.0f),
                Collections.emptyList(), Collections.emptyList(), Collections.emptyList(),
                0, 0.0f, 0.0f);
        Assert.assertFalse(badSchema.accepted());
        Assert.assertEquals(2L, mapper.refusedCount());
    }

    @Test
    public void refusesActedOnAt150mAndMismatchedArrays() {
        final SceneMessageMapper mapper = new SceneMessageMapper();
        final SceneMessageMapper.Outcome at150 = mapper.accept(
                1, 1L, 500L, f(10.0f), f(1.5f), f(5.0f), f(0.0f),
                f(150.0f), f(0.0f), u(1), 1, 150.0f, -5.0f);
        Assert.assertFalse(at150.accepted());
        Assert.assertTrue(at150.refusalReason().contains("150"));

        final SceneMessageMapper.Outcome mismatch = mapper.accept(
                1, 2L, 600L, f(10.0f, 20.0f), f(1.5f), f(5.0f), f(0.0f),
                Collections.emptyList(), Collections.emptyList(), Collections.emptyList(),
                0, 0.0f, 0.0f);
        Assert.assertFalse(mismatch.accepted());
        Assert.assertTrue(mismatch.refusalReason().contains("lane"));
    }

    @Test
    public void refusesNonFiniteCoordinates() {
        final SceneMessageMapper mapper = new SceneMessageMapper();
        final SceneMessageMapper.Outcome nanObj = mapper.accept(
                1, 1L, 500L, f(Float.NaN), f(0.0f), f(5.0f), f(0.0f),
                Collections.emptyList(), Collections.emptyList(), Collections.emptyList(),
                0, 0.0f, 0.0f);
        Assert.assertFalse(nanObj.accepted());
        Assert.assertTrue(nanObj.refusalReason().contains("non-finite"));
    }
}
