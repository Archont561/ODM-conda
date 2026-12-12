import json, os, re, shutil, subprocess, sys, tempfile, tarfile, urllib.request, zipfile
from collections import Counter
from pathlib import Path
from common import ROOT, ScaffoldError, rattler, run, sha256
from private_odm_bundle import build_recipe, build_packages, loopback, private_identity, inventory_identities, seal, verify, replay
from run_private_odm_workflow import download_crate
from private_conda_channel import create
from prepare_opencv413_research import prepare
from package_archive import read_package
from inventory_conda_environment import inventory
from openmvs_pointcloud_fixture import DATASET_FILES, verify_dataset
from openmvs_dense_dataset_fixture import test_dense

port=48179
with tempfile.TemporaryDirectory(prefix='z-', dir='/tmp') as tmp:
 root=Path(tmp)
 crate=root/'jpegxl.crate'; download_crate(crate)
 baseline=root/'baseline'; baseline.mkdir()
 work=root/'b'; work.mkdir()
 packages=build_packages(work, reduced_jxl=True, vendor_scope_crate=crate,
                         openmvs_variant='tetraflow', orthophoto_candidate=True)
 keep=baseline/'linux-64'; keep.mkdir()
 base=[]
 for package in packages:
  info,_=read_package(package); name=json.loads(info['info/index.json'])['name']
  if name not in ('odm-fast-research','openmvs-tetraflow-research'):
   target=keep/package.name; shutil.copy2(package,target); base.append(target)
 if len(base)!=13:raise ScaffoldError('Unexpected rebuilt baseline package set')
 shutil.rmtree(work); crate.unlink()
 opc=build_recipe(ROOT/'research/recipes/openpointclass-research/recipe.yaml','openpointclass-research',root/'opc')
 dense=build_recipe(ROOT/'research/recipes/openmvs-dense-research/recipe.yaml','openmvs-dense-research',root/'dense')
 run([sys.executable,str(ROOT/'scripts/audit_openmvs_dense_research.py'),str(dense)])
 stage=root/'stage';prepare(stage);recipe=stage/'recipes/dem2mesh/recipe.yaml';text=recipe.read_text()
 old='libgdal-core >=3.11,<3.12';new='libgdal-core >=3.12.2,<3.12.3'
 if text.count(old)!=2:raise ScaffoldError('Unexpected dem2mesh constraints')
 recipe.write_text('# PRIVATE RESEARCH ONLY\n'+text.replace(old,new));private_identity(recipe,1)
 dem=build_recipe(recipe,'dem2mesh',root/'dem')
 run([sys.executable,str(ROOT/'scripts/audit_package.py'),'--component','dem2mesh','--output-dir',str(dem.parent.parent),'--reports-dir',str(root/'reports')])
 channel=root/'build-channel';create(base+[dense,dem,opc],channel)
 out=root/'odm-build';out.mkdir()
 with loopback(channel,port) as url:
  cmd=[rattler(),'build','--recipe',str(ROOT/'research/recipes/odm-dense-research/recipe.yaml'),'--target-platform','linux-64','--variant-config',str(ROOT/'recipes/variants.yaml'),'--channel',url,'--channel','conda-forge','--channel-priority','strict','--output-dir',str(out),'--log-style','plain']
  run(cmd)
  packages=list((out/'linux-64').glob('odm-dense-research-*.conda'))
  if len(packages)!=1:raise ScaffoldError('Expected one ODM package')
  odm=packages[0]
  run([rattler(),'test','--package-file',str(odm),'--channel',url,'--channel','conda-forge','--channel-priority','strict','--output-dir',str(root/'odm-retest'),'--log-style','plain'])
 info,payload=read_package(odm);idx=json.loads(info['info/index.json'])
 if idx.get('name')!='odm-dense-research' or idx.get('license')!='LicenseRef-Unreviewed' or not any(x.startswith('openmvs-dense-research ') for x in idx['depends']) or not any(x.startswith('dem2mesh ') for x in idx['depends']):raise ScaffoldError('Unexpected ODM package metadata')
 if not {'bin/odm-dense-research','share/odm-conda/odm-dense-research/app/run.py'} <= payload.keys():raise ScaffoldError('Missing ODM files')
 final_channel=root/'final-channel';create(base+[dense,dem,opc,odm],final_channel)
 project=root/'project';env=os.environ.copy();env['HOME']=str(root/'home');env['XDG_CACHE_HOME']=str(root/'cache');env['RATTLER_CACHE_DIR']=str(root/'cache/rattler');Path(env['HOME']).mkdir()
 with loopback(final_channel,port) as url:
  run(['pixi','init','--format','pixi','--scm','github','--channel',url,'--channel','conda-forge','--platform','linux-64',str(project)],env=env)
  run(['pixi','add','--manifest-path',str(project/'pixi.toml'),'odm-dense-research','libgdal-core==3.12.2','libpdal-core==2.10.0','libspatialite==5.1.0','libarchive==3.8.11'],env=env)
  prefix=project/'.pixi/envs/default'; installed_inventory=inventory(prefix); identities=inventory_identities(installed_inventory);records={r[0]:r for r in identities}
  for package in [*base, dense,dem,opc,odm]:
   info,_=read_package(package);item=json.loads(info['info/index.json']);record=records[item['name']]
   if record[3]!=sha256(package) or record[2]!=item['build']:raise ScaffoldError('Installed package identity mismatch')
  opensfm=records['opensfm-scoped-odm']; mvs=records['openmvs-dense-research']
  if not opensfm[2].startswith('research_opencv413_'):raise ScaffoldError('Incorrect OpenSfM ABI identity')
  if 'openmvs-tetraflow-research' in records or 'odm-fast-research' in records:raise ScaffoldError('Unexpected baseline packages')
  # A second fresh prefix must replay the unchanged lock and identities.
  relocated=root/'relocated';relocated.mkdir()
  for name in ('pixi.toml','pixi.lock'):shutil.copy2(project/name,relocated/name)
  env2=env.copy();env2['HOME']=str(root/'home2');env2['XDG_CACHE_HOME']=str(root/'cache2');env2['RATTLER_CACHE_DIR']=str(root/'cache2/rattler');Path(env2['HOME']).mkdir()
  run(['pixi','install','--manifest-path',str(relocated/'pixi.toml'),'--locked'],env=env2)
  prefix=relocated/'.pixi/envs/default'
  if inventory_identities(inventory(prefix))!=identities:raise ScaffoldError('Relocated inventory differs')
  if (relocated/'pixi.lock').read_bytes()!=(project/'pixi.lock').read_bytes():raise ScaffoldError('Lock changed on replay')
  dataset=root/'copr';run(['git','init',str(dataset)]);run(['git','-C',str(dataset),'fetch','--depth=1','https://github.com/OpenDroneMap/odm_data_copr.git','97cd18478ca1885f5713a11bf98d4bf96308b399']);run(['git','-C',str(dataset),'checkout','--detach','FETCH_HEAD'])
  if subprocess.check_output(['git','-C',str(dataset),'rev-parse','HEAD'],text=True).strip()!='97cd18478ca1885f5713a11bf98d4bf96308b399':raise ScaffoldError('dataset revision mismatch')
  runenv=env2.copy();runenv.update({'ODM_CONDA_LOCAL_PREFIX':str(prefix),'PROJ_DATA':str(prefix/'share/proj'),'PROJ_LIB':str(prefix/'share/proj'),'PROJ_NETWORK':'OFF','PATH':str(prefix/'bin')+os.pathsep+os.defpath})
  trial=subprocess.run([str(prefix/'bin/python'),'-s','-E',str(ROOT/'scripts/odm_registration_diagnostics.py'),'--prefix',str(prefix),'--dataset',str(dataset),'--work',str(root/'experiment'),'--repeats','1'],env=runenv,text=True,capture_output=True)
  for line in trial.stdout.splitlines():
   if line.startswith(('SAFE_VERTICAL_FAILURE ', 'SAFE_VERTICAL_CONFIG ', 'SAFE_VERTICAL_COVERAGE ', 'SAFE_REPEAT_CASE ')):print('::notice::'+line,flush=True)
  if trial.returncode:
   known=('unexpected pinned dataset contents','failed to set synthetic camera altitude','unexpected GCP/GPS/altitude configuration','held-out point entered installed GCP copy or controls missing','missing single-band DSM','unexpected DSM horizontal CRS','insufficient jointly covered sample locations','Synthetic ODM reconstruction failed')
   print('::error::VERTICAL_FIXTURE_FAILURE '+json.dumps({'returncode':trial.returncode,'recognized':[k for k in known if k in trial.stderr]}),flush=True)
   raise ScaffoldError('Synthetic vertical fixture did not complete')
  report=json.loads(next(line.split('REGISTRATION_DIAGNOSTIC_REPORT ',1)[1] for line in trial.stdout.splitlines() if 'REGISTRATION_DIAGNOSTIC_REPORT ' in line))
  if report['attempted'] != 1 or report['completed_reconstructions'] != 1 or report['failures']:
   raise ScaffoldError('Synthetic ODM reconstruction incomplete')
  raster=root/'experiment/projects/repeat0/odm_orthophoto/odm_orthophoto.tif'
  if not raster.is_file() or raster.stat().st_size == 0:raise ScaffoldError('Missing orthophoto')
  info=subprocess.check_output([str(prefix/'bin/gdalinfo'),'-json','-stats',str(raster)],text=True,env=runenv)
  from odm_raster_sanity import validate
  summary=validate(json.loads(info))
  print('::notice::DENSE_OUTPUT_REPORT '+json.dumps({'dsm_valid':True,'orthophoto_sanity_passed':True,'orthophoto_bands':len(summary['bands']),'coverage':report['coverage']},sort_keys=True),flush=True)
  print('::notice::REPLAY_REPORT '+json.dumps({'count':len(identities),'lock_sha256':sha256(project/'pixi.lock'),'odm_package':odm.name,'odm_sha256':sha256(odm),'no_binary_overlay':True,'no_source_overlay':True,'opensfm':{'name':opensfm[0],'version':opensfm[1],'build':opensfm[2],'sha256':opensfm[3]},'openmvs':{'name':mvs[0],'version':mvs[1],'build':mvs[2],'sha256':mvs[3]}},sort_keys=True),flush=True)

 # Only the binary channel and sanitized metadata are retained, never dataset or sources.
 destination=Path(os.environ['RUNNER_TEMP'])/'odm-private-dense-bundle'
 if destination.exists() or destination.is_symlink(): raise ScaffoldError('Bundle destination exists')
 destination.mkdir(mode=0o700)
 shutil.copytree(final_channel,destination/'channel')
 for filename in ('pixi.toml','pixi.lock'):shutil.copy2(project/filename,destination/filename)
 (destination/'conda-inventory.json').write_text(json.dumps(installed_inventory,sort_keys=True,indent=2)+'\n')
 seal(destination,port)
 manifest_sha=sha256(destination/'private-bundle.json')
 verify(destination,expected_manifest_sha=manifest_sha)
 replay(destination,expected_manifest_sha=manifest_sha)
 print('::notice::PRIVATE_DENSE_BUNDLE '+json.dumps({'manifest_sha256':manifest_sha,'lock_sha256':sha256(destination/'pixi.lock'),'package_count':len(identities),'scope':'temporary research binary bundle; not a release or source offer'},sort_keys=True),flush=True)
