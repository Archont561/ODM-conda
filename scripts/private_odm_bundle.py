#!/usr/bin/env python3
"""Build and replay a private ODM research bundle; never upload or publish it.

A bundle is an exact *binary* replay input, not a source-completeness offer.
It must remain under the owner's access control and is linux-64 only.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import platform
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import yaml
from common import ROOT, ScaffoldError, config, fail_cli, rattler, run, sha256
from private_conda_channel import create as create_channel

PORT = 48179
BASE = ('fpcfilter', 'dem2points', 'fastrasterfilter', 'renderdem', 'mvs-texturing-odm')


def validate_destination(path: Path, root: Path = ROOT) -> None:
    path = Path(path)
    if path.exists() or path.is_symlink() or not path.parent.is_dir() or path.resolve().is_relative_to(Path(root).resolve()):
        raise ScaffoldError('Destination must be new, outside the repository and have an existing parent')


def bundle_files(bundle: Path) -> list[Path]:
    fixed = [bundle/'pixi.toml', bundle/'pixi.lock', bundle/'channel/linux-64/repodata.json', bundle/'channel/noarch/repodata.json']
    files = fixed + sorted((bundle/'channel/linux-64').glob('*.conda'))
    channel=bundle/'channel'
    if any(p.is_symlink() for p in [channel, channel/'linux-64', channel/'noarch']):
        raise ScaffoldError('Unsafe private channel directory')
    if len(files) == len(fixed) or any(p.is_symlink() or not p.is_file() for p in files):
        raise ScaffoldError('Missing or unsafe private bundle file')
    found = {p for p in channel.rglob('*') if p.is_file() or p.is_symlink()}
    if found != set(files[2:]):
        raise ScaffoldError('Unexpected private channel files')
    inventory_path=bundle/'conda-inventory.json'
    if inventory_path.exists() or inventory_path.is_symlink():
        if inventory_path.is_symlink() or not inventory_path.is_file(): raise ScaffoldError('Unsafe Conda inventory')
        files.append(inventory_path)
    return files


def seal(bundle: Path, port: int) -> None:
    if not 1 <= port <= 65535:
        raise ScaffoldError('Invalid loopback port')
    files = bundle_files(bundle)
    record = {'schema_version': 2 if (bundle/'conda-inventory.json').is_file() else 1, 'port': port, 'scope': 'private-research-only',
              'files': {p.relative_to(bundle).as_posix(): sha256(p) for p in files}}
    (bundle/'private-bundle.json').write_text(json.dumps(record, sort_keys=True, indent=2)+'\n')


def verify(bundle: Path, *, expected_manifest_sha: str | None = None) -> int:
    bundle = Path(bundle)
    manifest = bundle/'private-bundle.json'
    if bundle.is_symlink() or not bundle.is_dir() or manifest.is_symlink() or not manifest.is_file():
        raise ScaffoldError('Missing or unsafe private bundle')
    if expected_manifest_sha is not None and (not re.fullmatch(r'[a-f0-9]{64}', expected_manifest_sha) or sha256(manifest) != expected_manifest_sha):
        raise ScaffoldError('Private bundle manifest checksum mismatch')
    data = json.loads(manifest.read_text())
    if data.get('schema_version') not in (1, 2) or data.get('scope') != 'private-research-only' or type(data.get('port')) is not int or not 1 <= data['port'] <= 65535 or not isinstance(data.get('files'), dict):
        raise ScaffoldError('Invalid private bundle manifest')
    files = bundle_files(bundle)
    if (data['schema_version'] == 2) != ((bundle/'conda-inventory.json') in files):
        raise ScaffoldError('Private bundle schema and inventory disagree')
    actual = {p.relative_to(bundle).as_posix(): p for p in files}
    if set(actual) != set(data['files']):
        raise ScaffoldError('Missing or unexpected private bundle files')
    if any(sha256(p) != data['files'][name] for name,p in actual.items()):
        raise ScaffoldError('Private bundle checksum mismatch')
    return data['port']


def candidate_summary(bundle: Path, expected_manifest_sha: str) -> dict:
    """Summarize an externally anchored private bundle; not a publication gate."""
    bundle = Path(bundle)
    if not isinstance(expected_manifest_sha, str) or not re.fullmatch(r'[a-f0-9]{64}', expected_manifest_sha):
        raise ScaffoldError('Candidate summary requires an independent manifest SHA256')
    verify(bundle, expected_manifest_sha=expected_manifest_sha)
    manifest = json.loads((bundle/'private-bundle.json').read_text())
    if manifest['schema_version'] != 2:
        raise ScaffoldError('Candidate summary requires a sealed Conda inventory')
    try:
        inventory = json.loads((bundle/'conda-inventory.json').read_text())
    except (OSError, ValueError) as error:
        raise ScaffoldError('Invalid private Conda inventory') from error
    identities = inventory_identities(inventory)
    records = manifest['files']
    local = [{'filename': Path(name).name, 'sha256': digest}
             for name, digest in sorted(records.items())
             if name.startswith('channel/linux-64/') and name.endswith('.conda')]
    return {'schema_version': 1,
            'scope': ('private research bundle metadata only; not release selection, '
                      'installed-byte verification, source completeness, rights or approval'),
            'manifest_sha256': expected_manifest_sha, 'lock_sha256': records['pixi.lock'],
            'inventory_sha256': records['conda-inventory.json'],
            'inventory_package_count': len(identities), 'local_packages': local}


@contextmanager
def loopback(directory: Path, port: int):
    class Server(http.server.ThreadingHTTPServer):
        allow_reuse_address = True
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    server = Server(('127.0.0.1', port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        yield f'http://127.0.0.1:{port}'
    finally:
        server.shutdown(); server.server_close(); thread.join()


def build_recipe(recipe: Path, name: str, work: Path, *, skip_tests: bool = False) -> Path:
    output=work/'output'; output.mkdir(parents=True)
    cmd=[rattler(), 'build', '--recipe', str(recipe), '--target-platform', 'linux-64', '--variant-config', str(ROOT/'recipes/variants.yaml'), '--channel', 'conda-forge', '--channel-priority', 'strict', '--output-dir', str(output), '--log-style', 'plain']
    if skip_tests: cmd += ['--test', 'skip']
    run(cmd)
    matches=list((output/'linux-64').glob(name+'-*.conda'))
    if len(matches) != 1: raise ScaffoldError(f'Expected one private package for {name}')
    package=matches[0]
    if not skip_tests:
        run([rattler(), 'test', '--package-file', str(package), '--channel', 'conda-forge', '--channel-priority', 'strict', '--output-dir', str(work/'retest'), '--log-style', 'plain'])
    return package


def download_sdist(url: str, expected: str, target: Path) -> None:
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname != 'files.pythonhosted.org' or parsed.username or parsed.password or not re.fullmatch(r'[a-f0-9]{64}', expected):
        raise ScaffoldError('Unexpected pinned sdist URL or digest')
    request=urllib.request.Request(url,headers={'User-Agent':'ODM-conda-private-research/1'})
    with urllib.request.urlopen(request,timeout=90) as response, target.open('xb') as output:
        if urllib.parse.urlsplit(response.url).scheme != 'https': raise ScaffoldError('Unsafe sdist redirect')
        total=0
        while block := response.read(1024*1024):
            total += len(block)
            if total > 512*1024*1024: raise ScaffoldError('Source archive too large')
            output.write(block)
    if sha256(target) != expected: raise ScaffoldError('Downloaded sdist checksum mismatch')


def private_identity(recipe: Path, build_number: int) -> None:
    text=recipe.read_text(); marker=f'build:\n  number: {build_number}\n'
    if text.count(marker) != 1: raise ScaffoldError(f'Unexpected recipe identity: {recipe.name}')
    recipe.write_text(text.replace(marker, marker+f'  string: research_${{{{ hash }}}}_{build_number}\n'))


def configure_odm_research_recipe(recipe: Path, *, reduced_jxl: bool = False, vendor_scope: bool = False, openmvs_variant: str = 'historical', orthophoto_candidate: bool = False) -> None:
    if orthophoto_candidate and openmvs_variant != 'tetraflow': raise ScaffoldError('Orthophoto candidate requires TetraFlow')
    if vendor_scope and not reduced_jxl: raise ScaffoldError('Vendor scope requires reduced JPEG XL')
    if openmvs_variant not in ('historical', 'tetraflow'): raise ScaffoldError('Unknown OpenMVS research variant')
    text = recipe.read_text()
    if openmvs_variant == 'tetraflow':
        before = '    - openmvs-odm ==0.0.0.dev20260516 research_*'
        after = '    - openmvs-tetraflow-research ==0.0.0.dev20260827 research_*_1'
        if text.count(before) != 1: raise ScaffoldError('Unexpected ODM OpenMVS dependency')
        text = text.replace(before, after)
    if orthophoto_candidate:
        before = '    - odm-orthophoto ==0.0.0.dev20250225 research_*'
        after = '    - odm-orthophoto ==0.0.0.dev20250225 candidate_opencv413_*_3'
        if text.count(before) != 1: raise ScaffoldError('Unexpected ODM orthophoto dependency')
        text = text.replace(before, after)
    for name in BASE:
        pattern = rf'^(    - {re.escape(name)} ==[^\n ]+)$'
        text, count = re.subn(pattern, r'\1 research_*', text, flags=re.MULTILINE)
        if count != 1: raise ScaffoldError(f'Unexpected ODM dependency for {name}')
    if reduced_jxl:
        before = '    - odm-research-pillow-jxl-plugin ==1.3.4 research_*_1'
        after = ('    - odm-research-pillow-jxl-plugin ==1.3.4 research_vendor_scope_*_3' if vendor_scope
                 else '    - odm-research-pillow-jxl-plugin ==1.3.4 research_reduced_*_2')
        if text.count(before) != 1: raise ScaffoldError('Unexpected ODM JPEG XL dependency')
        text = text.replace(before, after)
    marker = 'build:\n  number: 2\n'
    if text.count(marker) != 1: raise ScaffoldError('Unexpected ODM build identity')
    odm_number = 5 if vendor_scope else (4 if reduced_jxl else 3)
    identity = f'build:\n  number: {odm_number}\n'
    if openmvs_variant == 'tetraflow':
        label = 'research_tetraflow_orthocandidate' if orthophoto_candidate else 'research_tetraflow'
        identity += f'  string: {label}_${{{{ hash }}}}_{odm_number}\n'
    recipe.write_text(text.replace(marker, identity))


def stage_orthophoto_candidate(package: Path, expected_sha256: str, work: Path) -> Path:
    """Anchor and retest an owner-supplied private candidate without trusting its filename."""
    from package_archive import read_package
    package = Path(package)
    if package.is_symlink() or not package.is_file() or package.resolve().is_relative_to(ROOT):
        raise ScaffoldError('Candidate must be a regular file outside the repository')
    if not re.fullmatch(r'[0-9a-f]{64}', expected_sha256 or '') or sha256(package) != expected_sha256:
        raise ScaffoldError('Candidate digest does not match independently supplied SHA256')
    info, _ = read_package(package)
    index = json.loads(info['info/index.json'])
    if (index.get('name') != 'odm-orthophoto' or index.get('version') != '0.0.0.dev20250225'
            or index.get('build_number') != 3 or not re.fullmatch(r'candidate_opencv413_[a-z0-9]+_3', index.get('build', ''))
            or package.name != f"odm-orthophoto-{index['version']}-{index['build']}.conda"
            or 'libopencv >=4.13,<4.14' not in index.get('depends', [])):
        raise ScaffoldError('Unexpected orthophoto candidate identity or OpenCV constraint')
    target = work/'output/linux-64'/package.name
    target.parent.mkdir(parents=True)
    shutil.copyfile(package, target)
    if sha256(target) != expected_sha256: raise ScaffoldError('Candidate changed while staging')
    run([rattler(), 'test', '--package-file', str(target), '--channel', 'conda-forge', '--channel-priority', 'strict', '--output-dir', str(work/'retest'), '--log-style', 'plain'])
    return target



def verify_opensfm_opencv413_index(index: object) -> None:
    """Check the staged private ABI identity, not source rights or binary linkage."""
    if (not isinstance(index, dict) or type(index.get('build_number')) is not int
            or (index.get('name'), index.get('version'), index.get('build_number'), index.get('subdir')) != ('opensfm-scoped-odm', '0.5.2', 0, 'linux-64')):
        raise ScaffoldError('Unexpected scoped OpenSfM identity')
    if not re.fullmatch(r'research_opencv413_[a-z0-9]+_0', str(index.get('build', ''))):
        raise ScaffoldError('Unexpected scoped OpenSfM OpenCV 4.13 build identity')
    dependencies = index.get('depends')
    if not isinstance(dependencies, list) or 'py-opencv >=4.13,<4.14' not in dependencies:
        raise ScaffoldError('Missing scoped OpenSfM OpenCV 4.13 runtime constraint')


def build_packages(work: Path, *, reduced_jxl: bool = False, vendor_scope_crate: Path | None = None, openmvs_variant: str = 'historical', orthophoto_candidate: bool = False, orthophoto_package: Path | None = None, orthophoto_sha256: str | None = None) -> list[Path]:
    if vendor_scope_crate is not None and not reduced_jxl: raise ScaffoldError('Vendor scope requires reduced JPEG XL')
    if openmvs_variant not in ('historical', 'tetraflow'): raise ScaffoldError('Unknown OpenMVS research variant')
    if orthophoto_candidate and openmvs_variant != 'tetraflow': raise ScaffoldError('Orthophoto candidate requires TetraFlow')
    if (orthophoto_package is None) != (orthophoto_sha256 is None) or (orthophoto_package is not None and not orthophoto_candidate): raise ScaffoldError('Anchored candidate requires package, SHA256 and candidate mode')
    if orthophoto_candidate:
        from prepare_orthophoto_opencv413_candidate import prepare
    else:
        from prepare_opencv413_research import prepare
    from source_bundle import graph_archives
    from common import fetch_pinned_archive
    from opensfm_graph_policy import PRIMARY
    from opensfm_reduced_candidate import make_candidate as opensfm_candidate
    from opensfm_reduced_recipe import prepare as opensfm_prepare
    from poisson_reduced_candidate import make_candidate as poisson_candidate
    from poisson_candidate_recipe import prepare as poisson_prepare
    from prepare_jxl_source import prepare as jxl_prepare

    staged=work/'packaging'; prepare(staged)
    components=config()['components']; packages=[]
    for name in BASE:
        component=components[name]; recipe=staged/component['recipe']
        private_identity(recipe,component['build_number'])
        if component['source'].get('additional_sources'):
            graph_archives(name,component['source'],work/'source-cache')
        package=build_recipe(recipe,name,work/('base-'+name))
        run([sys.executable, str(ROOT/'scripts/audit_package.py'), '--component', name, '--output-dir', str(package.parent.parent), '--reports-dir', str(work/'reports')])
        packages.append(package)
    orth=(stage_orthophoto_candidate(orthophoto_package, orthophoto_sha256, work/'orthophoto') if orthophoto_package is not None
          else build_recipe(staged/'recipes/odm-orthophoto/recipe.yaml','odm-orthophoto',work/'orthophoto'))
    run([sys.executable,str((staged if orthophoto_candidate else ROOT)/'scripts/audit_package.py'),'--component','odm-orthophoto','--output-dir',str(orth.parent.parent),'--reports-dir',str(work/'reports')]); packages.append(orth)
    original=fetch_pinned_archive('poissonrecon',components['poissonrecon-odm']['source'],work/'source-cache')
    candidate=work/'poisson-candidate.tar.gz'; poisson_candidate(original,candidate,root=staged)
    prepared=work/'poisson-prepared'; poisson_prepare(candidate,prepared,original,root=staged)
    package=build_recipe(prepared/'packaging/recipes/poissonrecon-odm/recipe.yaml','poissonrecon-odm',work/'poisson')
    run([sys.executable,str(ROOT/'scripts/audit_poisson_research.py'),'--package',str(package),'--candidate',str(candidate)]); packages.append(package)
    original=fetch_pinned_archive('opensfm',PRIMARY,work/'source-cache')
    candidate=work/'opensfm-candidate.tar.gz'; opensfm_candidate(original,candidate)
    prepared=work/'opensfm-prepared'; opensfm_prepare(original,candidate,prepared,root=staged)
    package=build_recipe(prepared/'packaging/research/recipes/opensfm-scoped-odm/recipe.yaml','opensfm-scoped-odm',work/'opensfm')
    from package_archive import read_package
    opensfm_info, _ = read_package(package)
    verify_opensfm_opencv413_index(json.loads(opensfm_info['info/index.json']))
    run([sys.executable,str(ROOT/'scripts/audit_open_research.py'),'opensfm-scoped-odm',str(package)]); packages.append(package)
    if openmvs_variant == 'historical':
        run([sys.executable,str(ROOT/'scripts/check_open_research_sources.py'),'openmvs','--cache',str(work/'source-cache')])
        package=build_recipe(staged/'research/recipes/openmvs-odm/reduced.yaml','openmvs-odm',work/'openmvs')
        run([sys.executable,str(ROOT/'scripts/audit_open_research.py'),'openmvs-odm',str(package)])
    else:
        package=build_recipe(staged/'research/recipes/openmvs-tetraflow-research/recipe.yaml','openmvs-tetraflow-research',work/'openmvs-tetraflow')
        run([sys.executable,str(ROOT/'scripts/audit_tetraflow_research.py'),str(package)])
    packages.append(package)
    for template in sorted((staged/'research/recipes/python-source-research').glob('*.yaml')):
        name=template.stem; recipe=template
        if name == 'pillow-jxl-plugin':
            info=yaml.safe_load(template.read_text())['source']
            source=work/'pillow-jxl-plugin.tar.gz'; download_sdist(info['url'],info['sha256'],source)
            if reduced_jxl:
                from prepare_jxl_reduced_research import prepare as jxl_prepare_reduced
                jxl_prepare_reduced(source,work/'jxl-prepared')
            else:
                jxl_prepare(source,work/'jxl-prepared')
            recipe=work/'jxl-prepared/recipe/recipe.yaml'
            if vendor_scope_crate is not None:
                from prepare_jxl_vendor_scope import prepare as scope_prepare
                scope_prepare(work/'jxl-prepared', vendor_scope_crate, work/'jxl-scoped')
                recipe=work/'jxl-scoped/recipe/recipe.yaml'
        packages.append(build_recipe(recipe,'odm-research-'+name,work/('python-'+name)))
    recipe=staged/'research/recipes/odm-fast-research/recipe.yaml'
    configure_odm_research_recipe(recipe, reduced_jxl=reduced_jxl, vendor_scope=vendor_scope_crate is not None, openmvs_variant=openmvs_variant, orthophoto_candidate=orthophoto_candidate)
    packages.append(build_recipe(recipe,'odm-fast-research',work/'odm',skip_tests=True))
    if len(packages) != 15: raise ScaffoldError('Unexpected private package count')
    return packages


def test_odm_package(channel_dir: Path, channel_url: str, output: Path) -> None:
    """Retest the assembled ODM package against the private local channel."""
    matches = list((Path(channel_dir)/'linux-64').glob('odm-fast-research-*.conda'))
    if len(matches) != 1 or matches[0].is_symlink() or not matches[0].is_file():
        raise ScaffoldError('Expected exactly one private ODM package to test')
    run([rattler(), 'test', '--package-file', str(matches[0]), '--channel', channel_url,
         '--channel', 'conda-forge', '--channel-priority', 'strict',
         '--output-dir', str(output), '--log-style', 'plain'])
    print('PASS: private ODM package test against the assembled channel', flush=True)


def inventory_identities(data: dict) -> list:
    packages=data.get('packages') if isinstance(data, dict) else None
    keys=('name','version','build','sha256','binary_package_url')
    if not isinstance(packages,list) or not packages or any(not isinstance(p,dict) or any(k not in p for k in keys) for p in packages):
        raise ScaffoldError('Invalid private Conda inventory')
    if any(not all(isinstance(p[k],str) and p[k] for k in keys[:3]) for p in packages):
        raise ScaffoldError('Invalid Conda identity')
    identities=[tuple(p[k] for k in keys) for p in packages]
    if len({tuple(p[:3]) for p in identities}) != len(identities): raise ScaffoldError('Duplicate Conda identity')
    return identities



def research_launcher(expected_inventory: list | None) -> str:
    """Select a launcher from a sealed inventory; legacy bundles use fast mode."""
    if expected_inventory is None:
        return 'odm-fast-research'
    names = {record[0] for record in expected_inventory}
    present = names & {'odm-fast-research', 'odm-dense-research'}
    if len(present) != 1:
        raise ScaffoldError('Expected exactly one supported research launcher in inventory')
    return present.pop()


def replay(bundle: Path, *, dataset: Path | None = None, expected_inventory: list | None = None, expected_manifest_sha: str | None = None, test_jxl: bool = False) -> None:
    port=verify(bundle, expected_manifest_sha=expected_manifest_sha)
    saved=bundle/'conda-inventory.json'
    if saved.is_file():
        retained=inventory_identities(json.loads(saved.read_text()))
        if expected_inventory is not None and expected_inventory != retained: raise ScaffoldError('Retained Conda inventory differs')
        expected_inventory=retained
    launcher=research_launcher(expected_inventory)
    if launcher == 'odm-dense-research' and dataset is not None:
        raise ScaffoldError('Dense dataset replay requires a separate validated fixture')
    with tempfile.TemporaryDirectory(prefix='odm-private-replay-') as tmp:
        scratch=Path(tmp); project=scratch/'project'; project.mkdir()
        shutil.copy2(bundle/'pixi.toml',project/'pixi.toml'); shutil.copy2(bundle/'pixi.lock',project/'pixi.lock')
        env=os.environ.copy(); env['HOME']=str(scratch/'home'); env['XDG_CACHE_HOME']=str(scratch/'cache'); env['RATTLER_CACHE_DIR']=str(scratch/'cache/rattler'); Path(env['HOME']).mkdir()
        with loopback(bundle/'channel',port):
            run(['pixi','install','--manifest-path',str(project/'pixi.toml'),'--locked'],env=env)
            if (project/'pixi.lock').read_bytes() != (bundle/'pixi.lock').read_bytes(): raise ScaffoldError('Replay changed the lock')
            prefix=project/'.pixi/envs/default'
            if expected_inventory is not None:
                from inventory_conda_environment import inventory
                observed=inventory_identities(inventory(prefix))
                if observed != expected_inventory: raise ScaffoldError('Replayed Conda inventory differs')
                print(f'PASS: {len(observed)} matching Conda identities and hashes',flush=True)
            if expected_inventory is not None and any(record[0] == 'openmvs-tetraflow-research' for record in expected_inventory):
                linkage=subprocess.run(['ldd',str(prefix/'bin/ReconstructMesh')],text=True,capture_output=True,check=True)
                if 'not found' in linkage.stdout + linkage.stderr: raise ScaffoldError('Unresolved TetraFlow runtime library')
                print('PASS: TetraFlow relocated runtime linkage',flush=True)
            help_args = ['--fast-orthophoto', '--help'] if launcher == 'odm-fast-research' else ['--help']
            run([str(prefix/'bin'/launcher), *help_args])
            if test_jxl:
                test_env = env.copy(); test_env.pop('PYTHONPATH', None); test_env.pop('PYTHONHOME', None)
                test_env['PATH'] = str(prefix/'bin') + os.pathsep + os.defpath
                run([str(prefix/'bin/python'),str(ROOT/'scripts/jxl_synthetic_fixture.py')],env=test_env)
            if dataset is not None:
                dataset=Path(dataset).resolve()
                if not dataset.is_dir() or dataset.is_relative_to(ROOT): raise ScaffoldError('Dataset must be a directory outside the repository')
                if any(p.is_symlink() for p in dataset.rglob('*')): raise ScaffoldError('Dataset must not contain symlinks')
                projects=scratch/'projects'; projects.mkdir(); shutil.copytree(dataset,projects/'dataset',symlinks=False)
                run([str(prefix/'bin/odm-fast-research'),'--fast-orthophoto','--skip-3dmodel','--project-path',str(projects),'dataset'])
                raster=projects/'dataset/odm_orthophoto/odm_orthophoto.tif'; report=projects/'dataset/odm_report/report.pdf'
                if not raster.is_file() or not report.is_file() or not raster.stat().st_size or not report.stat().st_size: raise ScaffoldError('Dataset outputs missing')
                raster_env=env.copy(); raster_env['PROJ_DATA']=raster_env['PROJ_LIB']=str(prefix/'share/proj'); raster_env['PATH']=str(prefix/'bin')+os.pathsep+os.defpath
                info=subprocess.check_output([str(prefix/'bin/gdalinfo'),'-json','-stats',str(raster)],text=True,env=raster_env)
                from odm_raster_sanity import validate
                validate(json.loads(info))
                print('PASS: private dataset pipeline and raster sanity (outputs discarded)',flush=True)
        print('PASS: locked private replay and launcher; no release approval',flush=True)


def configure_runtime_profile(manifest: Path, profile: str) -> None:
    """Constrain the consumer solve without changing component recipes."""
    if profile == 'default':
        return
    if profile != 'reduced':
        raise ScaffoldError('Unknown runtime profile')
    text = manifest.read_text()
    marker = '[dependencies]\n'
    if text.count(marker) != 1:
        raise ScaffoldError('Unexpected Pixi manifest dependencies')
    manifest.write_text(text.replace(marker, marker +
        'libspatialite = { version = "==5.1.0", build = "lgpl_*" }\n'
        'libarchive = { version = "==3.8.11", build = "lgpl_*" }\n'))


def validate_runtime_profile(inventory: dict, profile: str) -> None:
    if profile == 'default':
        return
    if profile != 'reduced':
        raise ScaffoldError('Unknown runtime profile')
    packages = inventory.get('packages', [])
    records = {record['name']: record for record in packages}
    for name, version in (('libspatialite', '5.1.0'), ('libarchive', '3.8.11')):
        record = records.get(name, {})
        if record.get('version') != version or not record.get('build', '').startswith('lgpl_'):
            raise ScaffoldError(f'Reduced runtime variant not selected: {name}')
    if 'lzo' in records or 'librttopo' in records:
        raise ScaffoldError('Reduced runtime contains LZO or librttopo')


def build(destination: Path, port: int, dataset: Path | None, *, runtime_profile: str = 'default', reduced_jxl: bool = False, vendor_scope_crate: Path | None = None, openmvs_variant: str = 'historical', orthophoto_candidate: bool = False, orthophoto_package: Path | None = None, orthophoto_sha256: str | None = None) -> None:
    if orthophoto_candidate and openmvs_variant != 'tetraflow': raise ScaffoldError('Orthophoto candidate requires TetraFlow')
    if (orthophoto_package is None) != (orthophoto_sha256 is None) or (orthophoto_package is not None and not orthophoto_candidate): raise ScaffoldError('Anchored candidate requires package, SHA256 and candidate mode')
    if platform.system() != 'Linux' or platform.machine().lower() not in ('x86_64','amd64'): raise ScaffoldError('Private build requires linux-64')
    validate_destination(destination)
    if vendor_scope_crate is not None:
        if not reduced_jxl: raise ScaffoldError('Vendor scope requires reduced JPEG XL')
        from prepare_jxl_vendor_scope import CRATE_SHA256
        vendor_scope_crate = Path(vendor_scope_crate).resolve() if not Path(vendor_scope_crate).is_symlink() else Path(vendor_scope_crate)
        if vendor_scope_crate.is_symlink() or not vendor_scope_crate.is_file() or sha256(vendor_scope_crate) != CRATE_SHA256:
            raise ScaffoldError('Unexpected original jpegxl-src crate archive')
    if runtime_profile not in ('default', 'reduced'): raise ScaffoldError('Unknown runtime profile')
    if openmvs_variant not in ('historical', 'tetraflow'): raise ScaffoldError('Unknown OpenMVS research variant')
    if not 1 <= port <= 65535: raise ScaffoldError('Invalid loopback port')
    destination.mkdir(mode=0o700)
    try:
        with tempfile.TemporaryDirectory(prefix='odm-private-build-') as tmp:
            work=Path(tmp); packages=build_packages(work, reduced_jxl=reduced_jxl, vendor_scope_crate=vendor_scope_crate, openmvs_variant=openmvs_variant, orthophoto_candidate=orthophoto_candidate, orthophoto_package=orthophoto_package, orthophoto_sha256=orthophoto_sha256)
            info=create_channel(packages,destination/'channel')
            project=work/'project'
            with loopback(destination/'channel',port) as channel:
                test_odm_package(destination/'channel', channel, work/'odm-retest')
                run(['pixi','init','--format','pixi','--scm','github','--channel',channel,'--channel','conda-forge','--platform','linux-64',str(project)])
                configure_runtime_profile(project/'pixi.toml', runtime_profile)
                run(['pixi','add','--manifest-path',str(project/'pixi.toml'),'odm-fast-research'])
            lock=yaml.safe_load((project/'pixi.lock').read_text())
            if any('pypi' in item for item in lock['packages']): raise ScaffoldError('Unexpected PyPI lock entry')
            selected={item['conda'].rsplit('/',1)[-1]: item.get('sha256') for item in lock['packages'] if isinstance(item.get('conda'),str) and item['conda'].startswith(f'http://127.0.0.1:{port}/')}
            if selected != {item['filename']:item['sha256'] for item in info}: raise ScaffoldError('Lock does not select exactly the private package set')
            from inventory_conda_environment import inventory
            original=inventory(project/'.pixi/envs/default')
            validate_runtime_profile(original, runtime_profile)
            identities=inventory_identities(original)
            (destination/'conda-inventory.json').write_text(json.dumps(original,sort_keys=True,indent=2)+'\n')
            for name in ('pixi.toml','pixi.lock'): shutil.copy2(project/name,destination/name)
            seal(destination,port)
            manifest_sha=sha256(destination/'private-bundle.json')
            relocated=work/'relocated-bundle'; shutil.copytree(destination,relocated)
            replay(relocated,dataset=dataset,expected_inventory=identities,expected_manifest_sha=manifest_sha,test_jxl=reduced_jxl)
            print(f'PASS: private bundle retained at {destination}; lock SHA256 {sha256(destination/"pixi.lock")}',flush=True)
            print(f'Record this manifest SHA256 separately for verified replay: {manifest_sha}',flush=True)
    except Exception:
        shutil.rmtree(destination,ignore_errors=True)
        raise


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='action',required=True)
    create=sub.add_parser('build'); create.add_argument('--destination',required=True,type=Path); create.add_argument('--port',type=int,default=PORT); create.add_argument('--dataset',type=Path); create.add_argument('--runtime-profile', choices=('default','reduced'), default='default', help='Use reduced libspatialite/libarchive runtime variants')
    create.add_argument('--openmvs-variant', choices=('historical', 'tetraflow'), default='historical', help='Select a private research-only OpenMVS variant')
    create.add_argument('--orthophoto-candidate', action='store_true', help='Use the unpublished OpenCV 4.13 build 3 candidate (TetraFlow only)')
    create.add_argument('--orthophoto-package', type=Path, help='Previously retained candidate package outside the repository')
    create.add_argument('--orthophoto-sha256', help='Independently recorded SHA256 of that candidate package')
    jxl = create.add_mutually_exclusive_group()
    jxl.add_argument('--reduced-jxl', action='store_true', help='Use image-excluded JPEG XL research build; not release approved')
    jxl.add_argument('--vendor-scope-crate', type=Path, help='Use scoped JPEG XL with a verified local jpegxl-src crate; research only')
    test=sub.add_parser('replay'); test.add_argument('--bundle',required=True,type=Path); test.add_argument('--dataset',type=Path); test.add_argument('--manifest-sha256',help='Independently recorded SHA256 of private-bundle.json')
    test.add_argument('--test-jxl', action='store_true', help='Run the installed synthetic JPEG XL fixture on replay')
    summary=sub.add_parser('summary', help='Summarize an anchored private research bundle')
    summary.add_argument('--bundle', required=True, type=Path)
    summary.add_argument('--manifest-sha256', required=True, help='Independently recorded manifest SHA256')
    args=parser.parse_args()
    if args.action == 'build': build(args.destination,args.port,args.dataset,runtime_profile=args.runtime_profile,reduced_jxl=args.reduced_jxl or args.vendor_scope_crate is not None,vendor_scope_crate=args.vendor_scope_crate,openmvs_variant=args.openmvs_variant,orthophoto_candidate=args.orthophoto_candidate,orthophoto_package=args.orthophoto_package,orthophoto_sha256=args.orthophoto_sha256)
    elif args.action == 'replay': replay(args.bundle,dataset=args.dataset,expected_manifest_sha=args.manifest_sha256,test_jxl=args.test_jxl)
    else: print(json.dumps(candidate_summary(args.bundle,args.manifest_sha256),sort_keys=True,indent=2))


if __name__ == '__main__': fail_cli(main)
