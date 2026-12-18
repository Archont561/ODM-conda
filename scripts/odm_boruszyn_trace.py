"""Extract only allowlisted numeric settings from private ODM stage logs."""
import math
import re


def parse_stage_log(text):
    result = {}
    match = re.search(r'Depthmap resolution set to:\s*(\d+)px', text)
    if match:
        result['depthmap_resolution_px'] = int(match.group(1))
    command_lines = [line for line in text.splitlines() if 'renderdem ' in line and '--radiuses ' in line]
    if command_lines:
        line = command_lines[-1]
        settings = {}
        for flag in ('resolution', 'decimation', 'classification', 'max-tiles'):
            match = re.search(r'--' + flag + r'\s+(-?\d+(?:\.\d+)?)\b', line)
            if match:
                value = float(match.group(1))
                if math.isfinite(value):
                    settings[flag.replace('-', '_')] = value
        match = re.search(r'--radiuses\s+([0-9.,]+)', line)
        if match:
            radii = [float(v) for v in match.group(1).split(',')]
            if all(math.isfinite(v) and v >= 0 for v in radii):
                settings['radii'] = radii
        result['renderdem'] = settings
    low = text.lower()
    result['openmvs_oom_fallback'] = "openmvs ran out of memory" in low
    result['openmvs_visibility_fallback'] = "visibility checks will be skipped" in low
    return result
