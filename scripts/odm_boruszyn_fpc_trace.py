"""Instrument pinned FPCFilter for private replay; emit aggregate counts only."""
import hashlib
import re
from pathlib import Path
from common import ScaffoldError

PINNED = 'e5e1156438d3af7ce6edffc358d5ccd22a934651b9fb39660c8034f070fb12d8'
FIELDS = ('points', 'requested', 'returned_min', 'returned_max', 'short_queries',
          'finite_distances', 'threshold_finite', 'stdev_zero', 'less', 'equal', 'greater', 'unordered')


def instrument_text(text):
    if hashlib.sha256(text.encode()).hexdigest() != PINNED:
        raise ScaffoldError('Unexpected FPCFilter source digest')
    def replace_once(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ScaffoldError('Unexpected FPCFilter trace anchor')
        text = text.replace(old, new, 1)
    replace_once('        void knnSearch(PlyPoint& point, size_t k,', '        size_t knnSearch(PlyPoint& point, size_t k,')
    replace_once('            tree->findNeighbors(resultSet, &pt[0], this->params);\n',
                 '            tree->findNeighbors(resultSet, &pt[0], this->params);\n            return resultSet.size();\n')
    replace_once('            distances.resize(np, 0.0);', '            distances.resize(np, 0.0);\n            std::vector<size_t> trace_returned(np, 0);')
    replace_once('                    knnSearch(file.points[i], count, indices, sqr_dists);',
                 '                    trace_returned[i] = knnSearch(file.points[i], count, indices, sqr_dists);')
    marker = '            double threshold = mean + multiplier * stdev;\n'
    snippet = r'''
            size_t trace_min = np ? count : 0, trace_max = 0, trace_short = 0, trace_finite = 0;
            size_t trace_less = 0, trace_equal = 0, trace_greater = 0, trace_unordered = 0;
            for (size_t i = 0; i < np; ++i) {
                trace_min = std::min(trace_min, trace_returned[i]);
                trace_max = std::max(trace_max, trace_returned[i]);
                if (trace_returned[i] < count) ++trace_short;
                if (std::isfinite(distances[i])) ++trace_finite;
                if (distances[i] < threshold) ++trace_less;
                else if (distances[i] == threshold) ++trace_equal;
                else if (distances[i] > threshold) ++trace_greater;
                else ++trace_unordered;
            }
            std::fprintf(stderr, "BORUSZYN_FPC_TRACE_V1 points=%llu requested=%llu returned_min=%llu returned_max=%llu short_queries=%llu finite_distances=%llu threshold_finite=%u stdev_zero=%u less=%llu equal=%llu greater=%llu unordered=%llu\n", (unsigned long long)np, (unsigned long long)count, (unsigned long long)trace_min, (unsigned long long)trace_max, (unsigned long long)trace_short, (unsigned long long)trace_finite, (unsigned)std::isfinite(threshold), (unsigned)(stdev == 0), (unsigned long long)trace_less, (unsigned long long)trace_equal, (unsigned long long)trace_greater, (unsigned long long)trace_unordered);
            std::fflush(stderr);
'''
    replace_once(marker, marker + snippet)
    replace_once('#include <iostream>', '#include <iostream>\n#include <cstdio>')
    return text


def instrument(source):
    path = Path(source)/'fastoutlierfilter.hpp'
    if path.is_symlink() or not path.is_file():
        raise ScaffoldError('Unsafe FPCFilter source')
    path.write_text(instrument_text(path.read_text()))


def parse_trace(text):
    pattern = r'BORUSZYN_FPC_TRACE_V1 ' + r'\s+'.join(re.escape(f)+r'=(\d+)' for f in FIELDS)
    matches = re.findall(pattern, text)
    return {'present': bool(matches), 'runs': [dict(zip(FIELDS, map(int, row))) for row in matches],
            'scope': 'Separate instrumented replay; same reported options, not the original process. Does not expose coordinates.'}


def parse_filter_settings(text):
    # ODM and FPCFilter print other content, including paths; retain fixed fields only.
    marker = text.rfind('*** FPCFilter - v')
    if marker < 0:
        return {'available': False, 'reason': 'fpc_log_not_found'}
    section = text[marker:]
    if 'Pipeline done in ' not in section:
        return {'available': False, 'reason': 'fpc_pipeline_not_completed'}
    section = section.split('Pipeline done in ', 1)[0]
    def number(name):
        match = re.search(r'(?m)^\s*'+name+r'\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*$', section)
        return match.group(1) if match else None
    std, meank, concurrency = number('std'), number('meanK'), number('concurrency')
    crop_skipped, sampling_skipped = 'Skipping crop' in section, 'Skipping sampling' in section
    filtering = 'Statistical filtering' in section
    if not (std and meank and concurrency and crop_skipped and sampling_skipped and filtering):
        return {'available': False, 'reason': 'unsupported_or_missing_settings'}
    if not meank.isdigit() or not concurrency.isdigit() or not (1 <= int(meank) <= 10000 and 1 <= int(concurrency) <= 128 and 0 < float(std) < 10000):
        return {'available': False, 'reason': 'invalid_settings'}
    return {'available': True, 'std': float(std), 'meank': int(meank), 'concurrency': int(concurrency),
            'crop_skipped': True, 'sampling_skipped': True, 'statistical_filtering': True}
