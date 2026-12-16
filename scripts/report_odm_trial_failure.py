#!/usr/bin/env python3
"""Extract narrowly sanitized error metadata from the one failed research job."""
import json
import re
import subprocess

RUN = '49832811134'
SENSITIVE = re.compile(r'(?i)token|secret|password|credential|signature|authorization|signed|bearer')


def sanitize(line: str) -> str | None:
    # GitHub log prefixes include timestamps; retain only an explicit ERROR tail.
    match = re.search(r'(?i)\b(error|fatal):\s*(.*)', line)
    if not match or SENSITIVE.search(match.group(2)):
        return None
    text = re.sub(r'https?://\S+', '[url]', match.group(2))
    text = re.sub(r'(?<![A-Za-z0-9])/(?:[^\s\'"),;]+)', '[path]', text)
    text = re.sub(r'[^\x20-\x7e]', '?', text)
    return text[:350]


def extract(log: str) -> dict:
    errors = []
    for line in log.splitlines():
        value = sanitize(line)
        if value and value not in errors:
            errors.append(value)
    return {'run_id': RUN, 'error_lines': errors[-5:],
            'oom_marker_seen': bool(re.search(r'(?i)out of memory|oom[-_ ]kill|killed process', log)),
            'scope': 'Filtered log messages; absence of an OOM marker does not prove no OOM. No raw logs retained.'}


def main() -> None:
    result = subprocess.run(['gh', 'run', 'view', RUN, '--log-failed'], capture_output=True, text=True, check=True)
    print('::notice title=ODM trial sanitized failure::' + json.dumps(extract(result.stdout), separators=(',', ':'), sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
