# SELinux: what the recorded runs did, what this slice expects, and what to do when it is wrong

## What the recorded runs did

Every recorded run of this path used a **permissive** IVI guest: `setenforce 0`
after each boot, matching INC-AEBS-010 and INC-MW-011. No run was made under
enforcing.

- `stage_ivi_observer.sh verify` writes the mode at run time into
  `observer-verify.log`. It reads `selinux: Permissive` in all six recorded
  2026-11-10 runs: first receipt, three bring-up tests, and two three-host
  closed-loop runs.
- `ivi-observer-identity.txt` is written by `install`, right after its reboot and
  before that step. Its `selinux:` line is the mode at install time, not the
  run's.
- `verify` also searches the guest's log for denial lines that name the app or
  the gateway interface, and found none in those runs. That does not show none
  would occur under enforcing. A permissive guest logs an access that enforcing
  refuses only once while cached, and saved guest logs are tag-filtered.

So the records show that the typed path carries operational state to the app.
Receipts arrived in all six runs, and fields matched in both closed-loop runs
(RUNBOOK G6). They do not show that the app may bind the
SDV Gateway under the image's policy. That question is open, and the permissive
guest is a condition of every result built on these runs.

## What is expected under enforcing (not tested)

**No new policy.** The observer binds the SDV Gateway through the platform's
Java client (`libsdvgatewayclient-java-sdk`). The ACL pair in `../interop/acl/`,
not SELinux, decides subscription authorization. The INC-AEBS-010 visualization app did the same
on this image family with no DE4SDV policy of its own, on a permissive guest.
The relay bench's native process needed policy only because it opened a TCP
socket (`sdv_gateway_client_domain(...)` plus `tcp_socket` allows).

That is an expectation, not a proof. The AEBS app was an **image** module,
whereas this APK is pushed into `/vendor/priv-app` (`RUNBOOK` step 9). Its domain
comes from `seapp_contexts` for a platform-signed privileged app, not an image
module's domain.

## Capture a denial (2 minutes)

```bash
ADB=$HOME/aosp/out/host/linux-x86/bin/adb
"$ADB" -s 0.0.0.0:6522 logcat -d | grep -i "avc: denied" | tail -30
"$ADB" -s 0.0.0.0:6522 logcat -d -s DE4SDV_DRIVING_STATE | tail -40
```

An `initComms` failure with `SecurityException` and no `avc:` line means the
binder call reached a forbidden service without permissive logging. Add
`audit=1` to the kernel command line only with bench-owner approval; otherwise
read `dmesg | grep avc`.

## The two shapes of fix, in order of preference

1. **Move the app, not the policy.** If the denial names `untrusted_app` (an
   `adb install`ed APK), `/vendor/priv-app` did not load it. Re-run
   `stage_ivi_observer.sh install` and check `pm path` (RUNBOOK step 8). This
   takes 10 minutes without a build.
2. **A policy fragment in the IVI image.** Use this only when the domain is
   expected and the allow is missing. Fill
   `de4sdv_driving_state_observer.te.template` from the audit-line denial (never
   guess type names). Stage it via `BOARD_SEPOLICY_DIRS` like AEBS ingress
   (Soong `sepolicy` is unsupported here). Then rebuild `sdv_ivi_cf`, which is
   a second image build and a RUNBOOK gate G4 slip.

A permissive guest does not answer this page's question. The AEBS bench ran
that way on its own bench, and the phase-10 plan already records that as a
product gap (GAP-MW-038). A run made that way says so in `observer-verify.log`
and every derived result. It is not cited as proof of access under image policy.

## Files

- `de4sdv_driving_state_observer.te.template` — an empty, commented skeleton.
  It is a template on purpose: the repository must not carry invented type
  names.
