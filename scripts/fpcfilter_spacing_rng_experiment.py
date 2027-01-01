"""Synthetic-only investigation of the pinned FPCFilter spacing sampler.

Source must come from an independently verified archive; only the modified
header digest is rechecked here. Private scratch must not exist or overlap the
source. Diagnostic variants are not package patches or production candidates.
"""
import argparse
from collections import Counter
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from common import ScaffoldError
from fpcfilter_small_cloud_experiment import PINNED, write_ply
from odm_boruszyn_fpc_replay import ply_count

VARIANTS = ('unseeded_shared', 'fixed_shared', 'fixed_presampled', 'fixed_presampled_tiebreak',
            'unseeded_presampled_tiebreak')


def transform(text, variant):
    if hashlib.sha256(text.encode()).hexdigest() != PINNED or variant not in VARIANTS:
        raise ScaffoldError('Unexpected FPCFilter header or experiment variant')
    def replace(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ScaffoldError('Unexpected FPCFilter spacing anchor')
        text = text.replace(old, new, 1)
    replace('#include <iostream>', '#include <iostream>\n#include <cstdio>\n#include <algorithm>')
    if variant.startswith('fixed_'):
        replace('            std::mt19937_64 gen(rd());', '            std::mt19937_64 gen(123456789ULL);')
    marker = '''            std::uniform_int_distribution<size_t> randomDis(
                0, np - 1
            );'''
    vectors = '''
            std::vector<size_t> trace_samples(SAMPLES, 0);
'''
    if 'presampled' in variant:
        vectors += '''            for (size_t i = 0; i < SAMPLES; ++i) trace_samples[i] = randomDis(gen);
'''
    replace(marker, marker + vectors)
    original = '                    const size_t idx = randomDis(gen);'
    replacement = ('                    const size_t idx = trace_samples[i];' if 'presampled' in variant else
                   '                    const size_t idx = randomDis(gen);\n                    trace_samples[i] = idx;')
    replace(original, replacement)
    if variant.endswith('_tiebreak'):
        replace('                if (it.second > max_val){',
                '                if (it.second > max_val || (it.second == max_val && it.first < static_cast<uint64_t>(d))){')
    anchor = '            double spacing = static_cast<double>(d) / 100.0;'
    trace = '''            size_t trace_modal_bins = 0;
            for (const auto& item : dist_map) if (item.second == max_val) ++trace_modal_bins;
            uint64_t trace_hash = 1469598103934665603ULL;
            for (auto index : trace_samples) { trace_hash ^= static_cast<uint64_t>(index); trace_hash *= 1099511628211ULL; }
            auto trace_sorted_samples = trace_samples;
            std::sort(trace_sorted_samples.begin(), trace_sorted_samples.end());
            uint64_t trace_bag_hash = 1469598103934665603ULL;
            for (auto index : trace_sorted_samples) { trace_bag_hash ^= static_cast<uint64_t>(index); trace_bag_hash *= 1099511628211ULL; }
            std::fprintf(stderr, "SPACING_RNG_TRACE samples=%llu bins=%llu modes=%llu max_frequency=%llu sample_hash=%llu bag_hash=%llu\\n",
                (unsigned long long)SAMPLES, (unsigned long long)dist_map.size(),
                (unsigned long long)trace_modal_bins, (unsigned long long)max_val,
                (unsigned long long)trace_hash, (unsigned long long)trace_bag_hash);
'''
    replace(anchor, trace + anchor)
    return text


def parse_trace(text):
    pattern = r'^SPACING_RNG_TRACE samples=(\d+) bins=(\d+) modes=(\d+) max_frequency=(\d+) sample_hash=(\d+) bag_hash=(\d+)$'
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError('Missing or ambiguous diagnostic trace')
    fields = ('samples', 'bins', 'modes', 'max_frequency', 'sample_hash', 'bag_hash')
    return dict(zip(fields, map(int, matches[0])))


def run_experiment(source, scratch, repeats=20):
    source, scratch = source.resolve(), scratch.resolve()
    if scratch.exists() or scratch.is_relative_to(source) or source.is_relative_to(scratch) or not 2 <= repeats <= 100:
        raise ScaffoldError('Invalid experiment scratch or repeat count')
    header = (source/'fastoutlierfilter.hpp').read_text()
    transformed = {name: transform(header, name) for name in VARIANTS}
    scratch.mkdir(parents=True)
    binaries = {}
    for name in VARIANTS:
        tree = scratch/name; shutil.copytree(source, tree)
        (tree/'fastoutlierfilter.hpp').write_text(transformed[name])
        (tree/'FPCFilter.h').write_text('#define FPCFilter_VERSION_MAJOR 0\n#define FPCFilter_VERSION_MINOR 2\n')
        proc = subprocess.run(['g++', '-std=c++17', '-O2', '-fopenmp', '-I', str(tree), str(tree/'main.cpp'), '-o', str(tree/'filter')], capture_output=True, timeout=180)
        if proc.returncode: raise ScaffoldError('Synthetic diagnostic build failed')
        binaries[name] = tree/'filter'
    fixtures = {
        'mixed16': [(i*.05, 0., 0.) for i in range(8)] + [(10.+i*2., 3., 0.) for i in range(8)],
        'mixed64': [(i*.03, float(i%3)*.02, 0.) for i in range(32)] + [(10.+i*.7, float(i%5)*.3, 0.) for i in range(32)],
    }
    # Fixed seed yields eight draws from each group; sampled members of the
    # spread group are interior positions with identical spacing bins.
    group_a = {0, 1, 2, 3, 4, 6, 7, 13}
    positions = iter([1, 2, 3, 0, 7, 6, 4, 5])
    fixtures['tie16'] = [(0., 0., 0.) if i in group_a else (10.+2.*next(positions), 3., 0.) for i in range(16)]
    report = {}
    for fixture_name, coords in fixtures.items():
        inp = scratch/(fixture_name+'.ply'); write_ply(inp, coords, True)
        report[fixture_name] = {'points': len(coords), 'variants': {}}
        for name, executable in binaries.items():
            report[fixture_name]['variants'][name] = {}
            for threads in (1, 2, 4):
                stats = scratch/'stats.json'; out = scratch/'out.ply'
                spacings, hashes, bags, modes, output_hashes, output_counts = [], [], [], [], [], []
                for _ in range(repeats):
                    stats.unlink(missing_ok=True); out.unlink(missing_ok=True)
                    proc = subprocess.run([str(executable), '--input', str(inp), '--output', str(out), '--stats', str(stats), '--std', '5', '--meank', '16', '--concurrency', str(threads)], capture_output=True, text=True, timeout=30)
                    if proc.returncode or not stats.is_file() or not out.is_file(): raise ScaffoldError('Synthetic diagnostic run failed')
                    trace = parse_trace(proc.stderr)
                    if trace['samples'] != len(coords): raise ScaffoldError('Unexpected sample count')
                    spacings.append(json.loads(stats.read_text())['spacing']); hashes.append(trace['sample_hash']); bags.append(trace['bag_hash']); modes.append(trace['modes'])
                    output_hashes.append(hashlib.sha256(out.read_bytes()).hexdigest()); output_counts.append(ply_count(out))
                report[fixture_name]['variants'][name][str(threads)] = {
                    'runs': repeats, 'spacing_frequencies': {str(k):v for k,v in sorted(Counter(spacings).items())},
                    'unique_sample_sequences': len(set(hashes)), 'unique_sample_multisets': len(set(bags)), 'modal_bin_counts': {str(k):v for k,v in sorted(Counter(modes).items())},
                    'unique_output_bytes': len(set(output_hashes)), 'output_point_counts': sorted(set(output_counts))}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path); parser.add_argument('scratch', type=Path)
    parser.add_argument('--repeats', type=int, default=20)
    args = parser.parse_args()
    print(json.dumps(run_experiment(args.source, args.scratch, args.repeats), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
