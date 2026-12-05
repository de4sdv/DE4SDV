# Incremental guest build (INC-DRIVING-002, B12)

Status: draft, not yet validated. Beyond a synthetic tree on the development host, the script ran on the guest host on
2026-11-19 at `d7e4dd10`. The run with an enforcing IVI failed, and the rerun with `IVI_PERMISSIVE=1` ended
`B12 RESULT: PASSED`, so its result is conditional on a permissive IVI. Later, `p10-3 run 2`, `p10-2 attempt 3`, and
`S1` ran `install` and `verify` with `--permissive-ivi`; enforcing-IVI verification remains open (`GAP-DRIVING-014`).

## The problem

The AAOS SDV guests were rebuilt and archived on 2026-11-17 (5-7 h of builds). The bench adds two parts on top. It
adds the SDV Core warning request ([`../ivi-warning/`](../ivi-warning/), B11) and the IVI warning presentation
([`../ivi-warning-app/`](../ivi-warning-app/), B10). A rebuild from scratch would cost hours, and a build under
another variant than a product's last one deletes that product's images. This script adds both incrementally, checks
the result on booted guests, and stops them again.

## What it does

[`build_guests_incremental.sh`](build_guests_incremental.sh) `preflight | detect | core | ivi |
boot | install | verify | stop | all`. Each step logs to `~/aaos-build/b12-<date>/logs/b12-<step>.log`,
adds its result to `~/aaos-build/b12-<date>/identity/b12-summary.txt` and stops at the first
failure. B12 writes nothing into the 2026-11-17 kit's `~/aaos-build/identity/` or `logs/`;
[`b12_launch.sh`](b12_launch.sh) gives every run its own `~/aaos-build/b12-<date>-<sha>[-r<n>]/`.

| Step | What | Builds |
|---|---|---|
| `preflight` | checks the tree, both products' last variants (core `eng`, IVI `userdebug`), and the kept images against B12's image records (below). Also checks disk space, no running build, and staging | nothing |
| `core` | detects B11 on the SDV Core side (below). Only when missing: runs `stage_sdv_core_interop.sh validate` (stage and catalog build G1b), then a plain incremental `m` for `sdv_core_cf-cp2a-eng`. Either way, writes core image hashes into the identity and reports whether they equal the record | only when needed |
| `ivi` | stages and builds the app as a module under `sdv_ivi_cf-cp2a-userdebug`, and runs its JVM tests with the tree's JDK. Fails if the IVI images changed (stat and the record) | the app module |
| `boot` | `launch_two_vms.sh up`. Existing groups need `GUESTS=fresh` (remove the groups and create them on the current images) or `GUESTS=reuse` (both already booted). It refuses to run inside a systemd unit, whose cgroup takes the guests down | nothing |
| `install` | installs the app's ACLs and APK on the IVI VM, reboots, and checks PackageManager. Checks every push; the guest APK's sha256 must equal the host's. Merges and logs the broker object policy (the lead's decision 3 for B10 and B12) | nothing |
| `verify` | checks that the SDV Core VM's stack config carries 0x4dee, 0x4df0, and 0x4df1, and its broker APEX names the unit. Starts the app, verifies `initComms` succeeds through the gateway, and records `getenforce` of both guests | nothing |
| `stop` | `cvd --group_name=<g> stop` for both groups, then no `crosvm` may be left | nothing |

`all` runs them in this order. Once `boot` has begun, every exit that is not a pass stops the guests. That covers a
failed step, as well as SIGHUP, SIGINT, and SIGTERM (exit 129, 130, 143). A signal is handled at once: the running
step and its children are ended first. `KEEP_GUESTS_ON_FAILURE=1` keeps the guests up for a diagnosis and says so.
Every adb call is bounded (`ADB_TIMEOUT_S`, 120 s), so a wedged adb fails the step instead of hanging with the guests
up.

### B12's image records

[`image-records/`](image-records/) holds the images B12 expects, as `sha256sum` lists relative to the product
directory. `preflight` checks both and fails when a record is missing or an image differs. B12 never reads the kit's
`~/aaos-build/state/images-*.sha256`. Those files are stale since the first boot of 2026-11-17 (`assemble_cvd` rewrote
IVI `super.img` via `artifacts/0`) and since the 2026-11-18 core build.

- `sdv_ivi_cf.sha256`: the IVI `super.img` since that first boot, `91a4d73f…` (matching the 2026-11-17 archive and
  both boots of 2026-11-18). It also holds `vbmeta`, `boot`, `init_boot`, and `vendor_boot` of the 2026-11-16 record,
  which still matched on 2026-11-18.
- `sdv_core_cf.sha256`: the 27 top-level core images after the operator's B11 build of 2026-11-18
  (`guest-prep-20261118/identity/core-images-after.sha256`; `super.img` `434b485f…`, `vbmeta.img`
  `535d7aba…`).

If `core` ever rebuilds the core image, the core record no longer applies. In that case, the step says so and names the
identity file to use as `CORE_IMAGE_RECORD` for the next run.

### Detecting B11 on the SDV Core side

Another operator may already have staged B11 and rebuilt the core image (on 2026-11-18 one did). The script then
builds nothing. It detects:

- **the tree**, when all of these hold. First, the stack config from `stage_sdv_core_interop.sh render`
  (`../ivi-warning/interop/vsomeip_config.json` with `SCORE_SOMEIP_PEER` 192.168.98.1) is byte-equal (`cmp`) to the
  tree's `some_ip/vsomeip_stack/vsomeip_config.json`. Second, the catalog's `de4sdv_driver_assistance/` proto and
  mapping are byte-equal to B11's. Third, the broker ACL names the unit `de4sdv-driving-warning-request`, and
  `broker.vsidl` names the message.
- **the image**, when all three conditions hold. First, the tree check holds. Second, the installed stack config
  (`out/target/product/sdv_core_cf/vendor/etc/someip/vsomeip_config.json`) is byte-equal to the same render. Third,
  `super.img` and `vbmeta.img` are newer than that installed file.

`detect` prints which of the three states the host is in and builds nothing.

## Rules it keeps

- Builds only with the recorded variants; the refusal comes before `lunch`. No `installclean`, no
  clean, no deletion in the AOSP tree, its `out/` or the archive. The only directory it replaces is
  the app's staging directory `samples/de4sdv_collision_warning/`. Incremental builds only.
- The core image is built with a plain `m`, and never while guests run. Never use the INC-DRIVING-001 script's `build`,
  which re-stages its own stack config without 0x4df1.
- SELinux: the IVI stays Enforcing by default. When `verify` finds that the app's Gateway lookup (`initComms`) failed
  under Enforcing, the run stops (and stops the guests). In that case, it prints the exact rerun command with
  `IVI_PERMISSIVE=1`. The script never sets permissive on its own. The owner allowed this permissive fallback on
  2026-11-18. Every result of a run with `IVI_PERMISSIVE=1` is conditional on a permissive IVI, and the summary says
  so. The script records `getenforce` of both guests at run time on every run. With `IVI_PERMISSIVE=1`, the script runs
  `setenforce 0` on the IVI only and fails unless `getenforce` then reads `Permissive`.
- It starts or stops no VM and calls no `gcloud`.

## On the guest host

Run it detached with [`b12_launch.sh`](b12_launch.sh), in the operator's pattern of 2026-11-18 (`setsid nohup`, no
systemd unit). Never run `all` in an SSH foreground: a dropped connection would end a build mid-way. Never run it under
`systemd-run` on that host: the unit's cgroup takes the guests down. The launcher checks the tar's sha256 and commit id,
and extracts it into a fresh `~/da-b12-<sha>` (refusing an existing directory; reruns get `-r<n>`). It starts `all`
detached and stops the guests on any failure once this run began to boot them. It packs the logs and identity into
`b12-records.tgz` with its sha256, and ends with one `B12 RESULT:` line. The script also needs the bench scripts of the
2026-11-17 rebuild (`DE4SDV_ROOT`, default `~/de4sdv-e8fa324a`, for `launch_two_vms.sh`).

```bash
# 1. On the lead host, in the repository: the exact head, the launcher beside it, their digests.
H=$(git rev-parse --short=8 <head>)
mkdir -p ~/b12-upload-$H
git archive --format=tar.gz -o ~/b12-upload-$H/da-b12-$H.tar.gz "$H" implementation/driver-assistance-bench
git show "$H:implementation/driver-assistance-bench/guest-build/b12_launch.sh" > ~/b12-upload-$H/b12_launch.sh
cd ~/b12-upload-$H
sha256sum da-b12-$H.tar.gz > da-b12-$H.tar.gz.sha256
sha256sum da-b12-$H.tar.gz b12_launch.sh > b12-upload.sha256
# Upload the four files into ~/b12-upload/ on the guest host.

# 2. On the guest host: check the upload, then start the run detached (it returns at once).
cd ~/b12-upload && sha256sum -c b12-upload.sha256
bash ~/b12-upload/b12_launch.sh start ~/b12-upload/da-b12-<H>.tar.gz

# 3. Poll (every few minutes) until the B12 RESULT line appears.
bash ~/b12-upload/b12_launch.sh status

# 4a. If the result is FAILED on the Gateway lookup under Enforcing, the run printed this rerun
#     command (the owner's permissive fallback of 2026-11-18); run it as printed:
IVI_PERMISSIVE=1 B12_RERUN=2 bash "$HOME/b12-upload/b12_launch.sh" start "$HOME/b12-upload/da-b12-<H>.tar.gz"
# 4b. To end a run early (the run stops the guests on its way out, then writes its result line):
bash ~/b12-upload/b12_launch.sh abort

# 5. Copy back <run dir>/b12-records.tgz and b12-records.tgz.sha256 (the result line names them),
#    check them with sha256sum -c on the lead host, and stop the host only after a result line
#    with "crosvm left: 0".
```

Expected duration after the product switch of 2026-11-18 (the switch back to the core ran 44,590 actions in 49 min).
The IVI module step takes about 60 min (the first IVI build after the switch re-runs Soong for `sdv_ivi_cf`). That
first IVI build may also rebuild shared intermediates the app's dependencies use (inference). The core takes nothing
(B11 is in the core image since 2026-11-18). Boot, install, and verify take about 20 min, giving about 1.5 h in all.
Add 49 min if the core must be rebuilt after all, and set the host deadline to at least 2.5 h. A permissive rerun adds
about 30 min (the module build is then incremental; boot, install, and verify run again). The script puts no timeout on
`m`; `up` is bounded (1800 s) and every adb call by `ADB_TIMEOUT_S`.

## The second caller: the session's guest prepare

The session (`../session/remote/guest_prepare.sh`) creates the guests fresh itself
(`launch_two_vms.sh down`, then `up`) and calls `install`, then `verify`, directly from an SSH step,
not through `b12_launch.sh`. For that caller:

- **Needs:** the app built by an earlier `ivi` step (any day: the APK in
  `out/target/product/sdv_ivi_cf/vendor/priv-app/`); both guests booted (adb `0.0.0.0:6521` SDV Core,
  `0.0.0.0:6522` IVI). No `GUESTS` value: only `boot` reads it. No booted marker: `install` and
  `verify` alone never start, create, remove or stop a guest, so stopping them on failure stays the
  session's job.
- **Environment:** `B12_DIR` (set one per session; default `$AB/b12-<UTC date of the call>`) and `IVI_PERMISSIVE` (`0`
  default keeps IVI Enforcing). With `IVI_PERMISSIVE=1`, `verify` sets the IVI permissive and reads it back, and every
  result is conditional on a permissive IVI. Optional `B12_RERUN_CMD` sets the command `verify` prints when the Gateway
  lookup fails under Enforcing (default: `verify` again with `IVI_PERMISSIVE=1` and `B12_DIR`). Other variables are
  `AB`, `AOSP_TOP`, `ADB_TIMEOUT_S`, and `VERIFY_WAIT_S`. Do not set `LOGS`, `IDENT`, or `WORK`: they default below
  `B12_DIR`, and a value at or below `$AB/logs` or `$AB/identity` is refused.
- **Files** (below `B12_DIR`): `logs/b12-install.log`, `logs/b12-verify.log`, and `identity/b12-summary.txt` (appended
  by each step; `preflight` alone truncates it). `identity/ivi-warning-app-identity.txt` records host and guest APK
  sha256, object-policy digests and appended lines, and SELinux at install. `identity/b12-app-logcat.txt` holds the
  app's logcat lines after verify. `work/app/` holds `object-policy.guest.<sha256>.textproto` (guest's original policy),
  the merged file, and the identity; `work/app-verify.out` holds verify output.
- **Exit status:** `0` passed. `1` means the step failed (the last `ERROR:` line says why; under Enforcing a failed
  Gateway lookup prints `the rerun command:` first). `2` means refused before anything ran (`B12_DIR`, `LOGS`, `IDENT`,
  or `WORK` inside the kit's folders) or an unknown step. `128+n` means killed by signal `n` (single steps set no
  traps).

## Tests

`tests/` runs in the `driver-assistance-bench (INC-DRIVING-002)` suite. It runs against a synthetic tree (`lunch` and
`m` only record arguments), fake `adb` (`../ivi-warning-app/tests/fakes/adb`), fake `cvd`, and fake `launch_two_vms.sh`:

- `test_guest_build_script.py`: `bash -n`, no deletion of the kept tree, recorded variants only, and groups removed
  only under `GUESTS=fresh`. Checks that SELinux changes only under `IVI_PERMISSIVE=1`, and tests `detect`, `core`, and
  `ivi` against the synthetic tree.
- `test_guest_build_run.py`: checks the image records (the committed ones and refusal of a mismatch or a missing record
  beside the kit's stale one). Checks refusal of an IVI image change, a core build under running guests, and a tree
  whose `broker.vsidl` lacks the message. Covers `all` passing, guest stop on failure after boot and on HUP, INT, and
  TERM, and no stop before boot. Covers the Enforcing stop with its rerun command, the permissive run, the broker APEX
  check, and B12's own directories.
- `test_guest_build_caller.py`: tests the session's interface above (`install` and `verify` on caller-booted guests with
  `B12_DIR` on another day than `ivi`). Covers `IVI_PERMISSIVE` pass-through, the rerun command of a lone `verify`,
  exit statuses, and refusal of the kit's `logs/` and `identity/`.
- `test_b12_launch.py`: checks the launcher's sha256 and commit checks, fresh extraction, and the detached run's result
  line and records. Also checks the guest stop on failure and on `abort`, and the rerun command.

## What the local tests cannot show

Local synthetic tests cannot prove that the real tree's paths match detection (above all the installed stack config).
They also cannot prove that the module build leaves real IVI images untouched or that steps from `boot` on work on
real guests. On real guests, `p10-3 run 2`, `p10-2 attempt 3`, and `S1` already ran `install` and `verify` with
`--permissive-ivi`. Enforcing-IVI target runtime verification remains open (`GAP-DRIVING-014`).
