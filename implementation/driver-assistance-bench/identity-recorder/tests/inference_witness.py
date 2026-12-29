"""Capture or review the six decisions of the isolated VisionPilot CPU experiment."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
RECORDER = HERE.parent
BENCH = RECORDER.parent
ROLES = ('autodrive', 'autosteer', 'autospeed')
PIN = '014e0e7a56ee8e597c2cab8175233f74edd9b856'
SCHEMA = 'visionpilot-cpu-probe/1'
# Test oracle: the four Git blobs at PIN, not a second product configuration.
WEIGHTS = {
    'autodrive': '196a82289ba7d96f574cc4dfa8815dadb9f104397c7c2bec7c98333e5ee8762d',
    'autosteer': '770d26f431467bbcc7fe3e794411cac36d8dfbd1658e4eb4a37d48342db7cbf6',
    'autospeed': 'adff7dd9fa9c2d306d9228a87edcf2ae256edbdc9e4b9541fd471880aa5c1451',
    'replacement': '7bef4ae9cb1fadd213c747198d6ccc93372e03aa6c263144c5cf75919bf6a607',
}
# (frame, previous update, visible replacement, live AutoSteer generation)
PROTOCOL = ((2, None, False, 1), (3, 2, True, 1), (4, 3, True, 2),
            (5, 4, False, 2), (6, 5, False, 3), (8, None, False, 3))
CONTRACTS = {
    'autodrive': (('image_prev', 'image_curr'), ('distance', 'curvature', 'flag_logit'), [1, 1]),
    'autospeed': (('input',), ('output',), [1, 8, 10752]),
    'autosteer': (('input',), ('lane_value', 'height'), [1, 1, 64, 1]),
    'replacement': (('input_0',), ('output_xp', 'output_h_vector'), [1, 1, 64, 1]),
}
MODULES = ('common', 'logging', 'engine', 'models', 'safety_guardian/fusion',
           'safety_guardian/planning', 'sensing/camera_interface', 'sensing/vehicle_interface')
SOURCES = ('engine/src/onnx_engine.cpp', 'models/src/inference.cpp',
           'models/src/auto_drive.cpp', 'models/src/auto_speed.cpp', 'models/src/auto_steer.cpp',
           'safety_guardian/fusion/src/lateral_fusion.cpp', 'safety_guardian/fusion/src/longitudinal_fusion.cpp',
           'safety_guardian/planning/src/longitudinal_planning.cpp')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate field: {key}')
        result[key] = value
    return result


def pins():
    text = (BENCH / 'score-build/pins.sh').read_text(encoding='utf-8')
    values = dict(re.findall(r'^(VP_COMMIT|ORT_VERSION|ORT_LIBONNXRUNTIME_SHA256)=(\S+)$', text, re.M))
    require(values['VP_COMMIT'] == PIN, 'review probe hooks against the new bench pin')
    return values


def instrument(modules):
    """Edit only the throwaway copy. Each hook must match exactly once at this pin."""
    def hook(path, old, new):
        source = modules / path
        text = source.read_text(encoding='utf-8')
        require(text.count(old) == 1, f'unexpected site: {path}')
        source.write_text(text.replace(old, new), encoding='utf-8')

    hook('engine/src/onnx_engine.cpp',
         'return std::make_unique<Ort::Session>(env_, model_path.c_str(), opts);\n    }\n\n    // ─── CUDA',
         'return witness::open(env_, model_path, opts);\n    }\n\n    // ─── CUDA')
    for role in ROLES:
        hook(f'models/src/auto_{role[4:]}.cpp', 'session_->Run(', f'witness::run("{role}", *session_, ')
    hook('models/src/inference.cpp', 'auto [res_speed, ms_speed] = f_speed.get();',
         'auto [res_speed, ms_speed] = f_speed.get();\n        witness::joined();')
    hook('safety_guardian/fusion/src/longitudinal_fusion.cpp', 'const bool autospeed_cipo_confirmed = cipo_raw.valid;',
         'const bool autospeed_cipo_confirmed = cipo_raw.valid;\n'
         '    witness::longitudinal(ad_cipo_confirmed, autospeed_cipo_confirmed);')
    hook('safety_guardian/fusion/src/lateral_fusion.cpp', 'if (!k_init_) {',
         'witness::lateral(k_init_, path.valid, ad_curv_valid);\n    if (!k_init_) {')
    hook('models/include/models/inference.hpp', 'const LatencyStats& latency() const',
         'void reopen_for_probe(engine::OnnxEngine& engine, const std::string& path) {\n'
         '            auto_steer_ = AutoSteer(engine, path);\n        }\n        const LatencyStats& latency() const')
    planner = (modules / 'safety_guardian/planning/src/planning.cpp').read_text(encoding='utf-8')
    begin = planner.index('// FCW / AEB')
    end = planner.index('return {acceleration, steering, warnings};', begin)
    (modules.parent / 'warning_branch.inc').write_text(planner[begin:end], encoding='utf-8')


def prepare(root, clone):
    base = 'VisionPilot/modules/'
    weights = {role: f'models/weights/{role}_fp32.onnx' for role in ROLES}
    weights['replacement'] = 'models/weights/autosteer_int8.onnx'
    files = set(SOURCES) | set(weights.values()) | {'safety_guardian/planning/src/planning.cpp'}
    # Older Git versions can fetch a missing blob even during cat-file. Read the
    # object store through a private repository with no remotes or replacement refs.
    env = {'PATH': os.environ['PATH'], 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
           'GIT_ALLOW_PROTOCOL': '', 'GIT_NO_LAZY_FETCH': '1'}
    objects = subprocess.check_output(['git', '-C', str(clone), 'rev-parse', '--path-format=absolute',
                                       '--git-path', 'objects'], text=True, env=env).removesuffix('\n')
    repo = root / 'source.git'
    subprocess.run(['git', 'init', '-q', '--bare', '--template=', str(repo)], check=True, env=env)
    env['GIT_OBJECT_DIRECTORY'] = objects
    git = ['git', '--no-replace-objects', '--git-dir', str(repo)]
    for module in MODULES:
        names = subprocess.check_output([*git, 'ls-tree', '-r', '--name-only', PIN, base + module + '/include/'], env=env)
        files.update(name.removeprefix(base) for name in names.decode().splitlines())
    modules = root / 'modules'
    for name in sorted(files):
        path = modules / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            subprocess.run([*git, 'cat-file', 'blob', f'{PIN}:{base}{name}'], stdout=stream, check=True, env=env)
    instrument(modules)
    return {role: digest((modules / path).read_bytes()) for role, path in weights.items()}


def capture(clone, ort):
    settings = pins()
    expected = settings['ORT_LIBONNXRUNTIME_SHA256']
    adapter = BENCH / 'score-interface/module'
    flags = subprocess.check_output(['pkg-config', '--cflags', 'opencv4'], text=True).split()
    with tempfile.TemporaryDirectory(prefix='vp-cpu-') as tmp:
        root = Path(tmp)
        lib = root / 'lib'
        lib.mkdir()
        for name in ('libonnxruntime.so', 'libonnxruntime.so.1'):
            data = (ort / 'lib' / name).read_bytes()
            require(digest(data) == expected, 'wrong ONNX Runtime library')
            (lib / name).write_bytes(data)
        reference = prepare(root, clone)
        require(reference == WEIGHTS, 'unexpected network files at pin')
        includes = [HERE, RECORDER, root, ort / 'include', BENCH / 'interfaces/include', adapter / 'include']
        includes.extend(root / 'modules' / mod / 'include' for mod in MODULES)
        sources = [root / 'modules' / path for path in SOURCES]
        sources.extend([HERE / 'inference_witness.cpp', RECORDER / 'sha256.cpp', adapter / 'src/adapters.cpp'])
        build = ['g++', '-std=c++17', '-O2', '-pthread', '-ffunction-sections', '-Wl,--gc-sections',
                 '-include', 'inference_witness.h', *flags, *(f'-I{path}' for path in includes), *sources,
                 '-lopencv_imgproc', '-lopencv_core', f'-L{lib}', '-lonnxruntime', '-o', 'probe']
        subprocess.run(build, cwd=root, check=True)
        binary = digest((root / 'probe').read_bytes())
        # A temporary path can contain loader separators. Resolve from the private cwd.
        subprocess.run(['./probe'], cwd=root, check=True, stdout=sys.stderr,
                       env={'LD_LIBRARY_PATH': './lib', 'OMP_NUM_THREADS': '1'})
        trace = (root / 'trace.jsonl').read_text(encoding='utf-8').splitlines()
        header, *frames = (json.loads(row, object_pairs_hook=unique_fields) for row in trace)
        return dict(header, schema=SCHEMA, upstream=PIN, binary=binary, runtime_sha256=expected,
                    reference=reference, decisions=frames)


def tensors(items, names, shape):
    require(type(items) is list and len(items) == len(names), 'wrong tensor count')
    for item, name in zip(items, names):
        require(item['name'] == name and item['shape'] == shape and all(type(n) is int for n in item['shape']),
                'unexpected tensor interface')
        require(re.fullmatch('[0-9a-f]{64}', item['sha256']), 'bad tensor digest')
    return tuple(item['sha256'] for item in items)


def check_call(row, role, generation):
    call = row['calls'][role]
    key = 'replacement' if role == 'autosteer' and generation == 2 else role
    require(type(call['generation']) is int and call['generation'] == generation
            and call['id'] == f"{role}:{generation}:{row['frame']}"
            and call['loaded'] == WEIGHTS[key], f'{role}: wrong session or invocation')
    start, end, cost = (call[k] for k in ('start_ns', 'end_ns', 'observation_ns'))
    begin, join = row['begin_ns'], row['join_ns']
    require(all(type(n) is int for n in (start, end, cost)) and begin <= start < end <= join
            and 0 < cost <= (join - begin) - (end - start), f'{role}: late or inconsistent result')
    inputs, outputs, shape = CONTRACTS[key]
    return (tensors(call['inputs'], inputs, [1, 3, 512, 1024]), tensors(call['outputs'], outputs, shape))


def check_fusion(row):
    calls = row['calls']
    require(row['lateral'] == [calls[r]['id'] for r in ('autosteer', 'autodrive')]
            and row['longitudinal'] == [calls[r]['id'] for r in ('autodrive', 'autospeed')], 'wrong fusion inputs')
    require(all(type(row[k]) is bool for k in ('lead', 'drive_target', 'speed_target', 'path_fit', 'requested')),
            'missing decision gate')
    require(all(type(row[k]) in (float, int) and math.isfinite(row[k]) for k in ('curvature', 'acceleration')),
            'invalid planner value')
    require(row['requested'] == (row['acceleration'] <= -3), 'inconsistent warning')
    targets = [role for role, flag in (('autodrive', 'drive_target'), ('autospeed', 'speed_target')) if row[flag]]
    require(not row['lead'] or targets, 'lead without a target')
    # LateralFusion initializes from a fitted path in preference to AutoDrive.
    # After initialization it applies both available updates, in that order.
    sources = ['autosteer'] if row['path_fit'] else []
    if row['filter_initialized'] or not sources:
        sources.append('autodrive')
    return dict(frame=row['frame'], previous=row['previous'], curvature_inputs=sources,
                target_confirmations=targets, lead=row['lead'], requested=row['requested'])


def review(record):
    settings = pins()
    require(record['schema'] == SCHEMA and record['upstream'] == PIN, 'wrong capture')
    require(record['provider'] == 'cpu' and record['runtime'] == settings['ORT_VERSION']
            and record['runtime_sha256'] == settings['ORT_LIBONNXRUNTIME_SHA256'], 'wrong runtime')
    require(record['reference'] == WEIGHTS and re.fullmatch('[0-9a-f]{64}', record['binary'])
            and record['opencv'] == '4.6.0', 'wrong build inputs')
    frames = record['decisions']
    require(type(frames) is list and len(frames) == len(PROTOCOL), 'incomplete experiment')
    results = []
    last_end = 0
    last_image = None
    seen_images = set()
    stable = {}
    paths = {}
    for row, (frame, previous, changed, generation) in zip(frames, PROTOCOL):
        require(type(row['frame']) is int and row['frame'] == frame and type(row['pipeline_frame']) is int
                and row['pipeline_frame'] == (2 if previous is None else frame), 'wrong frame')
        require(type(row['previous']) is type(previous) and row['previous'] == previous
                and row['filter_initialized'] is (previous is not None), 'wrong filter history')
        require(row['visible'] == WEIGHTS['replacement' if changed else 'autosteer'], 'wrong visible file')
        require(all(type(row[k]) is int for k in ('begin_ns', 'join_ns', 'decision_ns'))
                and last_end < row['begin_ns'] < row['join_ns'] < row['decision_ns'], 'invalid clock order')
        last_end = row['decision_ns']
        require(type(row['calls']) is dict and set(row['calls']) == set(ROLES), 'missing or unexpected call')
        drive, _ = check_call(row, 'autodrive', 1)
        if previous is not None:
            require(last_image == drive[0], 'broken two-frame input')
        else:
            require(drive[0] not in seen_images, 'reused primer image')
            seen_images.add(drive[0])
        # This experiment changes the warped image on every frame, including primers.
        require(drive[1] not in seen_images, 'reused current image')
        seen_images.add(drive[1])
        last_image = drive[1]
        steer, path = check_call(row, 'autosteer', generation)
        speed, boxes = check_call(row, 'autospeed', 1)
        require(steer == speed == stable.setdefault('input', speed), 'wrong shared image')
        loaded = row['calls']['autosteer']['loaded']
        require(boxes == stable.setdefault('boxes', boxes) and path == paths.setdefault(loaded, path),
                'different outputs for the same model and input')
        results.append(check_fusion(row))
    require(len(set(paths.values())) == 2, 'no distinct replacement output')
    return dict(scope=SCHEMA, decisions=results, observations=[
        'reference', 'file changed', 'replacement loaded', 'file restored only',
        'reference reloaded with prior state', 'pipeline reset',
    ])


def selection_review():
    """Current application matches only. Do not bind a CPU trial to a vehicle or transfer a verdict."""
    root = BENCH.parents[1]
    sys.path.insert(0, str(root))
    from de4sdv.semantic import pleml_receipts
    from de4sdv.sysml_api.baseline import reviewed_source

    path = root / 'model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json'
    raw = path.read_bytes()
    elements = path.with_name('pleml-feature-models.elements.json.xz')
    manifest = json.loads(raw, object_pairs_hook=unique_fields)
    require(manifest['elements']['path'] == elements.name and not elements.is_symlink(), 'unexpected elements path')
    # Replay the exact bytes we identify, even if a refresh replaces the original files.
    with tempfile.TemporaryDirectory(prefix='vp-receipt-') as tmp:
        snapshot = Path(tmp) / path.name
        snapshot.write_bytes(raw)
        (snapshot.parent / elements.name).write_bytes(elements.read_bytes())
        receipt = pleml_receipts.replay(snapshot, root)
    require(not pleml_receipts.integrity_failures(receipt), 'receipt has integrity errors')
    matches = []
    for model in receipt['evaluation']['feature_models']:
        for config in model['configurations']:
            if not reviewed_source(config['source']) or 'platformStack.visionPilot' not in config['selected']:
                continue
            admission = config['admission']
            require(admission['evaluated'] is True, 'admission not evaluated')
            matches.append(dict(configuration=config['configuration'], source=config['source'],
                                valid=config['valid'], admitted=admission['admitted'],
                                admission_reasons=admission['reasons'], active_requirements=config['active_requirements'],
                                active_verification_cases=config['active_verification_cases']))
    return dict(receipt_sha256=digest(raw), application_matches=matches, verdict_transfer=False,
                advisories=pleml_receipts.source_advisories(receipt, root) + pleml_receipts.evaluator_advisories(receipt))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='operation', required=True)
    run = sub.add_parser('capture')
    run.add_argument('file', type=Path)
    run.add_argument('--clone', type=Path, required=True)
    run.add_argument('--ort', type=Path, required=True)
    check = sub.add_parser('review')
    check.add_argument('file', type=Path)
    check.add_argument('--sha256', required=True)
    check.add_argument('--product-line', action='store_true', help='compare with current product-line selections')
    args = parser.parse_args()
    try:
        if args.operation == 'capture':
            require(not os.path.lexists(args.file), 'use a new output file')
            record = capture(args.clone.resolve(), args.ort.resolve())
            review(record)
            raw = (json.dumps(record, indent=2, allow_nan=False) + '\n').encode()
            # Publish only a complete file. link also refuses a concurrent creator.
            with tempfile.TemporaryDirectory(dir=args.file.parent) as tmp:
                staged = Path(tmp) / 'capture.json'
                staged.write_bytes(raw)
                os.link(staged, args.file)
            print(digest(raw))
        else:
            raw = args.file.read_bytes()
            require(digest(raw) == args.sha256, 'capture digest mismatch')
            result = review(json.loads(raw, object_pairs_hook=unique_fields))
            result['capture_sha256'] = digest(raw)
            if args.product_line:
                result['selection_review'] = selection_review()
            print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, OverflowError, OSError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(f'cannot attribute decision: {error}')


if __name__ == '__main__':
    main()
