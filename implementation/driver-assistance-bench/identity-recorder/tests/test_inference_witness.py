"""Exercise the optional VisionPilot CPU probe, never the driving candidate."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
PROBE = HERE / "inference_witness.py"


def command(*args):
    return subprocess.run([sys.executable, '-B', str(PROBE), *args], text=True, capture_output=True)


def test_inference_witness_runtime_snapshot(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(HERE))
    import inference_witness as probe

    # The Linux loader treats both characters as path list separators.
    scratch = tmp_path / 'scratch:with;separators'
    scratch.mkdir()
    monkeypatch.setattr(probe.tempfile, 'tempdir', str(scratch))
    lib = tmp_path / 'lib'
    lib.mkdir()
    backing = lib / 'libonnxruntime.so.1'
    backing.write_bytes(b'checked runtime')
    (lib / 'libonnxruntime.so').symlink_to(backing.name)
    expected = hashlib.sha256(backing.read_bytes()).hexdigest()
    monkeypatch.setattr(probe, 'pins', lambda: {'ORT_LIBONNXRUNTIME_SHA256': expected})
    monkeypatch.setattr(probe, 'prepare', lambda *args: probe.WEIGHTS)
    monkeypatch.setattr(subprocess, 'check_output', lambda *args, **kwargs: '')
    observed = []

    def invoke(args, *, cwd, **kwargs):
        if args[0] == 'g++':
            backing.write_bytes(b'changed during compilation')
            link_dir, = [Path(arg[2:]) for arg in map(str, args) if arg.startswith('-L')]
            observed.append((link_dir / 'libonnxruntime.so').read_bytes())
            (cwd / 'probe').write_bytes(b'test binary')
        else:
            assert args == ['./probe']
            search = kwargs['env']['LD_LIBRARY_PATH']
            assert ':' not in search and ';' not in search, 'split runtime search path'
            runtime = cwd / search / backing.name
            observed.append(runtime.read_bytes())
            (cwd / 'trace.jsonl').write_text('{}\n', encoding='utf-8')

    monkeypatch.setattr(subprocess, 'run', invoke)
    record = probe.capture(tmp_path, tmp_path)
    assert observed == [b'checked runtime', b'checked runtime']
    assert record['runtime_sha256'] == expected
    with pytest.raises(ValueError, match='wrong ONNX Runtime library'):
        probe.capture(tmp_path, tmp_path)


def test_inference_witness_missing_object(tmp_path, monkeypatch):
    """A partial clone must not fetch a missing source blob, even from a local remote."""
    import shutil
    if not shutil.which('git'):
        pytest.skip('needs Git to exercise a partial clone')
    monkeypatch.syspath_prepend(str(HERE))
    import inference_witness as probe

    def git(repo, *args, data=None):
        return subprocess.check_output(['git', '-C', str(repo), *args], input=data, text=True).strip()

    source, clone = tmp_path / 'source', tmp_path / 'clone'
    for path in (source, clone):
        path.mkdir()
        git(path, 'init', '-q')
    blob = git(source, 'hash-object', '-w', '--stdin', data='header')
    git(source, 'config', 'uploadpack.allowAnySHA1InWant', 'true')
    git(clone, 'remote', 'add', 'origin', source.as_uri())
    git(clone, 'config', 'remote.origin.promisor', 'true')
    tree = git(clone, 'mktree', '--missing', data=f'100644 blob {blob}\tmissing.h\n')
    for directory in ('include', 'common', 'modules', 'VisionPilot'):
        tree = git(clone, 'mktree', data=f'040000 tree {tree}\t{directory}\n')
    monkeypatch.setattr(probe, 'PIN', tree)
    objects = clone / '.git' / 'objects'
    before = set(objects.rglob('*'))
    with pytest.raises(subprocess.CalledProcessError):
        probe.prepare(tmp_path / 'trial', clone)
    assert set(objects.rglob('*')) == before, 'extraction fetched an upstream object'


def test_inference_witness_failed_publication(tmp_path):
    pytest.importorskip('resource')
    target = tmp_path / 'record.json'
    # Limit only a child process. A failed write must not reserve the final name.
    child = '''
import json, resource, sys
import inference_witness as probe
probe.capture = lambda *args: json.load(sys.stdin)
if sys.argv.pop() == 'limited':
    resource.setrlimit(resource.RLIMIT_FSIZE, (64, 64))
probe.main()
'''
    def publish(mode):
        return subprocess.run([sys.executable, '-B', '-c', child, 'capture', target, '--clone', '.', '--ort', '.', mode],
                              cwd=HERE, input=json.dumps(synthetic_record()), text=True, capture_output=True)

    failed = publish('limited')
    assert failed.returncode == 1 and not failed.stdout and 'Errno 27' in failed.stderr, failed.stderr
    assert not list(tmp_path.iterdir())
    result = publish('retry')
    assert result.returncode == 0, result.stderr
    assert json.loads(target.read_bytes()) == synthetic_record()


def test_inference_witness_native(tmp_path):
    if not os.getenv('VISIONPILOT_CLONE') or not os.getenv('VISIONPILOT_ORT'):
        pytest.skip('needs the pinned VisionPilot clone and ONNX Runtime C++ SDK')
    target = tmp_path / 'probe.json'
    assert PROBE.is_file(), 'no capture of native inference calls yet'
    run = command('capture', target, '--clone', os.environ['VISIONPILOT_CLONE'],
                  '--ort', os.environ['VISIONPILOT_ORT'])
    assert run.returncode == 0, (run.stdout, run.stderr)
    assert target.is_file(), 'no consumer record'
    raw = target.read_bytes()
    record = json.loads(raw)
    assert record['provider'] == 'cpu'
    assert record['runtime'] == '1.26.0'
    frames = record['decisions']
    assert [f['frame'] for f in frames] == [2, 3, 4, 5, 6, 8]
    assert [f['previous'] for f in frames] == [None, 2, 3, 4, 5, None]
    assert [f['calls']['autosteer']['generation'] for f in frames] == [1, 1, 2, 2, 3, 3]
    original = record['reference']['autosteer']
    assert [f['visible'] == original for f in frames] == [True, False, False, True, True, True]
    assert [f['calls']['autosteer']['loaded'] == original for f in frames] == [True, True, False, False, True, True]
    assert any(f['path_fit'] for f in frames), 'never exercised a fitted AutoSteer path'
    assert any(not f['path_fit'] for f in frames), 'never exercised the rejected path'
    assert [f['path_fit'] for f in frames] == [True, True, False, False, True, True]
    assert [f['filter_initialized'] for f in frames] == [False, True, True, True, True, False]
    assert frames[3]['calls']['autosteer']['outputs'] == frames[2]['calls']['autosteer']['outputs']
    assert frames[4]['calls']['autosteer']['outputs'] == frames[0]['calls']['autosteer']['outputs']
    for frame in frames:
        calls = frame['calls']
        assert set(calls) == {'autodrive', 'autosteer', 'autospeed'}
        assert frame['lateral'] == [calls[r]['id'] for r in ('autosteer', 'autodrive')]
        assert frame['longitudinal'] == [calls[r]['id'] for r in ('autodrive', 'autospeed')]
        assert frame['requested'] == (frame['acceleration'] <= -3.0)
        assert len(calls['autodrive']['inputs']) == 2
        assert calls['autospeed']['inputs'][0]['sha256'] == calls['autosteer']['inputs'][0]['sha256']
        for call in calls.values():
            assert call['end_ns'] <= frame['join_ns'] <= frame['decision_ns']
            assert call['observation_ns'] > 0
    checked = command('review', target, '--sha256', hashlib.sha256(raw).hexdigest())
    assert checked.returncode == 0, checked.stderr
    assert json.loads(checked.stdout)['observations'] == [
        'reference', 'file changed', 'replacement loaded', 'file restored only',
        'reference reloaded with prior state', 'pipeline reset',
    ]
    assert command('capture', target, '--clone', os.environ['VISIONPILOT_CLONE'],
                   '--ort', os.environ['VISIONPILOT_ORT']).returncode != 0
    assert target.read_bytes() == raw

    compared = command('review', target, '--sha256', hashlib.sha256(raw).hexdigest(), '--product-line')
    assert compared.returncode == 0, compared.stderr
    result = json.loads(compared.stdout)
    assert result['capture_sha256'] == hashlib.sha256(raw).hexdigest()
    assert 'selection_review' in result, 'no connection to the product-line receipt'
    scope = result['selection_review']
    receipt = HERE.parents[3] / 'model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json'
    assert scope['receipt_sha256'] == hashlib.sha256(receipt.read_bytes()).hexdigest()
    assert scope['verdict_transfer'] is False
    matches = scope['application_matches']
    assert all('/fixtures/' not in m['source'] for m in matches)
    assert [(m['configuration'], m['valid'], m['admitted']) for m in matches] == [
        ('driverAssistanceVisionPilotSCOREReference', True, False),
    ]
    assert matches[0]['admission_reasons']
    assert matches[0]['active_verification_cases'] == []
    assert matches[0]['active_requirements'] == []


def test_inference_witness_receipt_snapshot(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.parents[3]))
    monkeypatch.syspath_prepend(str(HERE))
    import inference_witness as probe
    from de4sdv.semantic import pleml_receipts

    monkeypatch.setattr(probe, 'BENCH', tmp_path / 'implementation/bench')
    receipts = tmp_path / 'model-based-product-line-engineering/feature-models/receipts'
    receipts.mkdir(parents=True)
    source = receipts / 'sdv_product_line.receipt.json'
    elements = receipts / 'pleml-feature-models.elements.json.xz'
    raw = json.dumps({'elements': {'path': elements.name}}).encode()
    source.write_bytes(raw)
    elements.write_bytes(b'original elements')
    replay = pleml_receipts.replay

    def regenerate(path, root):
        source.write_bytes(raw + b'\n')  # Same JSON, different digest.
        elements.write_bytes(b'changed elements')
        assert path.read_bytes() == raw, 'replayed different receipt bytes'
        assert (path.parent / elements.name).read_bytes() == b'original elements'
        return replay(path, root)

    monkeypatch.setattr(pleml_receipts, 'replay', regenerate)
    with pytest.raises(pleml_receipts.StaleReceipt, match='not a PLEML configuration receipt'):
        probe.selection_review()


def synthetic_record():
    """Protocol fixture, not a measured run. Tensor digests are synthetic."""
    reference = {
        'autodrive': '196a82289ba7d96f574cc4dfa8815dadb9f104397c7c2bec7c98333e5ee8762d',
        'autosteer': '770d26f431467bbcc7fe3e794411cac36d8dfbd1658e4eb4a37d48342db7cbf6',
        'autospeed': 'adff7dd9fa9c2d306d9228a87edcf2ae256edbdc9e4b9541fd471880aa5c1451',
        'replacement': '7bef4ae9cb1fadd213c747198d6ccc93372e03aa6c263144c5cf75919bf6a607',
    }
    record: dict = dict(schema='visionpilot-cpu-probe/1', provider='cpu', runtime='1.26.0', opencv='4.6.0',
                  runtime_sha256='ea322d74879c376217a310e4233e4f50ea9267a0e339963d0e1961f46b7a57d5',
                  binary='f' * 64, upstream='014e0e7a56ee8e597c2cab8175233f74edd9b856',
                  reference=reference, decisions=[])

    def tensor(name, value, shape=(1, 3, 512, 1024)):
        return dict(name=name, shape=list(shape), sha256=hashlib.sha256(str(value).encode()).hexdigest())

    for frame, generation, previous in zip((2, 3, 4, 5, 6, 8), (1, 1, 2, 2, 3, 3), (None, 2, 3, 4, 5, None)):
        start = frame * 100
        changed = generation == 2
        steer = 'replacement' if changed else 'autosteer'
        names = ('output_xp', 'output_h_vector') if changed else ('lane_value', 'height')
        calls: dict[str, dict] = {}
        for role in ('autodrive', 'autosteer', 'autospeed'):
            gen = generation if role == 'autosteer' else 1
            loaded = reference[steer if role == 'autosteer' else role]
            calls[role] = dict(id=f'{role}:{gen}:{frame}', generation=gen, loaded=loaded,
                               start_ns=start + 2, end_ns=start + 7, observation_ns=1)
        calls['autodrive'].update(inputs=[tensor('image_prev', frame - 1), tensor('image_curr', frame)],
                                  outputs=[tensor(n, n, (1, 1)) for n in ('distance', 'curvature', 'flag_logit')])
        calls['autosteer'].update(inputs=[tensor('input_0' if changed else 'input', 'shared')],
                                  outputs=[tensor(n, n, (1, 1, 64, 1)) for n in names])
        calls['autospeed'].update(inputs=[tensor('input', 'shared')], outputs=[tensor('output', 'box', (1, 8, 10752))])
        record['decisions'].append(dict(
            frame=frame, pipeline_frame=2 if frame == 8 else frame, previous=previous, calls=calls,
            visible=reference['replacement' if frame in (3, 4) else 'autosteer'],
            lateral=[calls['autosteer']['id'], calls['autodrive']['id']],
            longitudinal=[calls['autodrive']['id'], calls['autospeed']['id']],
            begin_ns=start, join_ns=start + 8, decision_ns=start + 10,
            filter_initialized=previous is not None, drive_target=False, speed_target=False,
            path_fit=not changed, lead=False, curvature=0.0, acceleration=1.025390625, requested=False,
        ))
    return record


def replay(tmp_path, record, checksum=None):
    target = tmp_path / 'fixture.json'
    raw = json.dumps(record).encode()
    target.write_bytes(raw)
    return command('review', target, '--sha256', checksum or hashlib.sha256(raw).hexdigest())


def test_inference_witness_offline(tmp_path):
    record = synthetic_record()
    result = replay(tmp_path, record)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert 'file restored only' in report['observations']
    assert 'decisions' in report, 'review did not distinguish invocation from use'
    assert [r['curvature_inputs'] for r in report['decisions']] == [
        ['autosteer'], ['autosteer', 'autodrive'], ['autodrive'], ['autodrive'],
        ['autosteer', 'autodrive'], ['autosteer'],
    ]
    assert report['decisions'][4]['previous'] == 5
    assert 'digest mismatch' in replay(tmp_path, record, '0' * 64).stderr


def test_inference_witness_duplicate_key(tmp_path):
    raw = json.dumps(synthetic_record()).replace('"frame": 2,', '"frame": 7, "frame": 2,', 1).encode()
    target = tmp_path / 'ambiguous.json'
    target.write_bytes(raw)
    result = command('review', target, '--sha256', hashlib.sha256(raw).hexdigest())
    assert result.returncode != 0 and not result.stdout
    assert 'duplicate field' in result.stderr


@pytest.mark.parametrize('fault', [
    'missing call', 'late result', 'wrong generation', 'wrong session', 'wrong file', 'swapped reference',
    'missing decision', 'warm-up', 'broken history', 'pipeline count', 'reused invocation', 'wrong consumer',
    'empty output', 'wrong shape', 'wrong interface', 'different image', 'stale image', 'different result',
    'invalid digest', 'non-finite', 'wrong warning', 'boolean generation', 'ambiguous time', 'duplicate decision',
    'unobserved filter', 'unconfirmed lead', 'wrong role set', 'impossible measurement', 'stale primer',
])
def test_inference_witness_refuses_incomplete_evidence(tmp_path, fault):
    record = synthetic_record()
    frames = record['decisions']
    row = frames[3]
    steer = row['calls']['autosteer']
    if fault == 'missing call':
        del row['calls']['autospeed']
    elif fault == 'late result':
        steer['end_ns'] = row['join_ns'] + 1
    elif fault == 'wrong generation':
        steer['generation'] = 1
    elif fault == 'wrong session':
        steer['loaded'] = row['visible']
    elif fault == 'wrong file':
        row['visible'] = steer['loaded']
    elif fault == 'swapped reference':
        record['reference']['autospeed'] = record['reference']['autodrive']
    elif fault == 'missing decision':
        frames.pop()
    elif fault == 'warm-up':
        frames[0]['frame'] = 1
    elif fault == 'broken history':
        frames[4]['previous'] = None
    elif fault == 'pipeline count':
        frames[-1]['pipeline_frame'] = 8
    elif fault == 'reused invocation':
        steer['id'] = frames[2]['calls']['autosteer']['id']
    elif fault == 'wrong consumer':
        row['longitudinal'] = row['lateral']
    elif fault == 'empty output':
        steer['outputs'].clear()
    elif fault == 'wrong shape':
        steer['outputs'][0]['shape'] = [64]
    elif fault == 'wrong interface':
        steer['inputs'][0]['name'] = 'input'
    elif fault == 'different image':
        steer['inputs'][0]['sha256'] = 'b' * 64
    elif fault == 'stale image':
        row['calls']['autodrive']['inputs'][0]['sha256'] = 'b' * 64
    elif fault == 'stale primer':
        frames[-1]['calls']['autodrive']['inputs'][0] = frames[0]['calls']['autodrive']['inputs'][0]
    elif fault == 'different result':
        steer['outputs'][0]['sha256'] = 'a' * 64
    elif fault == 'invalid digest':
        record['binary'] = 'not a hash'
    elif fault == 'non-finite':
        row['curvature'] = float('nan')
    elif fault == 'wrong warning':
        row['requested'] = True
    elif fault == 'boolean generation':
        frames[0]['calls']['autosteer']['generation'] = True
    elif fault == 'ambiguous time':
        row['join_ns'] = row['begin_ns']
    elif fault == 'duplicate decision':
        frames.append(row)
    elif fault == 'unobserved filter':
        row['filter_initialized'] = False
    elif fault == 'unconfirmed lead':
        row['lead'] = True
    elif fault == 'wrong role set':
        row['calls']['extra'] = steer
    elif fault == 'impossible measurement':
        steer['observation_ns'] = -1
    result = replay(tmp_path, record)
    assert result.returncode != 0 and not result.stdout, fault
    assert 'cannot attribute decision' in result.stderr
