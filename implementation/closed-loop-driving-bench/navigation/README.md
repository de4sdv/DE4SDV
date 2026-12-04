# Navigation inputs of the closed-loop driving bench (S3, INC-DRIVING-001 slice 10b)

The bench used to feed the AutoE2E checkpoint zeros for its two navigation
inputs.  This directory builds the real ones:

* a **CARLA map** exported from the running simulator into AutoE2E's navigation
  map contract (JSON);
* a **route** between two points of that map, in the ICD section 9 format;
* a **C++ library** that renders the checkpoint's `map_context` (14 channels)
  and `route_mask` (2 channels) for an ego pose. It packs primitives exactly as
  upstream's `rasterizer.py` does (same order, channel, width, and level), once
  per map/route. It culls them to the pose window and fills map channels with a
  span rasterizer matching upstream per pixel. Output zeroing and route
  corridor stay in upstream's native renderer. `RenderReference` keeps the
  original pack-every-call path; the two are bit-identical;
* the **route provider** process that announces the route to the input activity
  every 500 ms of simulation time.

Upstream is pinned at `cb50764b8250a3c44ee5b79b87ba02c5a83b0c91`
(github.com/autowarefoundation/auto_e2e) and lives read-only in `.upstream/`.
Nothing upstream is modified; the native library is built with upstream's own
`Model/navigation/native/build.py`.

## Files

| File | What it is |
|---|---|
| `carla_map_export.py` | CARLA map → navigation map JSON (bench, needs `carla`) |
| `route_from_carla.py` | CARLA `GlobalRoutePlanner` route → ICD section 9 file (bench) |
| `carla_frame.py` | the CARLA ↔ map frame conversion, in one place |
| `nav_map_json.py` | map JSON ↔ upstream `NavigationMap`; route file reader |
| `autoe2e_bridge.py` | imports the pinned upstream modules read-only |
| `navigation_raster.{h,cpp}` | the C++ rasterizer library (no dependencies beyond libstdc++) |
| `route_provider.py` | the route provider process (UDP 127.0.0.1:47110, JSONL logs) |
| `parity_report.py` | per-channel C++ vs Python difference report (synthetic maps) |
| `tests/` | 115 tests (4 need the real map): exporters on a fake `carla`, parity, the route corridor, provider, layout |
| `tests/parity_sweep.cpp` | `Render` vs `RenderReference` sweep on a real map (`make parity`) |
| `tests/render_cost.cpp` | per-render wall clock on a real map (`make bench`) |
| `tests/render_profile.cpp` | the unoptimised path split into zero-fill / packing / native call (`make profile`) |
| `tests/fakes/` | fake `carla` and fake `agents.navigation.global_route_planner` |

## Build and test (local, no CARLA, no GPU)

```bash
cd implementation/closed-loop-driving-bench/navigation
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python numpy pytest
make all          # native rasterizer (as-is) + library + raster_cli + the probes
.venv/bin/python -m pytest -q tests
.venv/bin/python parity_report.py

# real map and route exported on the bench:
make bench && build/render_cost map.json route.json 500
make parity && build/parity_sweep --map map.json --route route.json --json
```

The real-map parity test (`tests/test_navigation_raster_real_parity.py`) runs
when `DE4SDV_NAVIGATION_REAL_MAP_DIR` holds `map.json` and `route.json`. It
skips otherwise because the export is a run artefact, not a repository file.

`make native` runs upstream's `build.py` unchanged. `make lib` compiles
`navigation_raster.cpp` and links `build/libnavigation_rasterizer.so` with
`-Wl,-rpath,'$ORIGIN'`, so both copy to S-CORE as-is.
Set `AUTO_E2E_ROOT` if the upstream clone is elsewhere and
`AUTO_E2E_NAVIGATION_RASTERIZER_LIBRARY` if the .so is elsewhere.

## On the bench, in order

```bash
# 1. map (once per simulator release, on the simulator host or where the wheel is)
python3 carla_map_export.py --host 192.0.2.10 --port 2000 --map Town10HD_Opt \
    --out /runs/$RUN/navigation/map.json

# 2. route between two spawn points (once per run)
python3 route_from_carla.py --host 192.0.2.10 --port 2000 \
    --start-spawn 0 --end-spawn 40 --map Town10HD_Opt \
    --out /runs/$RUN/navigation/route.json
#    or --start 12.5,-3.0 --end 210.0,88.0

# 3. the route provider, on the S-CORE host, started by the Launch Manager
python3 route_provider.py --route /runs/$RUN/navigation/route.json \
    --run-dir /runs/$RUN --carla-host 192.0.2.10 --carla-port 2000
#    fault injection (SC-DRIVING-003):  --stale-after-s 6   --empty-after-s 8
```

The input activity loads both files once and renders per step:

```cpp
using namespace de4sdv::driving::navigation;
NavigationRasterizer rasterizer;
std::string error;
rasterizer.LoadMap("/runs/$RUN/navigation/map.json", &error);    // once
rasterizer.LoadRoute("/runs/$RUN/navigation/route.json", &error); // once

std::vector<float> map_context;        // 14 * 450 * 300 floats, CHW
std::vector<std::uint8_t> route_mask;  //  2 * 450 * 300 bytes, CHW
rasterizer.Render(x_map, y_map, yaw_map, &map_context, &route_mask, &error);

RouteAnnouncement announcement;        // the newest datagram, payloads.h layout
const RouteValidity validity =
    rasterizer.EvaluateRoute(&announcement, simulation_time_s, route_mask);
// validity.corridor_present, validity.route_age_seconds, validity.stale,
// validity.empty, validity.cause  (kNone / kRouteStale / kRouteEmpty)
```

`Render` is `const` and allocation-free after the first call apart from the two
output vectors; one instance per step thread.

## The 16 channels, as upstream defines them

Geometry `autoe2e-bev-450x300-0p4m-v1`: 450 rows × 300 columns at 0.4 m/pixel.
Row 0 is at `x=+120 m` (front), row 449 at `x=-60 m`. Column 0 is at
`y=+60 m` (left), column 299 at `y=-60 m`; pixel centres put ego at `(299.5, 149.5)`.
Channel-major, row-major inside a channel.

| # | `MapChannel` | dtype | filled by |
|---|---|---|---|
| 0 | `DRIVABLE_AREA` | f32 0/1 | drivable lane polygons (one per lane: left boundary + reversed right) |
| 1 | `LANE_BOUNDARY` | f32 0/1 | lane side lines, 1 m wide (polyline distance test) |
| 2 | `LANE_CENTERLINE` | f32 0/1 | lane centre lines, 1 m wide |
| 3 | `INTERSECTION` | f32 0/1 | junction footprint polygons |
| 4 | `CROSSWALK` | f32 0/1 | `map.get_crosswalks()` closed rings, one polygon each |
| 5 | `STOP_LINE` | f32 0/1 | 1 m lines at the traffic lights |
| 6 | `STATIC_TRAFFIC_SIGNAL` | f32 0/1 | 2 m discs at the light positions |
| 7 | `TRAFFIC_DIRECTION_SIN` | f32 | `(sin θ + 1)/2` per lane segment, θ the lane's driving direction |
| 8 | `TRAFFIC_DIRECTION_COS` | f32 | `(cos θ + 1)/2` per lane segment, θ the lane's driving direction |
| 9 | `TRAFFIC_DIRECTION_VALID` | f32 0/1 | 1 where a direction is drawn |
| 10 | `KNOWN_MAP_AREA` | f32 0/1 | the map `bounds_enu_m` rectangle (always) |
| 11 | `ROAD_LEVEL` | f32 | `(level + 8)/16`; all zero for CARLA (no layered roads) |
| 12 | `ROAD_LEVEL_VALID` | f32 0/1 | zero for CARLA |
| 13 | `OVERLAPPING_LEVEL_AMBIGUITY` | f32 0/1 | zero for CARLA |
| R0 | `SELECTED_CORRIDOR` | u8 0/1 | route centre lines in a 3.5 m corridor, clipped behind x=-10 m |
| R1 | `DESTINATION` | u8 0/1 | 2 m disc at the route's destination |

Levels 11-13 stay zero because a CARLA map has no layered roads. The fields
still exist, and the loader honours `level` if a future export provides one.

## Frame conventions

CARLA's world is left-handed (x forward, **y to the right**, yaw clockwise).
The map frame is right-handed and the ICD fixes the conversion:
`x_map = x_carla`, `y_map = -y_carla`, `yaw_map = -yaw_carla`. The exporter
applies it to every point, heading, and boundary offset. The route file and ego
pose use the same frame; upstream's rasterizer rotates map points into ego frame
with `R(-yaw)`.

Two consequences worth knowing:

* The conversion mirrors the plane, so CARLA's left becomes the map frame's
  right. Primitive IDs keep the CARLA-side label as provenance. The rasterizer
  draws both sides into `LANE_BOUNDARY` and closes drivable polygons by the
  even-odd rule, so rasters ignore labels and winding.
* distances, widths and angle magnitudes are unchanged.

The map JSON's `frame` carries `frame_id = "carla:<map>"`, and
`provenance.frame_conversion` records the rule in the file itself.

## Route announcement (ICD section 9)

`route_provider.py` sends one 272-byte datagram to `127.0.0.1:47110`:

```
0   4  version         uint32   kInterfaceVersion = 1
4   4  corridorPoints  uint32   route waypoints; 0 means "no route corridor"
8   8  issueTime       double   simulation s of the newest world tick (frame * 0.1)
16  192 routeFile       char[192] absolute path, NUL-terminated
208 64  routeSha256     char[64]  exactly 64 hex chars (no room for a NUL)
```

`struct.pack("<IId192s64s")`; offsets are asserted against `payloads.h` in
`tests/test_route_provider.py` via `raster_cli --layout` (compiled against the
real header). The first tick announces at once, then every 0.5 s of simulation
time; `issueTime` is the triggering tick, not the scheduled instant. Simulation
time is always `frame * 0.1 s`, never CARLA's float stamp. Fault knobs are
measured from the first observed tick.

Logs (`<run_dir>/score/route_provider.jsonl`, ICD section 6): `start`, `config`
twice (provider and clock source), `fault.stale`, `fault.empty`, `error`, `stop`.
Also logs `out.route_announcement` per datagram with full payload and
`clocks {issueTime: simulation}` (`OBSERVABLES.md` row 025, VC-DRIVING-025).

## REQ-DRIVING-025 semantics in the library

`EvaluateRoute(announcement, now_simulation_s, route_mask)`:

* `corridor_present` — the rendered `SELECTED_CORRIDOR` channel has a pixel;
* `corridor_declared` — the announcement says `corridorPoints > 0`;
* `route_age_seconds` = `now - issueTime` (infinite when nothing was announced);
* `stale` — age > 1.0 s, or nothing announced yet;
* `empty` — no corridor pixel **or** the announcement declares 0 points;
* `cause` — `kNone`, else `kRouteEmpty` first and `kRouteStale` second.

An empty corridor is reported ahead of staleness: it is a definite condition,
while a stale route may only be late.  Both begin the stop response, so the
order only selects the reported cause (see the open question below).

## Render cost and why it is shaped this way

`render_cost` on the first real `Town10HD_Opt` export before the crosswalk fix
(aarch64 Cortex-A78AE, one `Render` per call, 500 renders). That 903 KB export
holds 168 centre lines, 336 boundaries, 168 drivable polygons, and 20
crosswalks. It also holds 9 junction polygons, 15 signals, 18657 points, and a
282-waypoint route:

| | p50 | p90 | p99 | max |
|---|---|---|---|---|
| before (pack every call, whole map to the native renderer) | 39.2 ms | 47.1 ms | 68.1 ms | 69.4 ms |
| after (`Render`) | 3.21 ms | 4.44 ms | **6.70 ms** | 7.6 ms |

A phase split of the old path (`render_profile`) put 98.5 % of a render inside
native `nav_render`. It measured 0.39 ms zero-fill, 0.24 ms packing, and
38.3 ms native. Inside that call, drivable polygons took 28.6 ms and
lane/direction lines took 8.5 ms. That used per-pixel `point_in_polygon` over
every vertex, per-pixel `hypot`, and one heap allocation per line segment.
Culling alone saved ~3 %: the 180 m × 120 m window covers much of the
~235 m × 219 m map. It keeps 312 of 900 primitives on average (min 73, max 659),
retaining the expensive primitives. Speed therefore comes from the fill itself:

* primitives are packed once at `SetMap`/`SetRoute` (0.24 ms per render saved,
  no per-call `std::vector` growth);
* an axis-aligned map-frame box inflated by stroke reach selects drawn
  primitives. They draw in upstream's packing order, preserving overlapping
  writes;
* polygons fill as spans: `point_in_polygon` toggles at each crossed edge, so
  sorted column crossings give inside row intervals. It uses the same crossing
  test, `x_intersection` expression, and writes;
* lines compare squared point-segment distances without per-pixel `hypot`,
  division, or per-segment allocation. Candidate pixels use stroke reach without
  upstream's +1 px slack, and the exact test decides each candidate;
* neither the outputs nor the scratch buffers are reallocated per call, and the
  buffers are not zero-filled twice.

Upstream never normalises over primitives, and `KNOWN_MAP_AREA` is an ordinary
4-point primitive. Thus no channel needs un-culled input because culled
primitives write no window pixels. Level channels (11–13) are read and written per
pixel by the same primitive that writes the mask.

## Test evidence (local, aarch64, no CARLA)

```
$ make all && .venv/bin/python -m pytest -q tests
111 passed, 4 skipped in 12.8s
$ .venv/bin/python parity_report.py
cases: 25, mismatched: 0
  map   DRIVABLE_AREA ... OVERLAPPING_LEVEL_AMBIGUITY   max abs diff 0   (all 14)
  route SELECTED_CORRIDOR, DESTINATION                  max abs diff 0   (both)
$ build/parity_sweep --map map.json --route route.json --json      # real map
{"poses":80,"route_poses":60,"random_poses":20,"mismatched_poses":0,
 "map_mismatch_pixels":0,"route_mismatch_pixels":0,
 "map_max_abs":[0,0,0,0,0,0,0,0,0,0,0,0,0,0],"route_max_abs":[0,0],...}
```

The parity tests compare arrays, not tolerances: float32 bit patterns and
uint8 pixels.  Coverage:

* 25 pose cases over a straight road, an L junction and a roundabout ring, each
  with and without a route (`parity_report.py`, `test_navigation_raster_parity.py`);
* the real map and route at 80 poses (60 route poses, 20 inside map bounds:
  4 edge, 2 junction centroids). Compared against `RenderReference`
  (`parity_sweep`) and upstream `NativeNavigationRasterizer.render`
  (`test_navigation_raster_real_parity.py`). A wider sweep of 200 route + 200
  random poses uses `--route-poses 200 --random-poses 200`;
* a level-carrying fixture, because the CARLA export has no road levels and
  channels 11-13 would otherwise stay untested (`test_navigation_raster_levels.py`);
* the route corridor against an expectation independent of the route reader:
  the route drawn as one line through all waypoints from geometry. Covers every
  synthetic case, road changes across wide joints, and single-waypoint road runs
  (`test_route_corridor.py`, `test_navigation_raster_parity.py`). Parity tests
  alone miss reader bugs because both paths receive the same lines;
* an exported map raster against an expectation independent of the export
  (`test_carla_export.py`): two end-to-end roads, one with a lane section
  lacking a 2 m sample. Exported from a fake matching LibCarla's sampling and
  lane ends, it must be drivable throughout with unbroken centre-line and
  direction channels across joints.

## What is untested without CARLA

Only testable on the bench (no aarch64 CARLA wheel, no GPU here):

1. `carla_map_export.py` against the real `carla` API: `generate_waypoints`,
   `get_topology`, `get_crosswalks` (beta in 0.9.16), traffic-light actors and
   `traffic.traffic_light` filtering. The fake exercises every code path with
   CARLA-shaped objects, not CARLA. The first `Town10HD_Opt` export (2026-11-09)
   showed two un-mocked shapes, fixed with tests on 2026-11-10:
   - `get_crosswalks` returns each crosswalk as a closed ring with its first
     point repeated at the end (16 rings of 5 points). Grouped by 4, they formed
     20 polygons up to 189 m long across crosswalks, covering 40 m ahead of the
     route start. The export now splits at each ring's closing point and drops
     unclosed runs (previously non-multiples of 4 produced one convex hull).
   - CARLA increases `s` along the reference line in every lane and faces
     waypoints along each lane's driving direction. Writing in `s` order
     reversed positive-ID lane directions in direction channels. The export now
     reverses lanes to match waypoint headings, drawing shared opposite-lane
     boundaries once.
   The fake now emits crosswalks and two-way lanes as CARLA does. The real
   export must be regenerated with this code.
   A third shape appeared on 2026-11-10: `generate_waypoints(2.0)` samples at
   `s = 0, 2, 4, ...` below road length. Every lane stopped up to 2 m short
   (128 of 168 lanes over one 0.4 m pixel short, median 1.0 m). `DRIVABLE_AREA`
   was 0 across ego's lane for 2–3 rows at 4 of 5 route joints. Since
   `carla_map_export_v2`, each lane spans exact start to end (see next section).
   Earlier maps record `carla_map_export_v1` in `provenance.adapter_version` and
   need re-exporting. The fake now matches LibCarla 0.9.16 sampling, pairing,
   and ends.
2. `route_from_carla.py` against the real `GlobalRoutePlanner` (the fake
   reproduces only `trace_route`'s contract).
3. Junction polygons: CARLA publishes no junction footprint, so the export is
   the convex hull of the junction's drivable lanes.  Its fidelity to the real
   junction is unmeasured.
4. Stop lines: CARLA publishes none; the export draws the lateral line through
   the waypoint under each traffic light.  Real stop-line placement is
   unverified.
5. `route_provider.py --carla-host`: `world.on_tick` cadence under the pacer,
   and whether announcements keep up when the pacer runs faster than real time.
6. End-to-end: CARLA route corridor covers driven path (REQ-DRIVING-007), and
   100 ms stop response of REQ-DRIVING-025 with the real agent.
7. Render cost on the S-CORE host: numbers above are this aarch64 host
   (Cortex-A78AE). The 100 ms planning budget leaves ~15x margin here; the x86
   host has more, though unmeasured. The cull linearly scans 900 primitives (no
   spatial index), and the fast path is our own rasterizer. Parity is proven
   over the sweeps above, not by construction. Run `parity_sweep` before trusting
   new map shapes (such as self-intersecting polygons or levels).

## Assumptions

* The map and route must share the same map name (`route.map == map.map_version`).
  Otherwise the route raster is zero per upstream's rule.
* One `NavigationMap` per run; `Level` is absent because CARLA 0.9.16 has no
  layered roads.
* Lane geometry comes from CARLA waypoints every 2 m and the per-waypoint
  `lane_width`; boundaries are offsets of the centre line, not CARLA data.
  Only lanes whose `lane_type` is `Driving` are exported (CARLA also samples
  sidewalks and bike lanes); a waypoint without `lane_type` is kept.
* Each lane in each section runs from exact start to end in its driving
  direction, meeting the next lane like upstream lanelets. The 2 m samples alone
  stop short of the far end (`generate_waypoints` steps `s = 0, 2, 4, ...`).
  That stops short at the end of `s`-aligned lanes and the start of
  opposite-direction lanes. From LibCarla 0.9.16 (`road/Map.cpp`, `client/Waypoint.cpp`):
  - the start is the first waypoint of the lane's `get_topology()` pair. CARLA
    places it at the driving-direction start of every drivable lane section, for
    either sign;
  - a lane entering another road ends where its road ends: the last waypoint of
    `next_until_lane_end`. That walks along the lane's driving direction to
    `s = length` or `s = 0`;
  - other lanes end at the second waypoint of the pair: the next lane section's
    continuation start, or the lane's own end. For a dead-end lane,
    `next_until_lane_end` walks to the end of the road.
  A lane section shorter than 2 m, which has no sample, is exported from its
  start and end.  A lane CARLA leaves out of `get_topology()` (it does so
  when it cannot place the end of a lane that leads nowhere) keeps its
  samples.  A waypoint that belongs to the next lane does not make its lane
  part of a junction.
* The route is fixed for the run; the provider does not re-read the file.
  If the file changes under a running provider, the announced SHA-256 no longer
  matches the content. The C++ library computes the loaded file's SHA-256, so
  a mismatch is detectable, though nothing compares them yet.
* The corridor draws one polyline per constant-`road_id` run, starting each run
  after the first at the previous run's last waypoint. Thus the corridor has no
  break at road transitions, matching upstream's shared-endpoint lanelets. CARLA's
  planner leaves 2–4 m between road waypoints, exceeding the 3.5 m corridor
  width. A run of one waypoint still makes a line, from the waypoint before it.
  A lane change inside one road is a single polyline. ICD A16 C2 counts
  (`waypointsInWindow`, `waypointsOnCorridor`) still count waypoints of runs
  with ≥ 2 waypoints once (`RouteData::centerlines`), matching VC-DRIVING-007.

## Contract and model notes

* **`payloads.h`, `RouteAnnouncement.routeSha256[64]`**: the comment above
  `kIdLength` says "NUL-terminated, truncated", but 64 bytes hold exactly 64
  hex characters, so this field cannot be NUL-terminated.  Proposed change:
  state it as "exactly 64 hex characters, not NUL-terminated", or widen to 65.
  Implemented as the former; the layout is byte-identical.
* **ICD section 9 has no map artefact**: the rasterizer needs the exported map,
  its identity, and the match rule. However, ICD fixes only the route file.
  Proposed addition to section 7/9: `<run_dir>/navigation/map.json`,
  its SHA-256 in the run record, and "a route whose `map` differs from the
  map's `map_version` renders no corridor".
* **ICD section 6 does not name the provider's log file**: using
  `<run_dir>/score/route_provider.jsonl`; propose fixing the name.
* **Model (MAP-DRIVING-ROUTE, `ScenarioRouteProvider`) says the route is "read
  ... at the start of the run and handed to the input activity"; the ICD adds a
  500 ms announcement stream.**  That is a refinement needed to make the 1 s age
  of REQ-DRIVING-025 observable, not a contradiction, but the model names no
  route protocol.  Proposed: add the announcement (identity, issue time,
  corridor count) as the candidate software contract message of
  `ScenarioRouteProvider.routeOut`.
* **Model says "a route the ego vehicle has left ... sets the input condition";
  the contract has no such signal.**  `kRouteStale`/`kRouteEmpty` cover age and
  emptiness only. Proposed: add a cause (such as `kRouteDeparted` when no
  corridor pixel is ahead of ego) or declare off-route out of bench scope.
* **REQ-DRIVING-025 is stated in simulation time**, so age must be judged per
  step against `issueTime`, never at datagram arrival. A 500 ms cadence plus a
  1 s limit leaves 0.5 s margin, and step granularity bounds detection to
  100 ms. The consumer, not the provider, owns that judgement.
