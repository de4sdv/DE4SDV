# E/E architecture: upstream provenance

These are the public sources that the E/E vehicle-network model and its
preceding baselines (`INC-EE-001` and `INC-EE-002`) read or use in their
System 2 benches. The `INC-EE-001` framing reads them for its gap on the zone
controller route. Physical E/E realization reads them for command-frame
transport. Verification uses them for the `INC-EE-001` and `INC-EE-002`
System 2 verification benches. No upstream implementation is vendored.
[bl-ee-001-p11.md](../../../../configuration-management/baselines/bl-ee-001-p11.md)
and
[ee-s2-20261129](../../../../implementation/ee-architecture-bench/evidence/ee-s2-20261129/README.md)
retain bounded verification evidence from the `INC-EE-001` System 2 bench.
[ee_verification.sysml](../verification/ee_verification.sysml) records
retained bounded verification evidence from the `INC-EE-002` System 2 bench
(`ee-timed-c2-20261206`). Neither evidence set is operational validation,
hardware timing, safety, or product-line admission.

## Vehicle time

The [Eclipse S-CORE time feature](https://github.com/eclipse-score/score/blob/v0.8.0/docs/features/time/index.rst)
assumes a central Ethernet follower and describes a fast-starting zonal
grandmaster. It excludes Ethernet-to-CAN bridging and CAN synchronization.
DE4SDV proposes the actuation zone as the source for both networks.
That placement and the local clock quality checks are design choices,
not evidence of an S-CORE deployment. The timed bench uses a central source.

## Zone controller route

Read for the framing of INC-EE-001 on 2026-11-17. The pages carry no revision
unless one is named here. They are the sources of the gap
`gapEEZoneRouteInVehicles` of the [framing model](ee_vehicle_network_system.sysml),
and each supports it only as far as its entry says.

- [AUMOVIO, zone control units](https://www.aumovio.com/en/solutions/vehicle-e-e-architectures/server-zone-architecture/zone-control-units.html),
  a supplier's product page. It names a zone control unit a "Local gateway
  within a physical zone with Ethernet backbone connection to vehicle server
  (HPC)". It lists suspension, a chassis function, among the real-time
  functions that such units run. It also names the "Ability to host critical
  x-Domain real-time functions" and "safety levels up to ASIL C and in future
  ASIL D". Supports: a zone controller as the gateway between the backbone and
  the sensors and actuators of its zone. It also supports real-time functions
  with a safety level on a zone controller. Does not support: a brake command
  on that route.
- [Texas Instruments, white paper on zone architectures](https://www.ti.com/lit/pdf/spry345),
  revision C (the document carries a copyright of 2024). Zone gateways
  distribute data to the sensors, actuators and ECUs of their zone and
  consolidate data for the central computing modules. A zonal module has
  peripherals such as CAN FD or LIN to reach smart sensors and actuators. It
  gives powertrain and chassis control stricter latency targets than audio. It
  states: "Transitioning of ADAS or power train and chassis control into the
  zone architecture may need more time." Supports: the topology of the
  increment. Weighs against: chassis commands on a zone route at the time of
  the paper.
- [Aptiv and Excelfore, wheel sensor data in a zonal architecture](https://standards.ieee.org/wp-content/uploads/import/documents/other/eipatd-presentations/2021/d1-15.pdf),
  slides of an IEEE Standards Association event of November 2021. Of the
  systems of that time the slides say: "Currently ALL wheel speed sensors
  connect DIRECTLY to the ABS/ESP ECU". Their concept wires the wheel speed
  sensors to the zone controllers. For each sensor pulse, it sends a packet
  over time-sensitive Ethernet to a central controller. It draws the "Brake
  Actuators separate from the Zone Controllers". The slides report a test of
  the concept. Supports: wheel speed pulses on a zone route as a concept, not
  as practice in vehicles. Weighs against: the brake command on a zone route.
- [General Motors engineering, Ethernet backbone](https://engineering.gm.com/home.detail.html/Pages/news/us/en/engineering/2026/jul/0722-ethernet-backbone-reshapes-vehicle-architecture.html),
  a blog post of July 2026. Zonal architectures aggregate input and output by
  location and "use the network backbone to connect that I/O to compute
  resources." The post states a plan for a centralized architecture in 2028,
  first on the Cadillac ESCALADE IQ, not a vehicle in production. It says that
  in that architecture "systems including propulsion, steering, braking,
  infotainment, and safety" are connected through the Ethernet backbone. It
  does not say whether the brake command passes through a zone controller.
  Supports: a central computer that reaches the input and output of its zones
  over the backbone, and braking on the backbone as a plan.

No source read shows a production vehicle whose brake command passes through a
zone controller. The framing therefore takes that route as a candidate beside
a direct link and judges both.

## Frame transport

Read for phase 8 of INC-EE-001 on 2026-11-26. It is the source of the
IEEE 1722 packet of the
[E/E realization](ee_vehicle_network_physical_ee_realization.sysml), and supports
it only as far as this entry says.

- [AUTOSAR, the IEEE 1722 transport layer of the classic platform](https://www.autosar.org/fileadmin/standards/R23-11/CP/AUTOSAR_CP_SWS_IEEE1722TransportLayer.pdf),
  release R23-11. It transports "encapsulated bus frames (ACF_CAN,
  ACF_CAN_BRIEF and ACF_LIN)" over an IEEE 1722 stream. An ACF_CAN message is
  a "Controller Area Network (CAN)/CAN with Flexible Data-Rate (CAN FD)
  message". Supports: one CAN FD frame carried whole inside an IEEE 1722
  packet on the backbone. Does not support: any claim on the timing of that
  transport or on the detection parts.

## Command source

The source of the driving command on the central computer is the one of the
earlier increments. It is the driving command that the driver-assistance
increment gives over the Eclipse S-CORE path. Its upstream sources and the
revisions read are in the [driving upstream record](../../features/driving/upstream.md).
This increment reads no further upstream code for it.

## Verification bench

Recorded for Phase 10 of `INC-EE-001` (`2026-11-30`) and `INC-EE-002`
(`2026-12-06`). These entries record the upstream tooling and middleware used
by the System 2 verification benches in
[`implementation/ee-architecture-bench/`](../../../../implementation/ee-architecture-bench/README.md)
(`ee-s2-20261129`) and
[`implementation/ee-network-timing-bench/`](../../../../implementation/ee-network-timing-bench/README.md)
(`ee-timed-c2-20261206`). They are not System 1 production selections.

- [vxedge](https://vxedge.dev) ([control plane](https://github.com/vxedge/vxedge),
  [documentation](https://github.com/vxedge/docs)),
  manifest schema `vxedge.io/v1` and CLI binary version `0.30.0` (Apache-2.0
  code / CC BY 4.0 documentation as stated on `vxedge.dev`). The archived
  `INC-EE-001` record sits in
  [`bl-ee-001-p11.md`](../../../../configuration-management/baselines/bl-ee-001-p11.md)
  and at tag `baseline/pre-mbple-consolidation-2026-12` (`1ff71fdc`). Its
  archived SysML model held version `0.30.0`, and `generate_ee_bench_artifacts.py`
  projected `vehicle.yaml` and `parts.yaml` on demand. Supports: offline
  `vxedge manifest validate` schema validation (exit code 0 in campaign
  `ee-s2-20261129`). Does not support: any claim that `vxedge vehicle up`
  launches the bench containers, or any System 1 runtime claim. The bench
  runner launches the four rootless Podman containers directly. Availability
  note (2026-11-30): the control-plane repository answered HTTP 404 when
  checked at 23:49 UTC on 2026-11-29. It answered HTTP 200 again on 2026-11-30
  (public, Apache-2.0, tag `v0.35.0` observed on 2026-11-30). `ee-s2-20261129`
  used the `0.30.0` binary installed on the test host. The INC-EE-002 framing
  read the [vxedge collaboration page](https://vxedge.dev/collaborate/) on
  2026-11-30. That page lists TSN gateway shaping (802.1Qbv/Qav and gPTP) and
  closed-loop autonomy as open problems rather than shipped capabilities. For
  `INC-EE-002` Phase 10 (`ee-timed-c2-20261206`, recorded on 2026-12-06) and
  the living E/E verification model,
  [`ee_verification.sysml`](../verification/ee_verification.sysml)
  (`eeBenchRuntimeTopology`) holds schema `vxedge.io/v1` and CLI version
  `0.35.1`.
  [`generate_ee_timed_bench_artifacts.py`](../../../../scripts/generate_ee_timed_bench_artifacts.py)
  projects `vehicle.yaml` and `parts.yaml` on demand. `vxedge 0.35.1 manifest
  validate` exited 0 on those manifests. Live execution ran native C++20
  binaries in isolated Linux `ip netns` namespaces, not `vxedge vehicle up`
  containers.
- Eclipse S-CORE `mw::com` (`score_communication` `0.6.0` and `score_baselibs`
  `0.2.17`, overlaid via the `inc_someip_gateway` workspace recorded in
  [`BUILD.bazel`](../../../../implementation/ee-architecture-bench/BUILD.bazel),
  [`implementation/ee-network-timing-bench/BUILD.bazel`](../../../../implementation/ee-network-timing-bench/BUILD.bazel),
  and [`ee_verification.sysml`](../verification/ee_verification.sysml)).
  Supports: the central-computer command boundary between the command replayer
  and the central network gateway daemon in both E/E System 2 benches.

## Upstream contact

DE4SDV has contacted no author of the zone-route, AUTOSAR or Eclipse S-CORE
sources listed above about INC-EE-001 or INC-EE-002.

On 2026-11-30, the project owner wrote to the vxedge contact
(`hello@vxedge.dev`). The message described DE4SDV's SysML v2-projected E/E
architecture bench (`implementation/ee-architecture-bench/`), gated by
`vxedge 0.30.0 manifest validate`. It noted the overlap between `INC-EE-002`
and the open problems listed on `vxedge.dev/collaborate/`. Specifically, it
cited Ethernet timing and traffic shaping under competing load, and later
closed-loop driving. It also offered to compare notes asynchronously. This
record states only what went out on that date and does not follow replies.

No endorsement, review or rights clearance by any upstream author or project
is asserted.
