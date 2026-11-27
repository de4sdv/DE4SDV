// Copyright (C) 2026 DE4SDV contributors
// SPDX-License-Identifier: Apache-2.0
//
// A stand-in for JUnit 4's @Test so the app's tests run on a host with a JDK and no JUnit jar
// (tests/test_scene_app_jvm.py). Copied from the driver-assistance bench's warning app.
package org.junit;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

@Retention(RetentionPolicy.RUNTIME)
@Target(ElementType.METHOD)
public @interface Test {}
