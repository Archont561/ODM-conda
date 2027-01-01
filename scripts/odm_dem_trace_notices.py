"""Emit only validated aggregate diagnostics from a private Actions spool.

Each case/subset is a separate Actions step so the step-level notice limit
cannot silently discard the rest. Missing reports are normal after earlier
failures; an `always()` reporter never changes the failed study step's result.
"""
import json
import math
import os
import re
import sys
from pathlib import Path

from odm_dem_trace_instrument import PREFIX, pack_traces, parse_trace
from odm_fpc_spacing_real import VARIANTS

CASES = ('repeat_1', 'repeat_2')
SUBSETS = ('64', '1024', 'full')
PHASES = ('initialization', 'candidate_build', 'package_build', 'prefix_install', 'dataset_prepare',
          'fpc_diagnostic_build', 'instrument_private_dem_sources',
          'repeat_1_baseline_pipeline', 'repeat_2_baseline_pipeline',
          'repeat_1_private_spacing_replay', 'repeat_2_private_spacing_replay', 'complete')
STAGES = ('unknown', 'dataset', 'split', 'merge', 'opensfm', 'openmvs', 'odm_filterpoints',
          'odm_meshing', 'mvs_texturing', 'odm_georeferencing', 'odm_dem', 'odm_orthophoto',
          'odm_report', 'odm_postprocess')
REASONS = ('none', 'candidate_build_failed', 'baseline_process_failed', 'missing_output',
           'dsm_constant', 'dsm_empty_or_nonfinite', 'dsm_invalid_structure',
           'dsm_validation_failed', 'trace_incomplete', 'spacing_replay_failed',
           'unexpected_error')


def safe_dir(value):
    root = Path(value)
    runner = Path(os.environ.get('RUNNER_TEMP', ''))
    if (not root.is_absolute() or not runner.is_absolute() or root.is_symlink() or
            not root.resolve().is_relative_to(runner.resolve()) or root.resolve() == runner.resolve()):
        raise ValueError('Unsafe diagnostics spool')
    return root


def save(spool, name, payload):
    if name not in ('status', 'identity', 'repeat_1', 'repeat_2', 'spacing_repeat_1', 'spacing_repeat_2'):
        raise ValueError('Invalid diagnostics report name')
    spool.mkdir(mode=0o700, parents=True, exist_ok=True)
    if spool.is_symlink():
        raise ValueError('Unsafe diagnostics spool')
    target = spool/(name+'.json')
    temp = spool/(name+'.tmp')
    if target.is_symlink() or temp.is_symlink():
        raise ValueError('Unsafe diagnostics file')
    text = json.dumps(payload, sort_keys=True, allow_nan=False)
    if len(text.encode()) > 1000000:
        raise ValueError('Diagnostics report too large')
    temp.write_text(text)
    os.replace(temp, target)


def read(spool, name):
    target = spool/(name+'.json')
    if not target.exists():
        return None
    if target.is_symlink() or not target.is_file() or target.stat().st_size > 1000000:
        raise ValueError('Unsafe diagnostics file')
    return json.loads(target.read_text())


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _count(value):
    return type(value) is int and value >= 0


def status_payload(data):
    if (not isinstance(data, dict) or set(data) != {'phase', 'reason'} or
            data['phase'] not in PHASES or data['reason'] not in REASONS):
        raise ValueError('Invalid study status')
    return data



def identity_payload(data):
    keys = {'opensfm_sha256','fpcfilter_sha256','openmvs_sha256','odm_sha256','lock_sha256','private_dem_overlay'}
    if not isinstance(data, dict) or set(data) != keys or data['private_dem_overlay'] is not True:
        raise ValueError('Invalid candidate identity')
    if any(not isinstance(data[k], str) or re.fullmatch(r'[0-9a-f]{64}', data[k]) is None for k in keys - {'private_dem_overlay'}):
        raise ValueError('Invalid candidate digest')
    return data

def baseline_payload(data, case):
    keys = {'case', 'returncode', 'validation', 'reason', 'last_stage', 'cloud_counts', 'dsm', 'trace'}
    if not isinstance(data, dict) or set(data) != keys or data['case'] != case:
        raise ValueError('Invalid baseline report')
    if data['last_stage'] not in STAGES:
        raise ValueError('Invalid last stage')
    if type(data['returncode']) is not int or data['validation'] not in ('passed', 'failed', 'not_run') or data['reason'] not in REASONS:
        raise ValueError('Invalid baseline status')
    if not isinstance(data['cloud_counts'], dict) or set(data['cloud_counts']) != {'input', 'filtered', 'georeferenced'}:
        raise ValueError('Invalid cloud counts')
    if any(v is not None and not _count(v) for v in data['cloud_counts'].values()):
        raise ValueError('Invalid cloud count')
    dsm = data['dsm']
    if not isinstance(dsm, dict) or set(dsm) != {'dimensions', 'minimum', 'maximum', 'valid_pixels', 'masked_pixels'}:
        raise ValueError('Invalid DSM summary')
    if dsm['dimensions'] is not None and (not isinstance(dsm['dimensions'], list) or len(dsm['dimensions']) != 2 or any(not _count(x) or x == 0 for x in dsm['dimensions'])):
        raise ValueError('Invalid DSM dimensions')
    if any(v is not None and not _finite(v) for v in (dsm['minimum'], dsm['maximum'])):
        raise ValueError('Invalid DSM range')
    if any(v is not None and not _count(v) for v in (dsm['valid_pixels'], dsm['masked_pixels'])):
        raise ValueError('Invalid DSM counts')
    if not isinstance(data['trace'], list) or len(data['trace']) > 40:
        raise ValueError('Invalid DSM traces')
    for item in data['trace']:
        if len(parse_trace(PREFIX+json.dumps(item, allow_nan=False))) != 1:
            raise ValueError('Invalid DSM trace')
    return data



def classify_validation(returncode, stderr):
    if returncode == 0:
        return 'none'
    if 'DSM is constant; no elevation variation' in stderr:
        return 'dsm_constant'
    if 'DSM has no valid pixels or has unmasked nonfinite pixels' in stderr:
        return 'dsm_empty_or_nonfinite'
    if any(message in stderr for message in ('DSM must have positive dimensions and one band',
                                             'invalid DSM geotransform', 'DSM requires a projected CRS')):
        return 'dsm_invalid_structure'
    return 'dsm_validation_failed'

def _metrics(metrics):
    keys = {'runs', 'spacing_frequencies', 'modal_bin_frequencies', 'unique_sample_sequences',
            'unique_sample_multisets', 'unique_output_bytes', 'output_point_counts'}
    if not isinstance(metrics, dict) or set(metrics) != keys:
        raise ValueError('Invalid spacing metrics')
    if any(not _count(metrics[k]) for k in ('runs', 'unique_sample_sequences', 'unique_sample_multisets', 'unique_output_bytes')):
        raise ValueError('Invalid spacing counts')
    if not isinstance(metrics['output_point_counts'], list) or any(not _count(v) for v in metrics['output_point_counts']):
        raise ValueError('Invalid output counts')
    for name in ('spacing_frequencies', 'modal_bin_frequencies'):
        values = metrics[name]
        if not isinstance(values, dict) or len(values) > 100:
            raise ValueError('Invalid frequency list')
        for key, count in values.items():
            try:
                number = float(key)
            except (TypeError, ValueError):
                raise ValueError('Invalid frequency key') from None
            if not math.isfinite(number) or number < 0 or not _count(count):
                raise ValueError('Invalid frequency value')
    return metrics


def spacing_payload(data, case, subset):
    if not isinstance(data, dict) or set(data) != {'case', 'report'} or data['case'] != case:
        raise ValueError('Invalid spacing report')
    report = data['report']
    if not isinstance(report, dict) or subset not in report.get('cases', {}):
        return []
    case_data = report['cases'][subset]
    allowed = {'input_points', 'repeats_per_configuration', 'variants',
               'fixed_tiebreak_same_sample_sequence_all_threads', 'fixed_tiebreak_same_spacing_all_threads',
               'all_diagnostic_ply_bytes_equal', 'odm_ply_matches_all_original_replays'}
    if not isinstance(case_data, dict) or set(case_data) - allowed or not {'input_points','repeats_per_configuration','variants'} <= set(case_data):
        raise ValueError('Invalid spacing case')
    if not _count(case_data['input_points']) or not _count(case_data['repeats_per_configuration']):
        raise ValueError('Invalid spacing case size')
    summary = {k: v for k, v in case_data.items() if k != 'variants'}
    for name in set(summary) - {'input_points','repeats_per_configuration'}:
        if type(summary[name]) is not bool:
            raise ValueError('Invalid spacing comparison')
    variants = case_data['variants']
    if not isinstance(variants, dict) or set(variants) != set(VARIANTS):
        raise ValueError('Invalid spacing variants')
    output = [{'case':case, 'subset':subset, 'summary':summary}]
    for variant in VARIANTS:
        threads = variants[variant]
        if not isinstance(threads, dict) or set(threads) != {'1', '2', '4'}:
            raise ValueError('Invalid spacing threads')
        output.append({'case':case, 'subset':subset, 'variant':variant,
                       'threads':{k:_metrics(v) for k,v in threads.items()}})
    return output


def emit(title, payload):
    text = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False)
    if len(text.encode()) > 3000:
        raise ValueError('Notice exceeds safe length')
    print('::notice title='+title+'::'+text, flush=True)


def main():
    if len(sys.argv) < 3:
        raise ValueError('Missing diagnostics reporter arguments')
    spool = safe_dir(os.environ.get('ODM_DEM_TRACE_SPOOL', ''))
    kind, case = sys.argv[1], sys.argv[2]
    if kind == 'status' and case == 'study' and len(sys.argv) == 3:
        data = read(spool, 'status')
        if data is not None: emit('DSM study status', status_payload(data))
        identity = read(spool, 'identity')
        if identity is not None: emit('DSM study identities', identity_payload(identity))
    elif kind == 'baseline' and case in CASES and len(sys.argv) == 3:
        data = read(spool, case)
        if data is None: return
        data = baseline_payload(data, case)
        emit('DSM baseline', {k:v for k,v in data.items() if k != 'trace'})
        if data['trace']:
            for packed in pack_traces(case, data['trace']):
                print('::notice title=DSM trace aggregate::'+packed, flush=True)
    elif kind == 'spacing' and case in CASES and len(sys.argv) == 4 and sys.argv[3] in SUBSETS:
        data = read(spool, 'spacing_'+case)
        if data is not None:
            for row in spacing_payload(data, case, sys.argv[3]): emit('Spacing aggregate', row)
    else:
        raise ValueError('Invalid diagnostics reporter arguments')


if __name__ == '__main__':
    main()
