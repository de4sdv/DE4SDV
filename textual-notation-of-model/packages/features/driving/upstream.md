# Driving: upstream provenance

These are inspection anchors of the driving increments, not an adopted
dependency set or an execution manifest. No upstream implementation is vendored.
The VisionPilot section and the statements about VisionPilot belong to
INC-DRIVING-002; the rest of the record belongs to INC-DRIVING-001.

## AutoE2E

Inspected source: [Autoware Foundation AutoE2E](https://github.com/autowarefoundation/auto_e2e/tree/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91),
commit `cb50764b8250a3c44ee5b79b87ba02c5a83b0c91`.

Relevant inspected surfaces:

- [Runtime input/output contract](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Model/README.md).
- [Speed-benchmark constructor and timed path](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Model/speed_benchmark/speed_benchmark.py).
- [Released-model AlpaSim integration](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Model/plugins/alpasim_driver/README.md).
- [Checkpoint repository](https://huggingface.co/AutowareFoundation/auto_e2e).
  This is a discovery location, not an immutable checkpoint selection.

Phase 5 inspected surfaces, for the requirements derived from the needs:

- [Camera tiles and history](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Model/reactive_training_contracts.py).
- [Navigation raster geometry and rates](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Model/navigation/geometry.py).
- [Ego-motion history](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Model/data_parsing/kit_scenes/egomotion.py).
- [Control contract of the plan](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Tools/trajectory_visualization/kinematics.py).

Inspected for the history amendment of 2026-11-09, on the ego-motion history the
checkpoint takes in the closed loop:

- [Closed-loop results](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/experiment/closed-loop/RESULTS.md).
- [Closed-loop replay check](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/experiment/closed-loop/replay_driver.py).

Inspected for the route decision of 2026-11-10, on whether the route steers the
plans:

- [Route-conditioned planner model](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Model/model_components/reactive_e2e.py).
- [Route-conditioning evaluation](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Academic_Paper/AutoE2E_Route_Conditioned/paper_en.md).

The speed benchmark and released-checkpoint driver do not establish the same
configuration or timed scope. The existing simulator integration is AlpaSim;
a CARLA adapter and target-hardware evidence remain new work.

Before adopting a runtime configuration, record the immutable checkpoint
revision/digest, constructor/backbone, precision, camera geometry/resolution,
image and ego-motion history, output interpretation, and exact timed scope.
Source-code license, checkpoint terms and source-data terms are separate.

## CARLA

Inspected during framing: [CARLA](https://github.com/carla-simulator/carla/tree/2466fff9c0671f02c198fc606f398a4b7d12fda9),
commit `2466fff9c0671f02c198fc606f398a4b7d12fda9`, on the branch `ue58-dev`.
It was read for the framing. It is not the build that the
[closed-loop driving bench](../../../../implementation/closed-loop-driving-bench/README.md)
runs.

The bench runs release 0.9.16: tag
[`0.9.16`](https://github.com/carla-simulator/carla/tree/0.9.16), commit
`294096eb1c38eabf246e4f3a9cdab704e33a7f4c`, cut from the branch
`ue4/0.9.16`. That commit is not an ancestor of the inspected one. DE4SDV
names the release and records no digest of the installed package. Each run
record carries the version that the simulator server reports, as
`simulatorBuild`.

The driver-assistance bench of INC-DRIVING-002 runs CARLA 1.0 on Unreal Engine
5.8 instead (the simulator decision of 2026-11-15 in [its
realization](../../shared-assets/adas-ad/driver_assistance_physical_software_realization.sysml)). It uses
commit
[`14ac3b1a502da45a44506cb2ed82ab800f1baf4c`](https://github.com/carla-simulator/carla/tree/14ac3b1a502da45a44506cb2ed82ab800f1baf4c)
of the branch `ue58-dev`, two commits after the tag
[`1.0`](https://github.com/carla-simulator/carla/tree/1.0)
(`a1770de89a6b93cda10b03f6eabb2a7a4ffb0f1d`), and a descendant of the inspected
commit. The server and the client built from it report the version
`1.0-14ac3b1a5`. The build is CARLA's weekly package for Linux of 2026-11-15,
`CARLA_UE5_Weekly.tar.gz`: 14,096,474,749 bytes, SHA-256
`2e45cc695a2b570a5a4dec3cc127b43f5a4b6bd99abb1e8716cf9ac063c94cca`. CARLA
replaces that download every week and had published no package of 1.0 on
2026-11-15, so DE4SDV keeps a copy of this one. The client library is built as
C++20
([`CMake/Common.cmake`](https://github.com/carla-simulator/carla/blob/14ac3b1a502da45a44506cb2ed82ab800f1baf4c/CMake/Common.cmake#L5-L6),
lines 5 and 6), and the package has no `vehicle.lincoln.mkz_2020`.

The documented Autoware end-to-end example concerns VAD, not proof of an
AutoE2E connector. The bench's
[interface control document](../../../../implementation/closed-loop-driving-bench/interfaces/ICD.md)
gives the simulator host, the route and the vehicle configuration with its
steering interpretation. The
[world side](../../../../implementation/closed-loop-driving-bench/world-side/README.md)
sets up the camera rig.

## Eclipse S-CORE FEO

Inspected source: [eclipse-score/feo](https://github.com/eclipse-score/feo/tree/313b3d849c17881d3a11b6bf62aa2afab6565ef0),
release v1.0.5, commit `313b3d849c17881d3a11b6bf62aa2afab6565ef0`.

Phase 8's amendment of 2026-11-09 consumes it with one DE4SDV patch that adds
an event trigger to the scheduler. The trigger runs one chain per camera frame,
takes the newest frame, and counts the skipped frames. The release's scheduler is timer-paced only,
and its topics are Rust-only. The patch and the eight module overrides that
let it build beside reference_integration v0.10.0 are DE4SDV's to keep; no
FEO source is vendored. [Upstream contact](#upstream-contact) says what
DE4SDV has put to the FEO maintainers about the trigger.

## Changes over the AutoE2E pin

The planner of phase 8 runs the checkpoint at `cb50764b` on PyTorch with
DE4SDV's kernel changes, which alter rounding only. They are DE4SDV changes
over the pinned revision, not an upstream release.
[Upstream contact](#upstream-contact) says what DE4SDV has told the AutoE2E
maintainers about them.

The input activity gives the checkpoint the ego-motion history with yaw rate
and curvature as zero (owner decision of 2026-11-09, GAP-DRIVING-010).
Upstream's closed-loop results at the pin trace the checkpoint's divergence to
its own yaw history fed back in the closed loop. Those results name zeroing
those two columns as a check without retraining. DE4SDV adopts that check as a bounded
deviation of its own; upstream presents it as a check, not as a supported
configuration.

## Existing DE4SDV integration

The framing was started from repository commit
`954c80da4cfc95f849eaaa8db8847acf34e4629f`.

- [S-CORE/AAOS bench](../../../../implementation/score-broker-path-bench/README.md).
- [Platform-software living root](../../shared-assets/platform-software/platform_software_system.sysml).
- [Existing product-line scope decision](../../../../docs/architecture-decisions/0014-ratify-initial-aebs-product-line-scope.md).

These are reuse/boundary references. Existing AEBS observations do not prove
trajectory transport, AutoE2E actuation or the new timing target. No previous
increment's result is reclassified by this framing.

## VisionPilot

Read for the framing of INC-DRIVING-002 on 2026-11-13:
[Autoware Foundation VisionPilot](https://github.com/autowarefoundation/vision_pilot/tree/014e0e7a56ee8e597c2cab8175233f74edd9b856),
commit `014e0e7a56ee8e597c2cab8175233f74edd9b856` of the branch `main`, with
an [Apache-2.0 licence file](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/LICENSE).
Its release tag `v1.2` is commit `9a96c3e771f9e79e91b6ccfcbf2ce860530024c8`,
an ancestor of the inspected commit. Which revision a bench runs is a decision
of phase 8. DE4SDV has built and run nothing of this project, and vendors
nothing of it.

What the framing's gaps rest on, at the inspected commit:

- [Application loop](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/app/vision_pilot.cpp):
  one process that reads the camera image and the vehicle speed and writes a
  steering and an acceleration command.
- [Warning and braking decision](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/safety_guardian/planning/src/planning.cpp):
  the forward-collision warning and the emergency braking are two ranges of
  the acceleration that the
  [speed planner](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/safety_guardian/planning/src/longitudinal_planning.cpp)
  returns. The code has no emergency function apart from that planner.
- [Vehicle interface](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/sensing/vehicle_interface/include/vehicle_interface/vehicle_interface.hpp):
  it carries no warning. The warnings go to the application's
  [visualization](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/visualization/src/visual_interface.cpp)
  and to its
  [data log](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/logging/src/logger.cpp),
  each only when the
  [application configuration](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/config/vision_pilot.conf)
  switches it on. In the inspected commit that file switches the visualization
  on and the data log off.
- [Closed-loop simulator path](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/Simulation/CARLA/ROS2/README.md):
  CARLA 0.9.16 over ROS 2.
- [Safety element out of context, draft](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/Functional_Safety/SAFETY_ELEMENT_OUT_OF_CONTEXT.md):
  it lists warning requests among the outputs of the element.
- A search of every text file of the inspected commit found no S-CORE launch
  manager, communication library, or FEO. The commit holds no binding to
  Eclipse S-CORE communication and no S-CORE supervision.
- The README of the object-detection network,
  [AutoSpeed](https://github.com/autowarefoundation/auto_speed/tree/b62e55b93ba728787cb1152347463030443634c4)
  (commit `b62e55b93ba728787cb1152347463030443634c4`, Apache-2.0 licence
  file), says that the AutoSpeed 2.0 network is trained on the OpenLane
  dataset. DE4SDV has not checked that the weights in the application's
  repository are the ones that this README describes. DE4SDV has not read the
  terms of the weights or of that dataset.

Read for the classification of INC-DRIVING-002 on 2026-11-14, at the same
commit:

- [Vehicle interface implementations](https://github.com/autowarefoundation/vision_pilot/tree/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/sensing/vehicle_interface/src):
  the CAN implementation is a placeholder that reads a speed of zero and writes
  nothing. The application pairs this CAN implementation with its live camera
  source. The file implementation writes nothing either. Only the build with
  the ROS 2 interface carries the steering and the acceleration to a vehicle.

Read for the requirements of INC-DRIVING-002 on 2026-11-14, at the same
commit. The rationales of the requirements cite these files by file name and
line:

- [VisionPilot/app/vision_pilot.cpp](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/app/vision_pilot.cpp#L59-L185):
  lines 59 to 64 build the ROS 2 interfaces. In a build without ROS 2, lines 65
  to 78 choose the source of camera image and speed from `source.mode` at run
  time. Line 138 lets a pass of the loop plan only when the inference gives a
  result. In such a pass, line 157 plans and line 174 writes the steering and
  the acceleration. Lines 177 to 185 pass the plan to the visualization and to
  the data log, each when it is switched on.
- [VisionPilot/modules/safety_guardian/planning/src/planning.cpp](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/safety_guardian/planning/src/planning.cpp#L113-L121):
  lines 113 to 121 add the forward-collision warning to the plan for a planned
  acceleration from -5.0 to -3.0 m/s². Those lines add the emergency braking to
  the plan for a planned acceleration below -5.0 m/s².
- [VisionPilot/modules/safety_guardian/planning/src/longitudinal_planning.cpp](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/safety_guardian/planning/src/longitudinal_planning.cpp#L13-L36):
  lines 13 and 14 lower the speed limit in curves. Line 34 adds the
  car-following term only while an object in the path is tracked. Line 36
  returns the configured acceleration times one less the free-road term and the
  car-following term. Both terms are zero or more, so the result is at most the
  configured acceleration.
- [VisionPilot/config/vision_pilot.conf](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/config/vision_pilot.conf#L20):
  line 20 sets a speed limit of 33.3 m/s.
- [VisionPilot/modules/middleware_interfaces/ros2_interface/vehicle_ros2_interface/src/vehicle_ros2_interface.cpp](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/middleware_interfaces/ros2_interface/vehicle_ros2_interface/src/vehicle_ros2_interface.cpp#L25-L26):
  lines 25 and 26 create its only two publishers, for the steering and the
  acceleration.
- [VisionPilot/modules/sensing/vehicle_interface/src/can_interface.cpp](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/sensing/vehicle_interface/src/can_interface.cpp#L4-L12):
  lines 4 to 8 return a speed of 0.0. Lines 10 to 12 take the steering and the
  acceleration in a function with an empty body.
- [VisionPilot/modules/sensing/vehicle_interface/src/file_interface.cpp](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/sensing/vehicle_interface/src/file_interface.cpp#L37-L61):
  lines 37 to 57 return the next speed read from a file. Lines 59 to 61 take
  the steering and the acceleration in a function with an empty body. The
  camera source has a file of the same name in another folder.

Read for an amendment of the framing and the operational context of
INC-DRIVING-002 on 2026-11-15, at the same commit:

- [Documentation index](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/github-io/docs-index.md):
  it lists the application's driver-assistance functions, among them an
  intelligent speed assist that uses speed-limit map data and a single-lane
  hands-free highway autopilot. It declares the hands-free mode only for
  highways and motorways with clearly marked lane lines, in fair weather and
  visibility, at up to 70 mph. That declaration also requires staying away from
  construction zones and roadwork, with a human driver supervising the
  hands-free mode at all times.

Read for the physical and software realization of INC-DRIVING-002 on
2026-11-15, at the same commit. Phase 8 takes that commit for the bench with
the DE4SDV S-CORE interface module. The branch `main` was still at that commit
on that day. The model cites these files by file name and line:

- [Longitudinal fusion](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/safety_guardian/fusion/include/fusion/longitudinal_fusion.hpp#L13-L41):
  lines 13 to 18 give the closest object in the path with its distance and
  velocity, negative while it approaches. Line 40 gives a nominal step of 0.10
  s.
- [Inference pipeline](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/models/src/inference.cpp#L150-L208):
  lines 152 to 154 keep the previous and the current processed frame, and
  lines 206 and 207 update the fusion without a step.
- [Camera interface](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/sensing/camera_interface/include/camera_interface/camera_interface.hpp#L18):
  line 18 returns the newest image alone.
- [Vehicle interface for ROS 2](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/middleware_interfaces/ros2_interface/vehicle_ros2_interface/src/vehicle_ros2_interface.cpp#L64-L68):
  lines 64 to 68 publish the steering that the loop writes as it is.
- [Common types](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/common/include/common/types.hpp#L26-L38):
  lines 26 to 38 declare the warnings and the plan, an acceleration, a
  steering sequence and a list of warnings.
- [Configuration reader](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/config/src/vision_pilot_config.cpp#L117-L146):
  lines 117 to 146 read the provider, the precision, the speed limit, the
  visualization switch and the data-log switch from the configuration.
- [Configuration](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/config/vision_pilot.conf#L11-L17):
  line 11 sets the provider to cuda and line 17 the precision to fp32.
- [Engine](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/engine/src/onnx_engine.cpp#L32-L76):
  lines 32 to 46 create the session for the configured provider, cpu, cuda or
  tensorrt, and refuse any other. Lines 63 to 76 create the CUDA session with
  ONNX Runtime's CUDA execution provider on the configured device.
- [Simulator setup](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/Simulation/CARLA/ROS2/src/carla_bridge_bringup/scripts/config_carla.py#L192-L240):
  lines 192 to 240 run the simulator in synchronous mode with a fixed step of
  0.1 s.
- [Simulated vehicle and camera](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/Simulation/CARLA/ROS2/config/carla916.json#L2-L15):
  line 2 names the vehicle, `vehicle.lincoln.mkz_2020`. Lines 5 to 15 attach one
  RGB camera of 1920 by 1280 pixels with a field of view of 50 degrees.
- [Simulator control publisher](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/Simulation/CARLA/ROS2/src/carla_control_publisher/carla_control_publisher/carla_control_publisher_node.py#L43-L54):
  lines 43 to 54 drive the simulated vehicle by an Ackermann control. The
  desired speed is the current speed plus twice the planned acceleration, not
  below zero. The control also sends the planned acceleration, the steering
  angle, and a jerk of 10.0 m/s³. Line 49 gives the steering to the Ackermann
  control's steering angle without a change.
- The [Python API reference of CARLA 1.0](https://github.com/carla-simulator/carla/blob/14ac3b1a502da45a44506cb2ed82ab800f1baf4c/Docs/python_api.md#carlavehicleackermanncontrol)
  at the commit the bench runs lists the fields of the simulator's Ackermann
  control. Those fields match the
  [Python API reference of CARLA 0.9.16](https://github.com/carla-simulator/carla/blob/0.9.16/Docs/python_api.md#carlavehicleackermanncontrol)
  that upstream's simulator path runs. They are steer in rad (positive to the
  right), steer_speed in rad/s, speed in m/s, acceleration in m/s², and jerk in
  m/s³. Each field has a default of 0.0.
- [The simulator's ROS 2 Ackermann subscriber](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/ros2/subscribers/AckermannControlSubscriber.cpp#L12):
  in CARLA 0.9.16, line 12 sets the control's steer to the message's steering
  angle.

Read for an amendment of the physical and software realization of
INC-DRIVING-002 on 2026-11-17, at the same commit. The model cites these files
by file name and line:

- [Application loop](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/app/vision_pilot.cpp#L174-L185):
  line 174 writes the steering and the acceleration. When the visualization is
  switched on, lines 176 to 181 draw it in the loop onto the cropped and
  resized image of the networks. In that case, those lines hand the drawn image
  to the data log. When the data log is switched on, lines 184 and 185 write
  that drawn image.
- [Visual interface](https://github.com/autowarefoundation/vision_pilot/blob/014e0e7a56ee8e597c2cab8175233f74edd9b856/VisionPilot/modules/visualization/include/visualization/visual_interface.hpp#L56-L89):
  lines 56 to 89 declare the interface of the application's visualization.
  Lines 77 to 82 declare the function that draws a visualization frame from the
  image, inference result, plan, speed, and speed limit.

## Android SDV display safety

Read for the alternative `ALT-DRIVING-HARWARNING-001` of the physical and
software realization of INC-DRIVING-002 on 2026-11-17. The inspection used
commit `951af0fd` of the display safety project, the head of its branch
`android17-release`:

- [Vehicle data catalog](https://android.googlesource.com/platform/packages/services/display_safety/+/951af0fd68b691a69bab68542c981291ad4cf1c3/service/vehicledata/sdv_vehicledata_catalog_v1/vehicledata_system.vsidl):
  the publisher of the telltale status has 21 topics, from the oil pressure to
  the emergency light; none is a collision warning.
- [User interface model](https://android.googlesource.com/platform/packages/services/display_safety/+/951af0fd68b691a69bab68542c981291ad4cf1c3/reference/harry-app-core/src/ui/model.rs):
  the reference application binds the telltale symbols of its design, from the
  seatbelt to the turn signals; none is a collision warning.
- [Chimes](https://android.googlesource.com/platform/packages/services/display_safety/+/951af0fd68b691a69bab68542c981291ad4cf1c3/service/harry-prebuilt/data/assets/sdv/config/harry-chimes-config.json):
  the reference configuration has three chimes, an alert, a welcome sound and a
  seatbelt alert; none is a collision warning.
- [Display safety](https://source.android.com/docs/automotive/sdv/display-safety),
  the page of 2026-09-24: the High Availability Renderer draws the
  safety-relevant and regulatory elements of the cluster display in SDV Media.
  Google provides reference implementations that carmakers customize.

## Questions requiring upstream engagement

AutoE2E:

- Which released checkpoint/configuration is supported for camera-based
  closed-loop inference, and what target-hardware timing is actually measured?
- Which temporal/camera geometry and control-output interpretation must a CARLA
  adapter preserve, and which domain-shift limitations are known?
- Which loading path is authoritative for closed-loop use? Is it replaying the
  configuration the checkpoint records, as the AlpaSim driver plugin does, or
  rebuilding it from the training stage
  ([inference pipeline](https://github.com/autowarefoundation/auto_e2e/blob/cb50764b8250a3c44ee5b79b87ba02c5a83b0c91/Platform/pipelines/inference.py))?
- Which measured latency applies to the 512 by 512 input form, since the
  published speed-benchmark rows measure 256 by 256?
- Which checkpoint/data terms permit the intended use and evidence distribution?
- Is a zeroed yaw-rate and curvature history the intended way to drive
  `nuplan-epoch-5` in the closed loop? Is a checkpoint or driver without this
  feedback planned? The readiness probe reproduced the divergence in CARLA
  and the effect of the zeroed history.
  [Upstream contact](#upstream-contact) says what DE4SDV has posted in the
  upstream thread on this divergence.

VisionPilot:

- Which revision and which configuration does the project support for a
  closed-loop run in the simulator?
- Is an emergency function apart from the speed planner planned?
- The safety draft lists warning requests among the outputs of the element. Is
  an output of the warnings planned apart from the visualization and the data
  log?
- Which camera geometry and calibration does a simulated camera have to keep
  for the distance estimate to hold?
- Which terms of the weights and of their training data permit the intended
  use and the publication of results?

## Upstream contact

DE4SDV posted three times in the upstream repositories on 2026-11-11, each
time on the owner's word:

- [Issue 124 of FEO](https://github.com/eclipse-score/feo/issues/124) states
  the need for one task chain per set of camera images. It shows the scheduler
  change as a diff and calls it an experiment, not a proposal for the final
  shape. It asks whether an event trigger is planned and whether a pull
  request would be accepted.
- [Issue 243 of AutoE2E](https://github.com/autowarefoundation/auto_e2e/issues/243)
  reports the inference time measured with the released code and with
  DE4SDV's changes, and describes the changes without their code. It asks
  whether speed work is planned and whether a pull request would be taken.
- A [comment on issue 221 of AutoE2E](https://github.com/autowarefoundation/auto_e2e/issues/221#issuecomment-6787293503)
  addresses the upstream thread on the yaw-history divergence. It reports the
  bench's closed-loop results with the yaw-rate and curvature history zeroed,
  and a route experiment.

On 2026-11-12, on the owner's word, DE4SDV posted a
[comment on issue 1430 of S-CORE communication](https://github.com/eclipse-score/communication/issues/1430#issuecomment-6832871010).
That upstream thread covers a process that aborts when it destroys a subscribed
proxy. The middleware model records that defect as GAP-MW-041; on this bench it
is the core dump of gatewayd at the stop of a run. The comment reports DE4SDV's
unreviewed feasibility runs of 2026-11-03 with a change proposed in a pull
request of that project. Those runs tested the SOME/IP gateway at f30d5668 with
communication 0.6.0. Without the change, 34 of 34 stops of a subscribed
gatewayd ended with SIGABRT. With the change, 34 of 34 stops ended with exit
code 0. When the comment was posted, the pull request was not merged; the pins
of the bench do not carry the change.

On 2026-11-22, on the owner's word, DE4SDV posted a
[comment on pull request 427 of VisionPilot](https://github.com/autowarefoundation/vision_pilot/pull/427#issuecomment-7074513876):
the upstream comment decision of 2026-11-22. DE4SDV had ported two fixes of
that pull request onto the pin as the bench candidate `pr427`
([patch 0004](../../../../implementation/driver-assistance-bench/score-interface/candidates/pr427/0004-de4sdv-port-of-upstream-pr427.diff)).
Those two fixes cover the closing speed and the AutoDrive-only rule for the
closest in-path object (CIPO). The comment reports the runs with a stationary
vehicle ahead (SC-DRIVING-012, two runs per speed) from two sessions. One is
the judged session S1 (session `20261121T014447Z`, VisionPilot at `014e0e7a` as
pinned). The other is session `20261121T194115Z` of the same bench with those
two fixes. From VisionPilot's own `plan:` log line, the comment reports that
the build with the fixes brakes, then loses its CIPO close to the vehicle. That
build then commands its free-road acceleration up to the contact, and the
pinned build loses the CIPO at a similar gap. The comment also reports one run
per build with a moving vehicle ahead. It notes that the car and camera of the
bench match upstream's own CARLA rig. That rig mounts the camera of
`carla916.json`, converted as its `config_carla.py` does, on
`vehicle.lincoln.mkz`. This matches the CARLA 1.0 rig of pull request 474 of
VisionPilot. It states its limits: simulation only, each result one run, the
dropped camera images, the shortfall of the simulated actuation, and no
compliance claim. These are measurements: S1 stays the evidence of record, and
the session with the fixes has no desk record and is no evidence of
INC-DRIVING-002.

The comment asks whether the CIPO is expected to be lost at that range. It also
asks what the planner with the fixes should do when a CIPO this close is lost.
It offers the run records or a separate issue. It does not show the draft of
the warning output or the interface seam that the upstream contact decision of
2026-11-18 names for the maintainers. It holds no video and no question on the
terms of the network weights or of their training data. It makes no claim of
rights clearance or endorsement. When the comment was posted, the pull request
was a draft and not merged.

DE4SDV has opened no pull request in any of these repositories. This record
states what DE4SDV sent. It follows neither the replies, nor whether a thread
is open, nor whether a pull request there is merged. No compatibility
endorsement, adoption approval or rights clearance is asserted. Each further
message to maintainers remains an owner-authorized action.
