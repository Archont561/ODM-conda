import hashlib
import io
import json
import tarfile
import pytest
from common import ScaffoldError
import opensfm_full_asset_source_review as review


def fixture(tmp_path):
    archive=tmp_path/'source.tar.gz'; entries=[]
    with tarfile.open(archive,'w:gz') as tar:
        for name in review.ASSETS:
            data=name.encode(); ti=tarfile.TarInfo('root/opensfm/'+name);ti.size=len(data)
            tar.addfile(ti,io.BytesIO(data))
            entries.append({'path':review.PACKAGE_ROOT+name,'size':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    return archive,{'payload':entries,'package':{'sha256':'a'*64}},digest


def manifest_hash(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def test_asset_comparison_and_failure_on_tampering(tmp_path):
    archive,manifest,digest=fixture(tmp_path)
    result=review.compare(archive,manifest,digest,'root/',manifest_hash(manifest))
    assert len(result['assets'])==7 and all(row['matches_historical_manifest'] for row in result['assets'])
    manifest['payload'][0]['sha256']='0'*64
    with pytest.raises(ScaffoldError,match='mismatch'):review.compare(archive,manifest,digest,'root/',manifest_hash(manifest))
    with pytest.raises(ScaffoldError,match='archive'):review.compare(archive,manifest,'0'*64,'root/',manifest_hash(manifest))


def test_duplicate_manifest_path_rejected(tmp_path):
    archive,manifest,digest=fixture(tmp_path);manifest['payload'].append(manifest['payload'][0])
    with pytest.raises(ScaffoldError,match='Duplicate'):review.compare(archive,manifest,digest,'root/',manifest_hash(manifest))


def test_historical_manifest_digest_required(tmp_path):
    archive,manifest,digest=fixture(tmp_path)
    with pytest.raises(ScaffoldError,match='manifest digest'):
        review.compare(archive,manifest,digest,'root/','0'*64)
