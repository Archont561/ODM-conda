"""Private FPCFilter replay: fixed settings, aggregate results, no cloud export."""
import hashlib
import json
import struct
import subprocess
from pathlib import Path
from odm_boruszyn_fpc_trace import parse_filter_settings, parse_trace


def ply_count(path):
    if not path.is_file():
        return None
    with path.open('rb') as stream:
        for _ in range(100):
            line = stream.readline(4097)
            if len(line) > 4096 or not line:
                break
            words = line.split()
            if len(words) == 3 and words[:2] == [b'element', b'vertex']:
                try:
                    count = int(words[2])
                    return count if count >= 0 else None
                except ValueError:
                    return None
            if words == [b'end_header']:
                break
    return None


def fixture(path, count):
    header = (f'ply\nformat binary_little_endian 1.0\nelement vertex {count}\n'
              'property float32 x\nproperty float32 y\nproperty float32 z\n'
              'property uint8 red\nproperty uint8 green\nproperty uint8 blue\n'
              'property float32 nx\nproperty float32 ny\nproperty float32 nz\n'
              'property uint8 views\nend_header\n')
    rows = (struct.pack('<3f3B3fB', float(i), float((i*i)%7), float((i*3)%5),
                        255, 128, 32, 0., 0., 1., 3) for i in range(count))
    path.write_bytes(header.encode('ascii')+b''.join(rows))


def replay_pair(original, instrumented, input_path, directory, settings, env):
    results = []
    for index, executable in enumerate((original, instrumented)):
        out, stats = directory/f'out-{index}.ply', directory/f'stats-{index}.json'
        command = [str(executable), '--input', str(input_path), '--output', str(out),
                   '--stats', str(stats), '--std', str(settings['std']), '--meank', str(settings['meank']),
                   '--concurrency', str(settings['concurrency'])]
        proc = subprocess.run(command, env=env, capture_output=True, text=True, check=False)
        results.append({'returncode': proc.returncode, 'output_points': ply_count(out),
                        'trace': parse_trace(proc.stderr) if index else None, 'path': out})
    first, second = results
    same = (first['returncode'] == second['returncode'] == 0 and first['path'].is_file() and second['path'].is_file()
            and hashlib.sha256(first['path'].read_bytes()).digest() == hashlib.sha256(second['path'].read_bytes()).digest())
    return {'original_returncode': first['returncode'], 'instrumented_returncode': second['returncode'],
            'original_output_points': first['output_points'], 'instrumented_output_points': second['output_points'],
            'output_bytes_equal': bool(same), 'instrumented_trace': second['trace']}


def synthetic(original, instrumented, root, env):
    report = {}
    for n in (16, 17):
        directory = root/f'synthetic-{n}'; directory.mkdir()
        source = directory/'in.ply'; fixture(source, n)
        report[str(n)] = replay_pair(original, instrumented, source, directory,
                                     {'std': 5, 'meank': 16, 'concurrency': 2}, env)
    return report


def real(original, instrumented, project, root, log_text, env):
    settings = parse_filter_settings(log_text)
    source = project/'opensfm/undistorted/openmvs/scene_dense_dense_filtered.ply'
    actual = project/'odm_filterpoints/point_cloud.ply'
    count = ply_count(source)
    report = {'settings': settings, 'input_points': count, 'odm_output_points': ply_count(actual),
              'scope': 'Separate replay of this run’s retained filter input; package and diagnostic output may differ. Not a production change.'}
    if not settings['available'] or count is None or count < 3:
        report['replayed'] = False
        return report
    root.mkdir()
    report['replayed'] = True
    report['replay'] = replay_pair(original, instrumented, source, root, settings, env)
    report['odm_count_matches_original_replay'] = (report['odm_output_points'] is not None and
                                                      report['odm_output_points'] == report['replay']['original_output_points'])
    return report
