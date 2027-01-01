"""Aggregate-only, private counterfactual replays on bounded real-cloud subsets."""
import hashlib
import json
import math
import struct
import subprocess
from pathlib import Path

from odm_boruszyn_fpc_replay import ply_count

PROPERTIES = [b'property float32 x', b'property float32 y', b'property float32 z',
              b'property uint8 red', b'property uint8 green', b'property uint8 blue',
              b'property float32 nx', b'property float32 ny', b'property float32 nz',
              b'property uint8 views']
ROW = struct.Struct('<3f3B3fB')


def subset(source, output, count):
    # Accept only the exact PLY layout that the pinned FPCFilter binary reads.
    with Path(source).open('rb') as stream:
        header = [stream.readline(4097).rstrip(b'\r\n') for _ in range(14)]
        words = header[2].split()
        if (header[:2] != [b'ply', b'format binary_little_endian 1.0'] or
                len(words) != 3 or words[:2] != [b'element', b'vertex'] or
                header[3:13] != PROPERTIES or header[13] != b'end_header'):
            raise ValueError('Unexpected FPC input PLY layout')
        total = int(words[2])
        if not (1 <= count <= total <= 10000000):
            raise ValueError('Invalid subset count')
        body = stream.read()
    if len(body) != total * ROW.size:
        raise ValueError('Unexpected FPC input PLY body length')
    indices = [i*(total-1)//(count-1) for i in range(count)] if count > 1 else [0]
    selected = [body[i*ROW.size:(i+1)*ROW.size] for i in indices]
    for row in selected:
        values = ROW.unpack(row)
        if not all(math.isfinite(values[i]) for i in (0, 1, 2, 6, 7, 8)):
            raise ValueError('Nonfinite selected point or normal')
    header[2] = f'element vertex {count}'.encode('ascii')
    Path(output).write_bytes(b'\n'.join(header)+b'\n'+b''.join(selected))
    return total


def run_pair(original, candidate, source, root, env, settings):
    if not (settings.get('available') and settings.get('crop_skipped') and settings.get('sampling_skipped') and settings.get('statistical_filtering')):
        raise ValueError('Unsupported or unknown original filter settings')
    results = {}
    outputs = {}
    for label, executable in (('installed', original), ('candidate', candidate)):
        output, stats = root/(label+'.ply'), root/(label+'.json')
        proc = subprocess.run([str(executable), '--input', str(source), '--output', str(output),
                               '--stats', str(stats), '--std', str(settings['std']), '--meank', str(settings['meank']),
                               '--concurrency', str(settings['concurrency'])], env=env, capture_output=True, timeout=120)
        if proc.returncode != 0 or not output.is_file() or not stats.is_file():
            raise RuntimeError('FPC subset replay failed')
        data = json.loads(stats.read_text())
        spacing = data.get('spacing')
        if isinstance(spacing, bool) or not isinstance(spacing, (int, float)) or not math.isfinite(spacing):
            raise ValueError('Invalid reported spacing')
        outputs[label] = hashlib.sha256(output.read_bytes()).digest()
        results[label] = {'output_points': ply_count(output), 'spacing': spacing}
        if results[label]['output_points'] is None:
            raise ValueError('Invalid output cloud')
    return {'input_points': ply_count(source), 'filters': results,
            'output_bytes_equal': outputs['installed'] == outputs['candidate']}
