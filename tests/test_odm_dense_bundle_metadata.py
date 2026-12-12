import json

import pytest

import odm_dense_bundle_metadata as review
from common import ScaffoldError, sha256


def test_metadata_counts_are_not_license_approval():
    index = {'name': 'sample', 'version': '1', 'build': 'research_0',
             'subdir': 'linux-64', 'license': 'LicenseRef-Unreviewed'}
    result = review.package_metadata(index, {'info/licenses/LICENSE': b'license'},
                                     {'share/licenses/sample/NOTICE': b'notice', 'lib/python/site-packages/sample.dist-info/licenses/LICENSE': b'license'}, 'a'*64)
    assert result['declared_license'] == 'LicenseRef-Unreviewed'
    assert result['metadata_license_file_count'] == result['installed_share_license_file_count'] == 1
    assert result['installed_dist_info_license_file_count'] == 1
    assert review.package_metadata(index | {'license': 'unsafe\nvalue'}, {}, {}, 'a'*64)['declared_license'] == 'UNRECOGNIZED_METADATA'
    with pytest.raises(ScaffoldError):
        review.package_metadata(index | {'name': '../unsafe'}, {}, {}, 'a'*64)


def test_summarize_anchors_and_checks_local_package_inventory(tmp_path, monkeypatch):
    channel = tmp_path/'channel/linux-64'
    channel.mkdir(parents=True)
    package = channel/'sample-1-research_0.conda'
    package.write_bytes(b'candidate')
    identity = {'name': 'sample', 'version': '1', 'build': 'research_0',
                'sha256': sha256(package), 'binary_package_url': 'http://127.0.0.1/linux-64/sample.conda'}
    (tmp_path/'conda-inventory.json').write_text(json.dumps({'packages': [identity]}))
    seen = []
    monkeypatch.setattr(review, 'verify', lambda bundle, expected_manifest_sha: seen.append(expected_manifest_sha))
    index = {'name': 'sample', 'version': '1', 'build': 'research_0', 'subdir': 'linux-64'}
    monkeypatch.setattr(review, 'read_package', lambda _: ({'info/index.json': json.dumps(index).encode()}, {}))
    report = review.summarize(tmp_path, 'a'*64)
    assert seen == ['a'*64] and report['local_package_count'] == report['inventory_count'] == 1
    assert report['packages'][0]['declared_license'] == 'NOT_DECLARED'
    assert 'not source correspondence' in report['scope']
    (tmp_path/'conda-inventory.json').write_text(json.dumps({'packages': [identity | {'sha256': 'b'*64}]}))
    with pytest.raises(ScaffoldError, match='does not match'):
        review.summarize(tmp_path, 'a'*64)
    with pytest.raises(ScaffoldError, match='independent'):
        review.summarize(tmp_path, '')


def test_recorded_exact_bundle_metadata_distinguishes_notice_locations():
    from common import ROOT
    evidence = json.loads((ROOT/'research/odm-dense-exact-package-metadata-evidence.json').read_text())
    packages = {item['name']: item for item in evidence['packages']}
    assert evidence['summary']['inventory_count'] == 443
    assert evidence['summary']['local_package_count'] == len(packages) == 17
    assert sum(item['declared_license'] == 'LicenseRef-Unreviewed' for item in packages.values()) == 9
    assert packages['odm-research-pyodm']['installed_dist_info_license_file_count'] == 1
    assert packages['odm-research-pyodm']['installed_share_license_file_count'] == 0
    assert packages['openmvs-dense-research']['metadata_license_file_count'] == 5
    assert packages['odm-dense-research']['sha256'] == '72ec8e7b669d5d0c645aaaf598a98a17fceeb13358eeddefb9e9f92e0fdf5baf'
    assert any('not a license conclusion' in item for item in evidence['limitations'])
