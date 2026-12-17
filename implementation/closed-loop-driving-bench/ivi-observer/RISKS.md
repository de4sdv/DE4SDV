# Risks: option B (struct → REFLECTION → typed topic) in 2 days

Ordered by likelihood, each with the check that catches it early and what it costs.
The gates are the RUNBOOK's. "Likely" means more than one chance in three on this
bench as it now stands.

## R1. REFLECTION does not fill a repeated float, or reads strings without the BOM — likely

The AOSP page states the type-definition rules and the mapping example, not the
code paths. It omits how `repeated float` reads from a length-prefixed
`FLOAT32` array. It also omits whether strings use AUTOSAR BOM/NUL rules
(saying only "including byte order mark and null-termination handling"). The
whole option-B premise is that both work.

- **Detect:** `scripts/probe_aosp_tree.sh` §3/§4/§5 (before the build) prints the
  code and the branch. Gate G6 checks field by field for empty arrays or
  missing strings where S-CORE logged text. A `plan_reference` with leading
  `U+FEFF` or 4-byte truncation also isolates this risk.
- **Cost if hit:** this is the fallback trigger. Option A (`fallback-a/`) needs a
  model amendment and the owner's decision, then ~4 h on the VM. That covers the
  carrier build plus the app's decode path, which is already written in
  `fallback-a/`. The 2-day timebox does not hold; say so at the decision.

## R2. The mw::com 4-byte prefix survives into the SOME/IP payload — unlikely once the publisher is patched

`gatewayd`'s null serializer copies `data[0..size)` from
`PreSerializedData<2048>` onto the SOME/IP payload unread. `someipd` removes
only `gatewayd`'s 16-byte header, so the publisher decides the payload. Its
library frame carries a 4-byte little-endian length before the struct (see
`state-publisher/tests/vectors/*.bin`: frame 222 B, message 218 B). The shell
now sends the struct alone: `data[0..size)` = frame bytes `4..` and `size` =
message length (ICD §2, A33). An older shell sending the whole frame puts the
prefix on the wire. Every event then fails in the broker (`Unknown BOM for string`).

- **Detect:** RUNBOOK step 7's hexdump. `00 00 00 02` first means the struct starts
  at 0 (right). A little-endian length first (`da 00 00 00`, `12 05 00 00`) means
  the prefix survived: an unpatched `state_publisher` is running.
- **Cost if hit:** rebuild and restart the patched publisher on the S-CORE host,
  not an AOSP change. Zero hours on this VM; the check is at T+3 h, not at G6.

## R3. The catalog does not compile or resolve the new type — medium

`vsidlc` must resolve `de4sdv.driving.v1.DrivingOperationalState` for
`broker.vsidl`'s `publisher` entry. The pdk29 catalog accepts a publisher type
only if the message is a VSIDL publication with string max sizes and repeated
max counts. The stage script adds no module because the catalog's `Android.bp`
globs `**/*.proto` and `**/*.vsidl` below it. The proto and mapping go into
`catalog/de4sdv_driving/` as plain files (no `proto_library` module type here).

- **Detect:** gate G1b (`stage_sdv_core_interop.sh validate`) before the long build:
  `vsidl_rc_generator` and `vsidlc` over the whole catalog, the catalog's Rust
  crate, and the generated `someip-config.binpb` decoded.
- **Cost if hit:** 20–30 min per attempt. If the type cannot be registered at all,
  that is an owner-level finding about the reference stack, and the first fallback
  is option A.

## R4. The runtime refuses three service units of one publication type — did not occur

**Outcome (2026-11-10):** the broker registered all three units in all six
recorded runs. The app subscribed to all three (`lifecycle ready link=3 of 3
units subscribed`).

The broker creates one SDV publisher per offered event. Thus the mapping gives
each event its own service unit (`de4sdv-driving-operational-state-plan`,
`-vehicle-state`, `-health`) of that type: one publisher per unit, matching
`SINGLE_PUB`. A `SINGLE_PUB` publication without `channels_enum` has one channel
in VSIDL, so the catalog does not declare three units. G1b misses that (checking
only `broker.vsidl`'s `publisher` entry), and the runtime rule lives in
`sdv_comms` outside this AOSP subset. The one-unit form (`interop/variants/`)
would put three publishers on one unit, which `SINGLE_PUB` excludes outright.

- **Detect:** the broker's start log (`Failed to create publisher with
  service_unit_name ...`), then the app's three `subscribed unit=` lines (G5).
- **Cost if hit:** an owner decision: a `channels_enum` with three channels on the
  publication (a contract change, then a core rebuild), or the one-unit variant.

## R5. The typed message does not reach the Java app — did not occur on a permissive guest; open under enforcing

**Outcome (2026-11-10):** the app bound the gateway, subscribed, and received in
all six recorded runs. In the two closed-loop runs, its values match the
publisher's field for field (G6). Every one of those runs was made on a
permissive guest, so the SELinux sub-cause below is untested, not retired
(`sepolicy/README.md`).

Three sub-causes, all silent at first: wrong ACL pair (root, duplicate, topic
name), SELinux blocking gateway bind, or Java client parse failure on
broker-published types. The AEBS precedent proved the client against a
*bench* publisher, not against the SOME/IP broker's publication.

- **Detect:** the observer's own log within 30 s. `initComms` failing → SELinux or
  ACL root; `NOT_FOUND`/`No publication ...` → ACL or publication name;
  `error reason=read: ...`/parse exception → the client, not the app. `verify`
  greps `avc: denied` for the package.
- **Cost if hit:** 30–60 min per ACL iteration (the SD agent reads ACLs only at
  boot, ~3 min reboot). A SELinux denial is 2 h (policy + IVI image build). A
  client parse failure is largest: native C++ subscriber plus loopback feed
  (2–3 h). The reasoning in `sepolicy/README.md` and `fallback-a/` still applies,
  and this preserves the app's screen and record.

## R6. The dotted message name is refused in `broker.vsidl` — possible

`publisher { message: "de4sdv.driving.v1.DrivingOperationalState" }` names a type
from another package than the declaration's. The AEBS precedent used a same-package
name, so the tree may have no example of the dotted form.

- **Detect:** probe §6 prints every `publisher { message: ... }` under the catalog's
  agent directory; `vsidlc` at G1b is the real answer.
- **Cost if hit:** a one-line change to the bare name (plus the package, if the
  grammar wants it) and a 20–30 min rebuild. Do not "fix" it by moving the proto
  into `com.android.sdv.someip`: the message name is the contract the model and the
  app use.

## R7. The peer address / VXLAN acceptance is wrong — possible

The core stack pins the S-CORE host's address and accepts the service only from it
(`secure-services` + `acceptances`). On the three-host bench the S-CORE host holds
`192.168.98.1` on the VXLAN segment and the guest host's bridge moves to
`192.168.98.254`. If that move was not made, two hosts claim `.1` on one segment and
the address the core accepts is ambiguous. The stage script has no default for the peer.

- **Detect:** RUNBOOK step 4, before any build. On the guest, `tcpdump` shows an
  unanswered handshake and no `REMOTE SUBSCRIBE`. Ignored SD offers look identical
  to an ACL fault, which is why G2 runs first.
- **Cost if hit:** 15 min if found at step 4, one rebuild (20 min) later, because
  the address is in the image's stack config.

## R8. The core image build does not fit the disk or the day — possible

The AEBS bench measured ~30 GB peak for the clean build and had to prune the
`android-cuttlefish` Bazel cache after the owner's decision. Two products in one day
may need two out/ trees.

- **Detect:** `df -h /` at step 2, the script's 32 GB floor.
- **Cost if hit:** 1–2 h (prune + rebuild), and an owner decision if the prune is
  not authorized.

## R9. The IVI clock budget (20 ms) over a long run — likely over hours

At about 60 ppm the 20 ms budget lasts a few minutes after a setting; the AEBS
bench's first-ranked risk. Every cross-host number depends on it; the path does not.

- **Detect:** `set_ivi_clock.sh drift` (two measures a session apart), the printed
  offset and uncertainty at start.
- **Cost if hit:** session sizing, not a path change; a run outside the bound is
  void for cross-host comparison and must say so.

## R10. The screen does not show or record what is expected — possible

The app may start off-screen, the panel may sleep, or `screenrecord` may capture a
black frame. New in B: failed translation yields non-finite or zero floats, so
the plan path renders blank rather than wrong.

Seen on the bench VM: the first screenshot placed the header (title, freshness
chip) under the status bar and footer under the bottom bar. The window is edge
to edge on this image. The screen is now laid out inside the insets, and the app logs
them (`screen insets ...`).

- **Detect:** `dumpsys window | grep mCurrentFocus` in `start`, plus a screenshot
  (`screencap -d <display id>`) before recording. Also watch the first 40 s clip
  at step 13 (review the mp4; never assume).
- **Cost if hit:** 20–30 min (stay-awake, `am start`, launcher metadata).

## R11. A u32 field wraps or a value is unsigned-but-negative — unlikely

Every number is UINT32. `publish_real_s` in 2026 is 1.76e9 < 2^31, `_ns` < 1e9, and
`step_capture_ms` reaches 2^31 only after 24 days of simulation, so nothing on this
bench wraps. The trap is on the reader side: protobuf `uint32` arrives as a
signed Java `int`. `MessageMapper` converts with `Integer.toUnsignedLong`;
without it, values above 2^31 print negative and mismatch the publisher.

- **Detect:** `StateRecordTest.unsignedValuesAboveTwoPow31StayPositive` (offline);
  G6 compares against the publisher's own integers.
- **Cost if hit:** minutes; the test exists so it is not hit at the gate.

## R12. The typed message is larger than the stack or the topic allows — unlikely

A full 64-point plan struct is 1301 bytes; the largest vector (`plan_max_strings`)
is 1390 bytes (1394 with the un-sent frame prefix). Both sit well under the
S-CORE `PreSerializedData<2048>` bound. The typed message
carries the catalog's size annotations (strings 128 bytes, arrays 64 elements), from
which the broker takes its publication's message size.

- **Detect:** G6's plan receipt decodes with 64 points; a truncated array or a
  short read is this risk. The codec's sizes are asserted in the local test.
- **Cost if hit:** a stack buffer setting (`max-payload-size`), one rebuild.

## R13. The evidence does not identify itself — possible, and cheap to avoid

The AEBS bench's known limit: the IVI identity and the relay digests were recorded
by hand. This slice records APK sha256 (host and guest), IVI fingerprint, and
both ACL digests (`run/ivi-observer-identity.txt`). It also records the core
build identity (`run/core-image-identity.txt`) and tree probe
(`run/aosp-tree-probe.txt`).

- **Detect:** the three files exist at step 14's pull.
- **Cost if hit:** 10 min, at the end, when it is most annoying.

## R14. The observer build deletes the IVI images — happened once, now refused by the script

Building a module (`m De4sdvDrivingStateObserver`) under a different variant than
the IVI product's last build forces an `installclean`:
`Build configuration changed: "sdv_ivi_cf-userdebug" -> "sdv_ivi_cf-eng", forcing
installclean`. Every image of the product is deleted. A running guest keeps its
open files until the next restart (`open_disk_file failed ... boot.img: No such
file or directory` in `launcher.log`). On the bench VM, the IVI image was
`userdebug` while these scripts built `eng`. Images vanished 4 minutes into the
app build, so the IVI VM failed to restart at step 9.

`stage_ivi_observer.sh build` now takes the variant from the product's
`previous_build_config.mk` and refuses any other (`tests/test_stage_ivi_build_variant.sh`).

- **Detect:** `ls $AOSP_TOP/out/target/product/sdv_ivi_cf/*.img` before and after the
  build; `grep "forcing installclean" run/observer-build.log` prints nothing.
- **Cost if hit:** a full `m` of the IVI product (hours). Otherwise restore the
  product directory from a disk snapshot (~5 min if available; `obj/` can stay).

## R15. `gatewayd` ends with a core dump when it is stopped — seen in every run

On SIGINT `gatewayd` logs `Received termination signal. Initiating graceful
shutdown...` and `Shutting down gateway...`, then dumps core
(`timeout: the monitored command dumped core`). This happened in every bench run,
both host-built and packaged-loader, only after stop was requested. Run
publications finish first (the wire capture closes in its own process). This note
prevents misreading the `gatewayd.log` line as a run failure.
The middleware model records the cause as `GAP-MW-041` in
`textual-notation-of-model/packages/shared-assets/platform-software/platform_software_system.sysml`
and `platform_score_software_realization.sysml`.
`gatewayd` destroys its subscribed proxies on stop, and the communication library
aborts the process. The gap names SIGTERM; gatewayd takes SIGINT through the
same handler (`score/gatewayd/main.cpp` at the pinned commit d9eac670). DE4SDV
reported the defect to the communication project on 2026-10-22. A change proposed
there removed the abort in DE4SDV's runs of 2026-11-03, which used another revision
of the gateway. It is not merged, and the pins of the bench do not carry it
(`textual-notation-of-model/packages/features/driving/upstream.md`, "Upstream
contact").

- **Detect:** `tail -2 <run>/gatewayd.log`.
- **Cost if hit:** none for the evidence; a stop that waits for a clean exit code
  would see a failure.

## Cross-cutting: what a failure does **not** mean

A missed gate is not evidence that AAOS SDV cannot do a typed topic. G3 failing
is an interoperability finding on the reference stack and `someipd` (ADR 0025
decision 4 trigger). G5 failing with a parse error is a finding on one client
library; G6 failing only on strings or arrays is a finding on REFLECTION. Each is reportable on its own, and none is a conformance or
safety statement. Do not paper over any of them by decoding bytes in the app: that
is option A, and it needs the owner.
