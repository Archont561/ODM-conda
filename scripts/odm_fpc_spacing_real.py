"""Private aggregate-only comparison of FPC spacing diagnostic binaries.

Runs on an independently reconstructed cloud. Subsets are deterministic
record-index samples, not independent datasets. No cloud or raw log is emitted.
"""
from collections import Counter
import hashlib
import json
import math
import subprocess
from pathlib import Path

from odm_boruszyn_fpc_replay import ply_count
from odm_fpc_real_subset import subset
from fpcfilter_spacing_rng_experiment import parse_trace

VARIANTS = ('unseeded_shared', 'unseeded_presampled_tiebreak',
            'fixed_presampled', 'fixed_presampled_tiebreak')


def summarize(rows):
    if not rows:
        raise ValueError('No spacing trials')
    return {'runs': len(rows),
            'spacing_frequencies': {str(k): v for k, v in sorted(Counter(r['spacing'] for r in rows).items())},
            'modal_bin_frequencies': {str(k): v for k, v in sorted(Counter(r['modes'] for r in rows).items())},
            'unique_sample_sequences': len({r['sample_hash'] for r in rows}),
            'unique_sample_multisets': len({r['bag_hash'] for r in rows}),
            'unique_output_bytes': len({r['output_hash'] for r in rows}),
            'output_point_counts': sorted({r['output_points'] for r in rows})}


def compare(source, binaries, work, env, settings, odm_output=None):
    if not (settings.get('available') and settings.get('crop_skipped') and settings.get('sampling_skipped') and settings.get('statistical_filtering')):
        raise ValueError('Unsupported or unknown filter settings')
    if set(binaries) != set(VARIANTS):
        raise ValueError('Missing diagnostic filter variants')
    total = ply_count(source)
    if total is None or total < 17:
        raise ValueError('Full cloud too small for this spacing experiment')
    work.mkdir()
    cases = [('64', 64, 12), ('1024', 1024, 8), ('full', total, 3)]
    report = {'original_input_points': total, 'settings': settings, 'cases': {}}
    for label, count, repeats in cases:
        if count > total:
            continue
        directory = work/label; directory.mkdir()
        selected = directory/'input.ply'
        if label == 'full':
            selected = Path(source)
        else:
            subset(source, selected, count)
        rows_by_variant = {}
        for variant in VARIANTS:
            rows_by_variant[variant] = {}
            for threads in (1, 2, 4):
                rows = []
                output, stats = directory/'out.ply', directory/'stats.json'
                for _ in range(repeats):
                    output.unlink(missing_ok=True); stats.unlink(missing_ok=True)
                    command = [str(binaries[variant]), '--input', str(selected), '--output', str(output), '--stats', str(stats),
                               '--std', str(settings['std']), '--meank', str(settings['meank']), '--concurrency', str(threads)]
                    proc = subprocess.run(command, env=env, capture_output=True, text=True, timeout=180)
                    if proc.returncode or not stats.is_file() or not output.is_file():
                        raise RuntimeError('Private spacing filter execution failed')
                    trace = parse_trace(proc.stderr)
                    if trace['samples'] != min(count, 10000):
                        raise ValueError('Unexpected spacing sample count')
                    value = json.loads(stats.read_text()).get('spacing')
                    points = ply_count(output)
                    if type(value) not in (int, float) or not math.isfinite(value) or points is None:
                        raise ValueError('Invalid aggregate spacing output')
                    rows.append({'spacing': value, 'modes': trace['modes'], 'sample_hash': trace['sample_hash'],
                                 'bag_hash': trace['bag_hash'], 'output_hash': hashlib.sha256(output.read_bytes()).hexdigest(),
                                 'output_points': points})
                rows_by_variant[variant][str(threads)] = rows
        fixed = [r for values in rows_by_variant['fixed_presampled_tiebreak'].values() for r in values]
        all_rows = [r for threads in rows_by_variant.values() for values in threads.values() for r in values]
        report['cases'][label] = {'input_points': count, 'repeats_per_configuration': repeats,
             'variants': {variant: {t: summarize(rows) for t, rows in threads.items()} for variant, threads in rows_by_variant.items()},
             'fixed_tiebreak_same_sample_sequence_all_threads': len({r['sample_hash'] for r in fixed}) == 1,
             'fixed_tiebreak_same_spacing_all_threads': len({r['spacing'] for r in fixed}) == 1,
             'all_diagnostic_ply_bytes_equal': len({r['output_hash'] for r in all_rows}) == 1}
        if label == 'full' and odm_output is not None and Path(odm_output).is_file():
            odm_hash = hashlib.sha256(Path(odm_output).read_bytes()).hexdigest()
            baseline_rows = [r for values in rows_by_variant['unseeded_shared'].values() for r in values]
            report['cases'][label]['odm_ply_matches_all_original_replays'] = all(r['output_hash'] == odm_hash for r in baseline_rows)
    report['scope'] = ('Separate instrumented filter replays; subsets are deterministic record-index selections from one cloud, '
                       'not independent datasets. Random seed remains random in the proposed sampler; fixed seed and tie rule are diagnostic controls.')
    return report


def annotation_records(case, report):
    """Split aggregate-only reports below GitHub's annotation message limit."""
    if case not in ('repeat_1', 'repeat_2'):
        raise ValueError('Invalid case')
    records = [{'case': case, 'kind': 'metadata', 'original_input_points': report['original_input_points'],
                'settings': report['settings'], 'odm_spacing': report.get('odm_spacing')}]
    for label, data in report['cases'].items():
        if label not in ('64', '1024', 'full'):
            raise ValueError('Invalid subset label')
        summary = {k: v for k, v in data.items() if k != 'variants'}
        records.append({'case': case, 'kind': 'summary', 'subset': label, **summary})
        for variant, threads in data['variants'].items():
            if variant not in VARIANTS:
                raise ValueError('Invalid filter variant')
            for thread, metrics in threads.items():
                if thread not in ('1', '2', '4'):
                    raise ValueError('Invalid thread count')
                records.append({'case': case, 'kind': 'variant', 'subset': label, 'variant': variant,
                                'threads': int(thread), 'metrics': metrics})
    if any(len(json.dumps(record, sort_keys=True).encode()) > 3000 for record in records):
        raise ValueError('Aggregate annotation exceeds safe size')
    return records
