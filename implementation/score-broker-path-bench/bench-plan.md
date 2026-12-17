# INC-MW-011 phase 10: broker-path bench plan (path C, two VMs)

Status: **plan**. It rewrites the own-receiver plan for the AAOS SDV broker
path of ADR 0025. The guest is two VMs. The SDV Core VM ends SOME/IP in the
broker, and the IVI VM runs the frame relay serving the reused `INC-AEBS-010`
ingress. Nothing here runs on the VM; the scripts of this bench do, under the
operator. No workflow is dispatched.

Author role: Systems Integration Engineer. Reviewers before execution:
`de4sdv-vv` (case procedures and pass logic), `de4sdv-assurance` (evidence
form). Decision authority: Project Owner.

## Inputs (exact)

| Input | Identity |
|---|---|
| DE4SDV main | `4bcfe628` (phase 8 broker path, ADR 0025, and the phase-10 verification cases) |
| Phase 8 realization | `platform_score_software_realization.sysml` @ main (consolidated from `middleware_score_physical_software_realization.sysml` at `baseline/pre-mbple-consolidation-2026-12`), with the relay and GAP-MW-045 to GAP-MW-048 |
| Requirements | REQ-MW-014, REQ-MW-015, REQ-MW-016 (two findings), REQ-MW-019 @ main |
| Verification cases | `middleware_score_verification_evidence.sysml` at main `4bcfe628` (VC-MW-015 to VC-MW-020 on the broker path). The evaluators follow this commit; rebind when the file changes on main |
| Host half | the S-CORE reference interop bench (`../score-reference-interop-bench`): the adapter, gatewayd, someipd, ASM-MW-021 pins |
| Relay | the IVI frame relay (`implementation/score-reference-interop-bench/ivi-frame-relay`) on main at `5835cb6f`. Binary: `de4sdv_ivi_frame_relay`, init file, tag `de4sdv_ivi_frame_relay`, subject `de4sdv.ivi_frame_relay`/`IviFrameRelay`/`default`. The bench parses its `phase_start`, `phase_end`, `clock_step`, `data_loss`, and `gateway_client_lost` (exit code 4) records at this commit. `bench_env.sh` names these values, and `tests/test_relay_inputs.py` holds them to the relay's files. |
| Spike facts | design data only (GAP-MW-038, GAP-MW-039, GAP-MW-047, GAP-MW-048); not evidence of record |
| System 2 VM | GAP-MW-044: guest-build VM (n2-standard-16, nested virtualization, from the snapshot of 2026-10-14) |

## The three systems

- **Linux host.** The S-CORE host half and the Autoware-based AEBS stack with
  the 009D event. The adapter, gatewayd and someipd run under the Launch
  Manager in the one ROS 2 environment of adapterAbortConditions. The frame
  assembler serves `:4721`. This is the reference interop bench next door; its
  CI covers the speed-path cases.
- **SDV Core VM** (cvd instance 1, headless). The SOME/IP stack and the broker,
  started by `ro.boot.sdv.someip.enable=true`. The DE4SDV mapping and stack
  configuration are built into the image. The broker publishes the frame topic
  on Data Tunnel.
- **IVI VM** (cvd instance 2, display). The SDV Gateway on IVI, the IVI frame
  relay (`:4731`), the reused INC-AEBS-010 ingress and HMI app.

Both VMs sit on the host bridge `cvd-ebr`; each also has a network of its own
(buried_eth0) and the SDV VLANs on eth1.

## Prerequisites (the refreshed S1 list)

1. **Images.** Both come from one `android17-release` revision in UNLOCKED boot
   mode (`ADR 0025` decision 8). Rebuild the SDV Core image clean with the
   mapping (`INTERPRET_AS_BYTES`, a VSIDL type holding 2048 bytes). Include the
   stack configuration (no offered service; remote endpoint pinned to the host).
   Because a data APEX update is dropped, only a rebuild works. Do not reuse
   the spike's `cp2a` eng core images (`build_sdv_core_image.sh`).
2. **Host SD network.** Set the SD group route on `cvd-ebr`. Use a group the
   bridge forwards: `224.0.0.0/24`, an IGMP querier, or no snooping
   (`GAP-MW-047`). A long session checks that offers and renewals keep coming
   (`host_sd_multicast_route.sh`).
3. **Host isolation (`GAP-MW-046`).** Apply owner-approved rules by interface.
   Drop domain DDS ports and port `4721` on every interface except `lo`. Accept
   SOME/IP ports to the host only from the SDV Core VM's bridge port (matched
   by MAC and address). Run the reachability probe from both VMs over every
   interface to every host address with a positive control
   (`host_isolation_firewall.sh`, `host_isolation_probe.sh`). Probes, control,
   and spoofed offer use `de4sdv_probe_send`, built in AOSP and pushed to both
   guests (`provision_probe_sender.sh`). That script records its sha256 in the
   run manifest, pinning each probe's egress device, source address, and source
   port. **Run a smoke step first in S1, ahead of any case run.** Send one
   probe to a dropped DDS port (exit 0, host capture from source address and
   MAC, counter moved). Send one control (exit 0, captured and delivered) and
   one SD offer from source port `30490`. Record the core stack's log line
   (`sd_core_processed.json` confirms the `vsomeip` lines) and run the sudo'd
   `ASM-MW-031` scan. This confirms the guest tooling and scan on live guests
   before the long probe.
4. **Guest-internal SOME/IP.** The stack configuration marks the frame service
   secure and accepts it only from the host (`secure-services` and
   `acceptances`). That is meant to stop an IVI SD message from redirecting
   the subscription; `VC-MW-016` tests this with a spoofed offer. With service
   discovery enabled, per-service unicast alone does not pin the provider, and
   AOSP's `vsomeip` may carry patches. S1 therefore verifies the effect; else SD
   is filtered in the SDV Core VM, or the residual is recorded
   (`GAP-MW-012`).
5. **Clock (`ASM-MW-030`).** Host `chrony` serves IVI (`allow`), `auto_time`
   off, with `toybox sntp -s` set and `toybox sntp -a -d` slew. Measure the
   offset two-way at start and end, measure drift to size the session, and log
   host clock steps. Restart the ingress after the setting. A run is void if
   its offset plus uncertainty is not below `20 ms` (`set_ivi_clock.sh`). A run
   is also void if a clock step occurs in a judged phase. **S1 check:** after
   the clock setting, a new relay `phase_start` appears. `set_ivi_clock.sh setup` stops
   and restarts the ingress, then asserts a new `(pid, phase)` `phase_start` in
   the relay log. It fails otherwise; this runs only on the VM.
6. **Relay provisioning.** Place one ACL file per subject across `/product`,
   `/system`, and `/vendor` before the IVI VM boots. Include the broker's
   object policy, relay binary, and init file (setting port `4731` and host on
   boot). Then reboot IVI and run post-boot checks (`provision_ivi_relay.sh`).
   `bench_env.sh` names the relay's values (main `5835cb6f`), and a test holds
   them to the relay's `.rc` and sources.
7. **Recovery (`GAP-MW-048`).** The SDV Core VM reboots in place, keeping the
   launch configuration. Death is detected from logcat `"Critical agent has
   died"` and `VmHealth`. An IVI SD agent or gateway failure needs an IVI reboot
   (`recover_core_vm.sh`, `launch_two_vms.sh reboot-ivi`).
8. **Evidence of record.** Every script and configuration lives in this repo;
   the spike's live outside the repository. `build_sdv_core_image.sh` records
   SDV Core image identity on a clean build. It saves the resolved manifest
   digest, repo status, `device/google/sdv` diff digest, build fingerprint,
   image hashes, and staged files. `provision_probe_sender.sh install` records
   the probe sender's sha256 (host and both guests) in `run/run-manifest.yaml`.
   `capture_case.sh stop` records capture commands and IVI boot identity per
   case run. The operator still records IVI image, relay and init digests,
   DE4SDV SHA, S-CORE commits, and boot arguments from console. This continues
   until the run manifest covers them; it is a known limit, not a pass
   condition.

## Verification cases and where they run

| Case | Method | Bench |
|---|---|---|
| VC-MW-011, 012, 013, 014, 019 | test | the host half (the reference interop bench): CI, and the VM host for the record |
| VC-MW-015, VC-MW-016 | test | this bench, the two VMs, over a 009D AEBS event |
| VC-MW-017 | inspect + test | this bench: the configuration inspection, and the reachability probe from each VM |
| `VC-MW-020` | test | this bench, the two VMs, across four conditions. Conditions: HMI down, IVI VM down, SDV Core VM (broker or stack) down with `GAP-MW-048` reboot, and `gatewayd`+`someipd` pair restart. |
| `VC-MW-018`, `VC-MW-021` | inspect | no run: the configurations and the wiring the execution slices author. |

Phase 8 assigns guard-rail checks to phase 10: relay phase starts, stored
frames, resubscription behaviour, copy window, and clock steps. These are
preflight checks of this bench. They verify no requirement, so no case of record
holds them. The evaluators record the measurements they read off the raw
artifacts: phase count, judged and band frame counts, start/end clock offsets,
and largest inter-arrival gap. Stored frames, copy window, and per-phase clock
steps come from the relay's own log, which the operator reviews. The outage,
long-session, link-loss, VM-reboot, corrupted-payload, and malformed-wrapper
cases of next-action steps 9 and 10 run in S1 to S3. They serve as preflight
for `VC-MW-015`/`016`/`020` and the relay's discard rule. Where one verifies a
requirement, its case holds it as a step.

## Sequence and estimates

VM cost: `n2-standard-16` in `europe-west4` is about €0.80 per hour. The host
Autoware AEBS stack with the 009D event runs on this same VM. `INC-AEBS-010`
ran it on a separate host, and the VM's Autoware converter is present but not
built. S0 and S1 therefore budget its build and bring-up.

| Session | Content | Nominal | With contingency |
|---|---|---|---|
| S0 | Host-stack readiness: check `df -h /`. Prove nothing in use points into the 31 GB Bazel cache. Check `readlink -f` of `cvd` binaries, `dpkg -L` of cuttlefish packages, host-resources unit, and `lsof +D`. Then apply the Project Owner's prune decision (`D3` allows it on that condition), build the Autoware converter, and stage the 009D bench. | 1.5 h | 2.25 h |
| S1 | Prep and identity (`repo manifest -r`, device diff digest): 0.25 h. Clean SDV Core build with probe sender built and pushed beside relay: 1.5 h. IVI relay stage: 0.5 h. Two-VM launch (`--config`), relay provisioning, `chrony` allow, clock set/drift, and new `phase_start` check: 1.0 h. Guest preflight (byte-identical chain, known offset): 0.5 h. Smoke step first: one probe, one control, and one offer (exit codes, capture checks, counter, sudo'd scan). Then run isolation firewall and reachability probe (`VC-MW-017`, sized from probe rate): 0.75 h. | 4.5 h | 6.0 h |
| S2 | Run the 009D AEBS event over the full chain, verifying `MONITORING` before recording. Run `VC-MW-015` and `VC-MW-016` over three events: 0.75 h. Run resubscription, copy-window, SD-outage, and malformed-wrapper preflight checks: 0.75 h. Public recording: 0.5 h. Pull and quiesce: 0.4 h. | 2.4 h | 3.25 h |
| S3 | Run `VC-MW-020` four conditions with clock measurements (1.25 h). Conditions: HMI down ×2, IVI VM down ×2, SDV Core VM down with `GAP-MW-048` recovery ×2, and `gatewayd`+`someipd` restart with `PublicationDestroyed` latency ×2. Measure recovery timing (stale duration, new subscription): 0.5 h. Final pull and teardown: 0.4 h. | 2.15 h | 3.0 h |
| **Total** | | **≈ 10.55 h (≈ €8.4)** | **≈ 14.5 h (≈ €11.6)** |

Plus disk while the VM is stopped and any idle time; the operator owns the
power state. The clean core build consumed about 30 GB at its peak in the
spike. The bench started with 19 GB free (below the 20 GB guard). S0's prune of
the `android-cuttlefish` Bazel cache is therefore effectively required. It
happens only after the S0 checks pass and the owner approves.

## Evaluation off the VM

Each running case is evaluated by replay, off the VM, from the raw artifacts
(`python -m de4sdv_broker_path_bench.run <run-dir>`). The evaluators read the
independent captures, not the relay's or the ingress's own logs. No verdict is
typed into a record. Every executed run is retained and reported; a superseded
run is history, not acceptance.

## Risks and non-claims

Ranked risks:
1. **Clock bound (`ASM-MW-030`).** At ~60 ppm, the 20 ms budget lasts a few
   minutes after a setting. `VC-MW-015` wants a long session (many SD cycles),
   which conflicts unless slew works. S1 measures drift and sizes each session
   from it if slew does not hold.
2. **Host isolation by interface (`GAP-MW-046`).** The probe must cover every
   interface and address. Otherwise, `REQ-MW-016`'s second finding is not met.
3. **Relay resubscription.** A layer-caused phase end during the event fails
   `VC-MW-015` (`REQ-MW-014`). Preflight measures subscribe latency and loss
   window.
4. **SD multicast across the bridge (`GAP-MW-047`).** There is no unicast
   fallback. The group and route must hold over a long session.
5. **Moving host half (`ASM-MW-021` pins) and one-process adapter.** These are
   covered by the reference interop bench.

Non-claims: this plan shows no runtime behavior; it verifies no requirement.
No safety, cybersecurity, compliance, certification or homologation statement
is made. The HMI stays an informational display. Google's reference stack is a
non-production reference sample; no SOME/IP conformance or AAOS SDV
compatibility claim is made.

## Known limits

None of these blocks the first VM session; the operator confirms them by hand.

| Step | Status in S1 |
|---|---|
| Disk and prune | Manual (the S0 check and the owner's decision); the build checks a disk floor. |
| Tree identity | Scripted (resolved manifest, repo status, device diff), except the samples clean status before staging. |
| Image inspection (broker descriptor, stack config loaded, no offer from `.3`, `REMOTE SUBSCRIBE`) | Manual; the SD capture is recorded but not judged. |
| Launch | Core asserted (`ro.boot.sdv.*`, UNLOCKED, SOME/IP on, SD connection); IVI and SD-agent lines only logged; guest survival manual. |
| IVI authorization | Install and the one-file-per-subject check scripted; the post-boot relay checks only logged. |
| Real frame source | Manual (the host runs the real frame assembler, not a synthetic source). |
| Clock | Scripted (`chrony` allow, `auto_time` off, set and slew, two measurements, ingress restart). Host-step log and `ping`/`tcpdump` checks assume the image carries them. |
| New phase after clock setting | Scripted and VM-only: `set_ivi_clock.sh setup` asserts a new relay `phase_start` after ingress restart and fails otherwise. S1 confirms it on the live IVI VM. |
| Captures | Scripted; host captures stop first and guest captures last so received outlives produced (review B1). Kernel drop count comes from the tool's exit line, not the pcap. A run whose IVI boot identity changed inside its window fails at stop. The IVI-VM-down condition uses `capture_case.sh ivi-vm-down`, starting captures after reboot. |
| Probe sender | Scripted (`provision_probe_sender.sh build`, `install`), built in AOSP and pushed to both guests. Its sha256 is checked on each guest and recorded in the run manifest; missing or changed bytes stop the probe and offer. `Android.bp` flags are first checked in S1. CI compiles C; six namespace tests skip on CI and ran locally and in the harness. |
| S1 smoke step (first) | Scripted and VM-only, ahead of any case run: one probe, one control, and one SD offer with the built sender. Checks exit codes, captured egress interface, source address and MAC, source port, counter, core stack offer log line, and sudo'd `ASM-MW-031` scan. |
| Firewall and probe | Scripted; the bridge-family SOME/IP rule is checked only on the VM (no `nf_tables` bridge family on the build host). The serialized probe takes >=1 s per UDP probe, so covering every DDS port, interface, and host address takes tens of minutes. A reduced range is a coverage gap, not a pass. S1 measures probe rate and sizes the slot (0.75 h does not fit the full cross product). |
| `ASM-MW-031` scan | Scripted and VM-only: the root `/proc` scan runs under `sudo` from `src/`, keeps its stderr, and records the uid. An unreadable process gives `holds=null`. |
| VLAN 2 Data Tunnel capture | Recorded by `capture_case.sh` and read by the `VC-MW-020` evaluator as the second start (stream opening for the first frame or prior flow). The HTTP/2 layout is design data from the spike, confirmed by S1 on the bench. |
| Spoofed SD offer | Scripted (`send_sd_offer.sh send <provider> <port> <run-dir>`), sent from SD source port `30490` with the sender so the core stack does not ignore it. Takes core logcat around the offer and writes `sd_core_processed.json` (`processed`, `ignored`, or `unknown` with matched `vsomeip 3.1.37.1` line; S1 confirms image lines). Provider after the offer is read from the SD capture. |
| HMI recording | The MONITORING gate is scripted on the app's real line and time-bounded (latest frame line at most 2 s older than the IVI clock). The MP4 is validated by hand. |
| 2048-byte boundary | Manual (a 2044-byte frame end to end). |
| Run manifest | Partial: core image identity is recorded. IVI image, relay and init digests, DE4SDV SHA, S-CORE commits, and boot arguments come from console until the next slice adds the full manifest. |

## Handoff

- Task: plan and build the `INC-MW-011` phase-10 broker-path bench.
- Owner: `de4sdv-integration`. Reviewers: `de4sdv-vv`, `de4sdv-architect`,
  `de4sdv-assurance`. Decider: Project Owner.
- Input SHAs: verification cases at main `4bcfe628`, relay at main `5835cb6f`.
- Status: the scripts, evaluators, and this Phase 10 plan are on `main`, and
  `INC-MW-011` is baselined (`BL-MW-011-P12`, with `GAP-MW-038` deferred). The
  relay and verification cases are on `main`. Remaining items from the original
  plan: S1 AOSP build and smoke step, owner's expected-set decision for VLAN
  interfaces, and S2/S3 case captures.
