#!/usr/bin/env python3
"""Stage a non-distributable full OpenSfM trial with two conservative notices."""
from pathlib import Path

from common import ROOT, ScaffoldError, sha256
from prepare_opencv413_research import prepare

NOTICES = {
    'mapillary-opensfm-2019-BSD-2-Clause.txt': '541dafb605fb0f23df51c92cd6c8970a4d10d5e7bb7be9e6f91df798d997ec9e',
    'opensfm-openmvs-README.opensfm.txt': '92939dfef2397588f3f7969b991b8b70a1d7eaaf43dac55d21a696d507bb0c39',
}


def prepare_trial(destination: Path, root: Path = ROOT) -> None:
    for name, digest in NOTICES.items():
        notice = root / 'research/notices' / name
        if notice.is_symlink() or not notice.is_file() or sha256(notice) != digest:
            raise ScaffoldError(f'Missing or modified trial notice: {name}')
    prepare(destination, root=root)
    recipe = destination / 'research/recipes/opensfm-odm/recipe.yaml'
    text = recipe.read_text()
    marker = 'build:\n  number: 5\n'
    if text.count(marker) != 1 or text.count('>=4.12,<4.13') != 2:
        raise ScaffoldError('Unexpected full OpenSfM trial recipe')
    text = text.replace('>=4.12,<4.13', '>=4.13,<4.14')
    text = text.replace(marker, marker + '  string: research_notices_opencv413_${{ hash }}_5\n')
    recipe.write_text('# PRIVATE NOTICE TRIAL; NOT A RELEASE\n' + text)
    builder = destination / 'scripts/build_open_research.py'
    code = builder.read_text()
    marker = '        copy_notices({dest: (source / rel, digest) for dest, (rel, digest) in OPENSFM_NOTICES.items()}, license_dir)\n'
    if code.count(marker) != 1:
        raise ScaffoldError('Unexpected research notice builder')
    added = "        if name == 'opensfm-odm':\n            copy_notices({name: (ROOT / 'research/notices' / name, digest) for name, digest in " + repr(NOTICES) + ".items()}, license_dir)\n"
    builder.write_text(code.replace(marker, marker + added))


def verify_trial_notices(payload: dict[str, bytes]) -> None:
    from research_license_notices import verify_notices
    prefix = 'share/licenses/opensfm-odm/'
    verify_notices(payload, {prefix + name: digest for name, digest in NOTICES.items()})
