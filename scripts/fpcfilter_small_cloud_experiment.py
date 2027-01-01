"""Local-only experiment against SHA-pinned FPCFilter; not a package patch.

Supply an extracted pinned source directory and a private scratch directory.
Only synthetic PLYs and aggregate results are created. A C++17 compiler and
OpenMP are required. This does not alter installed packages or upstream files.
"""
import argparse
from collections import Counter
import hashlib
import json
import shutil
import struct
import subprocess
from pathlib import Path

from common import ScaffoldError

PINNED = 'e5e1156438d3af7ce6edffc358d5ccd22a934651b9fb39660c8034f070fb12d8'


def candidate(text):
    if hashlib.sha256(text.encode()).hexdigest() != PINNED:
        raise ScaffoldError('Unexpected FPCFilter source digest')
    def replace(old, new, count=1):
        nonlocal text
        if text.count(old) != count:
            raise ScaffoldError('Unexpected FPCFilter experiment anchor')
        text = text.replace(old, new)
    replace('            PointCloud pointCloud(file.points);', '''            // No neighbor distribution exists for fewer than two points.
            if (file.points.size() < 2) {
                (*stats)["spacing"] = 0.0;
                return;
            }
            PointCloud pointCloud(file.points);''')
    replace('            size_t count = 3;', '            size_t count = std::min<size_t>(3, np);')
    replace('            count = (size_t)meanK + 1;', '            count = std::min<size_t>((size_t)meanK + 1, np);')
    replace('if (distances[i] < threshold) {',
            'if (distances[i] < threshold || (stdev == 0.0 && std::isfinite(threshold) && distances[i] == threshold)) {', 2)
    return text


def write_ply(path, coordinates, normals):
    if not normals:
        header = (f'ply\nformat ascii 1.0\nelement vertex {len(coordinates)}\n'
                  'property float x\nproperty float y\nproperty float z\n'
                  'property uchar diffuse_red\nproperty uchar diffuse_green\nproperty uchar diffuse_blue\n'
                  'property uchar views\nend_header\n')
        path.write_text(header + ''.join(f'{x} {y} {z} 255 128 32 3\n' for x, y, z in coordinates))
        return
    props = 'property float32 nx\nproperty float32 ny\nproperty float32 nz\n'
    header = (f'ply\nformat binary_little_endian 1.0\nelement vertex {len(coordinates)}\n'
              'property float32 x\nproperty float32 y\nproperty float32 z\n'
              'property uint8 red\nproperty uint8 green\nproperty uint8 blue\n' + props +
              'property uint8 views\nend_header\n')
    rows = []
    for x, y, z in coordinates:
        rows.append(struct.pack('<3f3B', x, y, z, 255, 128, 32) +
                    (struct.pack('<3f', 0., 0., 1.) if normals else b'') + struct.pack('<B', 3))
    path.write_bytes(header.encode('ascii') + b''.join(rows))


def read_ply(path, normals):
    with path.open('rb') as f:
        header = []
        while True:
            line = f.readline()
            if not line or len(line) > 4096 or len(header) >= 100:
                raise RuntimeError('Invalid output header')
            header.append(line)
            if line.strip() == b'end_header':
                break
        count = int(next(line.split()[2] for line in header if line.startswith(b'element vertex ')))
        data = f.read()
    row = struct.Struct('<6f4B' if normals else '<3f4B')
    if len(data) != count * row.size:
        raise RuntimeError('Unexpected output body')
    raw = list(row.iter_unpack(data))
    # Upstream output order is xyz, [normals], red, blue, green, views.
    return [(r[0], r[1], r[2], r[-4], r[-2], r[-3], *((r[3], r[4], r[5]) if normals else ()), r[-1]) for r in raw]


def experiment(source, scratch):
    source, scratch = source.resolve(), scratch.resolve()
    if scratch.exists() or scratch.is_relative_to(source) or source.is_relative_to(scratch):
        raise ScaffoldError('Scratch must not exist or overlap source')
    text = (source/'fastoutlierfilter.hpp').read_text()
    modified = candidate(text)  # Verify before copying or running any source.
    scratch.mkdir(parents=True)
    builds = {}
    for label in ('original', 'candidate'):
        build = scratch/label
        shutil.copytree(source, build)
        (build/'FPCFilter.h').write_text('#define FPCFilter_VERSION_MAJOR 0\n#define FPCFilter_VERSION_MINOR 2\n')
        if label == 'candidate':
            (build/'fastoutlierfilter.hpp').write_text(modified)
        subprocess.run(['g++', '-std=c++17', '-O2', '-fopenmp', '-I', str(build), str(build/'main.cpp'), '-o', str(build/'filter')], check=True, capture_output=True, timeout=180)
        builds[label] = build/'filter'
    fixtures = {
        'empty': [], 'single': [(0., 0., 0.)], 'two': [(0., 0., 0.), (1., 0., 0.)],
        'three': [(0., 0., 0.), (1., 0., 0.), (3., 0., 0.)],
        'sixteen': [(float(i), float(i*i % 7), float(i*3 % 5)) for i in range(16)],
        'seventeen': [(float(i), float(i*i % 7), float(i*3 % 5)) for i in range(17)],
        'coincident': [(1., 2., 3.)]*24,
        'small_outlier': [(float(i%5)*.1, float(i//5)*.1, 0.) for i in range(15)] + [(100., 100., 100.)],
        'outlier': [(float(i%6)*.1, float(i//6)*.1, 0.) for i in range(30)] + [(100., 100., 100.)],
    }
    report = {}
    for name, coords in fixtures.items():
        for normals in (False, True):
            key = name + ('_normals' if normals else '_plain')
            source_ply = scratch/(key+'.ply'); write_ply(source_ply, coords, normals)
            report[key] = {'input_points': len(coords), 'cases': {}}
            for multiplier in (1, 5):
                for threads in (1, 2):
                    setting = f'std{multiplier}_threads{threads}'
                    runs, outputs = {}, {}
                    for label, exe in builds.items():
                        output = scratch/(key+'-'+setting+'-'+label+'.ply')
                        proc = subprocess.run([str(exe), '--input', str(source_ply), '--output', str(output), '--std', str(multiplier), '--meank', '16', '--concurrency', str(threads)], capture_output=True, timeout=20)
                        entry = {'returncode': proc.returncode, 'output_points': None, 'retains_far_outlier': None}
                        if proc.returncode == 0 and output.exists():
                            rows = read_ply(output, normals)
                            outputs[label] = rows
                            entry['output_points'] = len(rows)
                            if name in ('outlier', 'small_outlier'): entry['retains_far_outlier'] = any(row[0] > 50 for row in rows)
                            expected = Counter(struct.unpack('<3f', struct.pack('<3f', *c)) for c in coords)
                            actual = Counter(tuple(row[:3]) for row in rows)
                            if (actual - expected or any(tuple(row[3:6]) != (255, 128, 32) or row[-1] != 3 or (normals and tuple(row[6:9]) != (0., 0., 1.)) for row in rows)):
                                raise RuntimeError('Output record does not match fixture attributes')
                        runs[label] = entry
                    report[key]['cases'][setting] = {'runs': runs, 'same_records': outputs.get('original') is not None and outputs.get('original') == outputs.get('candidate')}
    validate(report)
    return report



def validate(report):
    # Specific fixture outcomes are intentionally narrow; no acceptance claim for
    # real data or for arbitrary parameter settings is implied.
    for key, data in report.items():
        name = key.removesuffix('_normals').removesuffix('_plain')
        for setting, case in data['cases'].items():
            original, patched = case['runs']['original'], case['runs']['candidate']
            if original['returncode'] or patched['returncode']:
                raise RuntimeError('Synthetic filter execution failed')
            expected = {'empty': 0, 'single': 1, 'two': 2, 'coincident': 24}
            if name in expected and patched['output_points'] != expected[name]:
                raise RuntimeError('Candidate did not preserve degenerate fixture')
            if name in ('three', 'sixteen', 'small_outlier') and not patched['output_points']:
                raise RuntimeError('Candidate discarded all small-cloud points')
            if name in ('outlier', 'small_outlier') and setting.startswith('std1_') and patched['retains_far_outlier'] is not False:
                raise RuntimeError('Candidate retained fixture outlier')
            if name in ('seventeen', 'outlier') and (not case['same_records'] or not patched['output_points']):
                raise RuntimeError('Candidate changed or emptied ordinary nondegenerate fixture')
            if name == 'outlier' and patched['output_points'] != 30:
                raise RuntimeError('Ordinary outlier fixture retained an unexpected number of points')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('scratch', type=Path)
    args = parser.parse_args()
    print(json.dumps(experiment(args.source.resolve(), args.scratch.resolve()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
