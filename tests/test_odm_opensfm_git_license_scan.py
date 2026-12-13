import json
import subprocess

import pytest

from common import ROOT, ScaffoldError
import odm_opensfm_git_license_scan as scanner


def git(repository, *args):
    return subprocess.check_output(['git', '-C', str(repository), *args], text=True).strip()


def test_scan_checks_exact_git_tree_and_ignores_untracked(tmp_path, monkeypatch):
    repo = tmp_path/'repo'
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    (repo/'LICENSE').write_text('GNU Affero General Public License\n')
    (repo/'file.py').write_text('# BSD\n')
    (repo/'binary').write_bytes(b'BSD\0not text')
    git(repo, 'add', 'LICENSE', 'file.py', 'binary')
    git(repo, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
        '-c', 'commit.gpgsign=false', 'commit', '-qm', 'test fixture')
    commit = git(repo, 'rev-parse', 'HEAD')
    monkeypatch.setitem(scanner.PRIMARY, 'commit', commit)
    (repo/'untracked.txt').write_text('nonprofit')
    result = scanner.scan(repo)
    assert result['tracked_files'] == 3
    assert result['utf8_text_files'] == 2
    assert result['non_utf8_or_nul_files'] == 1
    assert result['marker_counts']['agpl'] == 1
    assert result['marker_counts']['bsd'] == 1
    assert result['marker_counts']['nonprofit'] == 0
    (repo/'file.py').write_text('# changed')
    with pytest.raises(ScaffoldError, match='differs from pinned Git blob'):
        scanner.scan(repo)


def test_scan_rejects_wrong_commit_and_symlink(tmp_path, monkeypatch):
    repo = tmp_path/'repo'
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    (repo/'file.py').write_text('text')
    git(repo, 'add', 'file.py')
    git(repo, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
        '-c', 'commit.gpgsign=false', 'commit', '-qm', 'test fixture')
    monkeypatch.setitem(scanner.PRIMARY, 'commit', '0' * 40)
    with pytest.raises(ScaffoldError, match='not the pinned revision'):
        scanner.scan(repo)
    monkeypatch.setitem(scanner.PRIMARY, 'commit', git(repo, 'rev-parse', 'HEAD'))
    (repo/'file.py').unlink()
    (repo/'file.py').symlink_to('/dev/null')
    with pytest.raises(ScaffoldError, match='Symlink'):
        scanner.scan(repo)


def test_recorded_scan_identifies_scope_and_source_hashes():
    evidence = json.loads((ROOT/'research/odm-opensfm-git-license-scan-evidence.json').read_text())
    assert evidence['commit'] == 'c5328439465e6ace011f39077d1077d7b1cdd65d'
    assert evidence['tracked_files'] == evidence['utf8_text_files'] + evidence['non_utf8_or_nul_files'] == 584
    assert evidence['gitlinks_not_scanned']['opensfm/src/third_party/pybind11'] == 'a2e59f0e7065404b44dfe92a28aca47ba1378dc4'
    assert evidence['notice_filename_sha256']['LICENSE'] == '20b067f86de375aae6db0f283ab2e65de24d537733b89bd58432c101259d84cf'
    assert 'README.md' in evidence['marker_paths']['agpl']
