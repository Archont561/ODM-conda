"""Disposable CPU dense Boruszyn diagnostic with a freshly built full OpenSfM candidate."""
import json, os, shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path
from common import ROOT, ScaffoldError, rattler, run, sha256
from private_odm_bundle import build_recipe, loopback, private_identity, inventory_identities
import private_odm_bundle as bundle
from unittest.mock import patch
from run_odm_full_opensfm_copr_trial import change_spec, retarget_audit, verify_candidate, verify_candidate_index
from run_opensfm_artifact_dataset import BUILD, EXPECTED_SHA256
from run_private_odm_workflow import download_crate
from private_conda_channel import create
from prepare_opencv413_research import prepare
from package_archive import read_package
from inventory_conda_environment import inventory


PHASE = ["initialization"]


def build_with_full_opensfm(work, candidate, crate):
 verify_candidate(candidate)
 original_build, original_configure, original_run = bundle.build_recipe, bundle.configure_odm_research_recipe, bundle.run
 substitutions, audits, recipes = [], [], []
 def build_selected(recipe, name, destination, *, skip_tests=False):
  PHASE[0] = 'build_' + name
  if name == 'opensfm-scoped-odm':
   if skip_tests or substitutions: raise ScaffoldError('Unexpected OpenSfM substitution')
   substitutions.append(True)
   return candidate
  return original_build(recipe, name, destination, skip_tests=skip_tests)
 def configure(recipe, **kwargs):
  original_configure(recipe, **kwargs)
  change_spec(recipe)
  recipes.append(True)
 def run_checked(command, **kwargs):
  command, changed = retarget_audit(command, candidate)
  if changed:
   if audits: raise ScaffoldError('Unexpected repeated OpenSfM audit')
   audits.append(True)
  return original_run(command, **kwargs)
 with patch.object(bundle, 'build_recipe', build_selected), patch.object(bundle, 'configure_odm_research_recipe', configure), patch.object(bundle, 'verify_opensfm_opencv413_index', verify_candidate_index), patch.object(bundle, 'run', run_checked):
  packages = bundle.build_packages(work, reduced_jxl=True, vendor_scope_crate=crate, openmvs_variant='tetraflow', orthophoto_candidate=True)
 if len(substitutions)!=1 or len(audits)!=1 or len(recipes)!=1: raise ScaffoldError('Full OpenSfM substitution or audit missing')
 return packages


def main():
 artifact=Path(os.environ['ARTIFACT_DIR']); matches=list(artifact.glob('*.conda'))
 if artifact.is_symlink() or len(matches)!=1: raise ScaffoldError('Expected exactly one candidate')
 candidate=matches[0]
 port=48179
 with tempfile.TemporaryDirectory(prefix='z-', dir='/tmp') as tmp:
  root=Path(tmp)
  crate=root/'jpegxl.crate'; download_crate(crate)
  baseline=root/'baseline'; baseline.mkdir()
  work=root/'b'; work.mkdir()
  packages=build_with_full_opensfm(work, candidate, crate)
  keep=baseline/'linux-64'; keep.mkdir()
  base=[]
  for package in packages:
   info,_=read_package(package); name=json.loads(info['info/index.json'])['name']
   if name not in ('odm-fast-research','openmvs-tetraflow-research'):
    target=keep/package.name; shutil.copy2(package,target); base.append(target)
  if len(base)!=13:raise ScaffoldError('Unexpected rebuilt baseline package set')
  PHASE[0]='openpointclass_and_dense_openmvs'
  print('::notice title=Dense trial phase::baseline package set built',flush=True)
  shutil.rmtree(work); crate.unlink()
  opc=build_recipe(ROOT/'research/recipes/openpointclass-research/recipe.yaml','openpointclass-research',root/'opc')
  dense=build_recipe(ROOT/'research/recipes/openmvs-dense-research/recipe.yaml','openmvs-dense-research',root/'dense')
  PHASE[0]='dense_odm_build_and_solve'
  print('::notice title=Dense trial phase::dense OpenMVS built',flush=True)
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
   dense_recipe=stage/'research/recipes/odm-dense-research/recipe.yaml';change_spec(dense_recipe)
   cmd=[rattler(),'build','--recipe',str(dense_recipe),'--target-platform','linux-64','--variant-config',str(ROOT/'recipes/variants.yaml'),'--channel',url,'--channel','conda-forge','--channel-priority','strict','--output-dir',str(out),'--log-style','plain']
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
   opensfm=records['opensfm-odm']; mvs=records['openmvs-dense-research']
   if opensfm[2]!=BUILD or opensfm[3]!=EXPECTED_SHA256:raise ScaffoldError('Incorrect full OpenSfM identity')
   if 'openmvs-tetraflow-research' in records or 'odm-fast-research' in records:raise ScaffoldError('Unexpected baseline packages')
   # A second fresh prefix must replay the unchanged lock and identities.
   relocated=root/'relocated';relocated.mkdir()
   for name in ('pixi.toml','pixi.lock'):shutil.copy2(project/name,relocated/name)
   env2=env.copy();env2['HOME']=str(root/'home2');env2['XDG_CACHE_HOME']=str(root/'cache2');env2['RATTLER_CACHE_DIR']=str(root/'cache2/rattler');Path(env2['HOME']).mkdir()
   run(['pixi','install','--manifest-path',str(relocated/'pixi.toml'),'--locked'],env=env2)
   prefix=relocated/'.pixi/envs/default'
   print('::notice title=Dense trial phase::locked prefix installed and replayed',flush=True)
   if inventory_identities(inventory(prefix))!=identities:raise ScaffoldError('Relocated inventory differs')
   if (relocated/'pixi.lock').read_bytes()!=(project/'pixi.lock').read_bytes():raise ScaffoldError('Lock changed on replay')
   PHASE[0]='boruszyn_dense_pipeline'
   dataset=root/'boruszyn'
   run(['git','init','-q',str(dataset)])
   run(['git','-C',str(dataset),'fetch','--quiet','--depth=1','https://github.com/merkato/odm_boruszyn_kap.git','f8e9eaba1a195ebcaab902f100df1edc8534b421'])
   run(['git','-C',str(dataset),'checkout','--quiet','--detach','FETCH_HEAD'])
   if subprocess.check_output(['git','-C',str(dataset),'rev-parse','HEAD'],text=True).strip()!='f8e9eaba1a195ebcaab902f100df1edc8534b421':raise ScaffoldError('Dataset revision mismatch')
   images=sorted((dataset/'images').glob('*.jpg'))
   if len(images)!=46:raise ScaffoldError('Unexpected dataset image count')
   lines=(dataset/'gcp_list.txt').read_text().splitlines()
   groups={}
   for line in lines[1:]:
    row=line.split()
    if len(row)!=6:raise ScaffoldError('Unexpected GCP format')
    groups.setdefault((row[0],row[1]),set()).add(row[2])
   if lines[0]!='EPSG:2180' or len(lines)!=19 or len(groups)!=6 or sum(len(z)>1 for z in groups.values())!=1:raise ScaffoldError('Unexpected dataset GCP content')
   PHASE[0]='prepare_fpc_replay'
   # A separate diagnostic binary only; the actual ODM prefix remains unchanged.
   archive=root/'fpc-source.tar.gz'
   run(['curl','--fail','--silent','--show-error','--location','https://codeload.github.com/OpenDroneMap/FPCFilter/tar.gz/6e0c1c0113939823b2ff3c2eef4d5907e7f5db6b','--output',str(archive)])
   if sha256(archive)!='fb303e298ad5e5f246a20095ce0992b97e0cf6605387df5fd3e2d930516025a8':raise ScaffoldError('Unexpected FPCFilter source archive')
   with tarfile.open(archive,'r:gz') as src:src.extractall(path=root,filter='data')
   fpc_source=root/'FPCFilter-6e0c1c0113939823b2ff3c2eef4d5907e7f5db6b'
   packaging_patch=ROOT/'recipes/fpcfilter/patches/0001-Write-no-normals-radius-sampling-results-back.patch'
   if sha256(packaging_patch)!='aae6c9914478ecfaa5d2cd5c8704342752dc2c24d8a441e02c728e60728faa6a':raise ScaffoldError('Unexpected FPCFilter packaging patch')
   run(['patch','--batch','--fuzz=0','-p1','-i',str(packaging_patch)],cwd=fpc_source)
   from fpcfilter_small_cloud_experiment import candidate as make_candidate
   fpc_header=fpc_source/'fastoutlierfilter.hpp'
   fpc_header.write_text(make_candidate(fpc_header.read_text()))
   (fpc_source/'FPCFilter.h').write_text('#define FPCFilter_VERSION_MAJOR 0\n#define FPCFilter_VERSION_MINOR 2\n')
   candidate_executable=root/'FPCFilter-candidate'
   compile_result=subprocess.run(['g++','-std=c++17','-O2','-fopenmp','-I',str(fpc_source),str(fpc_source/'main.cpp'),'-o',str(candidate_executable)],capture_output=True,text=True,check=False)
   if compile_result.returncode:raise ScaffoldError('FPCFilter diagnostic build failed')
   print('::notice title=FPCFilter package SHA256::'+records['fpcfilter'][3],flush=True)
   for case in ('repeat_1',):
    projects=root/('projects-'+case);projects.mkdir();odm_project=projects/'boruszyn';odm_project.mkdir()
    shutil.copytree(dataset/'images',odm_project/'images')
    shutil.copyfile(dataset/'gcp_list.txt',odm_project/'controls.txt')
    runenv=env2.copy();runenv.update({'ODM_CONDA_LOCAL_PREFIX':str(prefix),'PROJ_DATA':str(prefix/'share/proj'),'PROJ_LIB':str(prefix/'share/proj'),'PROJ_NETWORK':'OFF','PATH':str(prefix/'bin')+os.pathsep+os.defpath})
    command=[str(prefix/'bin/odm-dense-research'),'--gcp',str(odm_project/'controls.txt'),'--dsm','--pc-quality','lowest','--feature-quality','low','--max-concurrency','2','--matcher-neighbors','40','--skip-3dmodel','--skip-report','--dem-resolution','20','--orthophoto-resolution','20','--project-path',str(projects),'boruszyn']
    log=root/(case+'.log')
    with log.open('wb') as stream:trial=subprocess.run(command,env=runenv,stdout=stream,stderr=subprocess.STDOUT,check=False)
    from odm_registration_diagnostics import classify_log, classify_last_stage
    text=log.read_text(errors='replace')
    PHASE[0]=case+'_fpc_replay'
    from odm_boruszyn_fpc_trace import parse_filter_settings
    from odm_boruszyn_fpc_replay import ply_count
    from odm_fpc_real_subset import subset, run_pair
    settings=parse_filter_settings(text)
    source=odm_project/'opensfm/undistorted/openmvs/scene_dense_dense_filtered.ply'
    count=ply_count(source)
    if not settings['available'] or count is None or count < 1:raise ScaffoldError('Real filter replay settings or input unavailable')
    replay_root=root/'real-replays';replay_root.mkdir()
    results={}
    for n in (1,2,16,17,26,27):
     if n>count:continue
     replay_dir=replay_root/str(n);replay_dir.mkdir()
     sub=replay_dir/'input.ply';subset(source,sub,n)
     results[str(n)]=run_pair(prefix/'bin/FPCFilter',candidate_executable,sub,replay_dir,runenv,settings)
    full_dir=replay_root/'full';full_dir.mkdir()
    results['full']=run_pair(prefix/'bin/FPCFilter',candidate_executable,source,full_dir,runenv,settings)
    actual=ply_count(odm_project/'odm_filterpoints/point_cloud.ply')
    report={'settings':settings,'real_input_points':count,'odm_output_points':actual,'cases':results,
            'scope':'Separate replays of one reconstructed cloud; deterministic record-index subsets are not independent datasets or representative samples.'}
    print('::notice title=Real-cloud filter comparison::'+json.dumps(report,sort_keys=True),flush=True)
    outcome={'case':case,'returncode':trial.returncode,'dataset_commit':'f8e9eaba1a195ebcaab902f100df1edc8534b421','image_count':len(images),'control_locations':len(groups),'inconsistent_height_locations':1,'original_gcp_unchanged':True}
    if trial.returncode:
     outcome['failure']=classify_log(text,case,trial.returncode)
     outcome['failure'].update(classify_last_stage(text))
     from odm_boruszyn_trace import summarize_failure
     from odm_boruszyn_cloud_diagnostics import CLOUDS, pdal_summary
     outcome['stage_detail']=summarize_failure(text)
     outcome['stage_clouds']={}
     for label, relative in CLOUDS.items():
      path=odm_project/relative
      item={'present':path.is_file()}
      if path.is_file():
       result=subprocess.run([str(prefix/'bin/pdal'),'info','--summary',str(path)],env=runenv,text=True,capture_output=True,check=False)
       item['pdal_read_ok']=result.returncode==0
       if result.returncode==0:
        try:item.update(pdal_summary(json.loads(result.stdout)['summary']))
        except (KeyError,TypeError,ValueError):item['summary_invalid']=True
      outcome['stage_clouds'][label]=item
     print('::error title=Boruszyn diagnostic::'+json.dumps(outcome,sort_keys=True),flush=True)
     raise ScaffoldError('Boruszyn diagnostic failed')
    raster=odm_project/'odm_orthophoto/odm_orthophoto.tif';dsm=odm_project/'odm_dem/dsm.tif'
    if not raster.is_file() or not raster.stat().st_size or not dsm.is_file() or not dsm.stat().st_size:raise ScaffoldError('Missing dense raster output')
    from odm_raster_sanity import validate
    info=json.loads(subprocess.check_output([str(prefix/'bin/gdalinfo'),'-json','-stats',str(raster)],text=True,env=runenv))
    summary=validate(info)
    from odm_boruszyn_cloud_diagnostics import inspect
    from odm_boruszyn_trace import parse_stage_log
    record=inspect(odm_project,prefix,runenv)
    record['case']=case
    record['stage_log']=parse_stage_log(text)
    checked=subprocess.run([str(prefix/'bin/python'),'-s','-E',str(ROOT/'scripts/validate_dsm_raster.py'),str(dsm)],env=runenv,text=True,capture_output=True)
    record['dsm_validation_passed']=checked.returncode==0
    if checked.returncode==0:record['dsm_validation']=json.loads(checked.stdout)
    print('::notice title=Boruszyn repeat case::'+json.dumps(record,sort_keys=True),flush=True)
    if checked.returncode:raise ScaffoldError('DSM validation failed')
    PHASE[0]='private_downstream_counterfactual'
    if '16' not in results:raise ScaffoldError('Insufficient points for 16-point counterfactual')
    # Use the other freshly installed prefix as a disposable isolated binary overlay;
    # the original relocated prefix and its package files remain unchanged.
    overlay_prefix=project/'.pixi/envs/default'
    overlay_filter=overlay_prefix/'bin/FPCFilter'
    if sha256(overlay_filter)!=sha256(prefix/'bin/FPCFilter'):raise ScaffoldError('Original prefix binaries differ')
    # Unlink first: conda caches or relocated prefixes may share hardlinks.
    overlay_filter.unlink()
    shutil.copy2(candidate_executable,overlay_filter)
    if sha256(overlay_filter)!=sha256(candidate_executable):raise ScaffoldError('Private overlay identity mismatch')
    # Experiment only: replace the cloud in the private project with its
    # deterministic 16-point subset and delete prior downstream outputs.
    shutil.copy2(replay_root/'16/input.ply',source)
    for directory in ('odm_filterpoints','odm_georeferencing','odm_dem','odm_meshing','odm_texturing_25d','odm_orthophoto'):
     path=odm_project/directory
     if path.is_symlink():raise ScaffoldError('Unsafe downstream directory')
     if path.is_dir():shutil.rmtree(path)
    overlay_env=env2.copy();overlay_env.update({'ODM_CONDA_LOCAL_PREFIX':str(overlay_prefix),'PROJ_DATA':str(overlay_prefix/'share/proj'),'PROJ_LIB':str(overlay_prefix/'share/proj'),'PROJ_NETWORK':'OFF','PATH':str(overlay_prefix/'bin')+os.pathsep+os.defpath})
    overlay_command=command.copy();overlay_command[0]=str(overlay_prefix/'bin/odm-dense-research')
    overlay_command[1:1]=['--rerun-from','odm_filterpoints','--end-with','odm_dem']
    overlay_log=root/'counterfactual.log'
    with overlay_log.open('wb') as stream:counter=subprocess.run(overlay_command,env=overlay_env,stdout=stream,stderr=subprocess.STDOUT,check=False)
    counter_text=overlay_log.read_text(errors='replace')
    observed_settings=parse_filter_settings(counter_text)
    from odm_registration_diagnostics import classify_log, classify_last_stage
    outcome={'returncode':counter.returncode,'last_stage':classify_last_stage(counter_text),
             'input_points':ply_count(source),'filtered_points':ply_count(odm_project/'odm_filterpoints/point_cloud.ply'),
             'settings':observed_settings,
             'scope':'Counterfactual subset rerun with disposable patched FPCFilter overlay; not a production run.'}
    stats_path=odm_project/'odm_filterpoints/point_cloud_stats.json'
    if stats_path.is_file():
     data=json.loads(stats_path.read_text());v=data.get('spacing')
     if type(v) in (int,float) and __import__('math').isfinite(v):outcome['spacing']=v
    if counter.returncode:outcome['failure']=classify_log(counter_text,'counterfactual',counter.returncode)
    else:
     outcome['details']=inspect(odm_project,overlay_prefix,overlay_env)
     counter_dsm=odm_project/'odm_dem/dsm.tif'
     checked_counter=subprocess.run([str(overlay_prefix/'bin/python'),'-s','-E',str(ROOT/'scripts/validate_dsm_raster.py'),str(counter_dsm)],env=overlay_env,text=True,capture_output=True)
     outcome['dsm_validation_passed']=checked_counter.returncode==0
     if checked_counter.returncode==0:outcome['dsm_validation']=json.loads(checked_counter.stdout)
    print('::notice title=Counterfactual downstream ODM::'+json.dumps(outcome,sort_keys=True),flush=True)
    if counter.returncode or not outcome.get('dsm_validation_passed'):raise ScaffoldError('Counterfactual downstream failed')
   print('::notice title=Dense replay report::'+json.dumps({'count':len(identities),'lock_sha256':sha256(project/'pixi.lock'),'odm_package':odm.name,'odm_sha256':sha256(odm),'diagnostic_binary_overlay_in_disposable_prefix':True,'no_source_overlay':True,'opensfm':{'name':opensfm[0],'version':opensfm[1],'build':opensfm[2],'sha256':opensfm[3]},'openmvs':{'name':mvs[0],'version':mvs[1],'build':mvs[2],'sha256':mvs[3]}},sort_keys=True),flush=True)



def run_with_failure_notice():
 try:
  main()
 except (ScaffoldError, OSError, ValueError, subprocess.CalledProcessError) as error:
  print('::error title=Dense trial failure::' + json.dumps({'phase': PHASE[0], 'error_type': type(error).__name__}, sort_keys=True), flush=True)
  raise


if __name__ == '__main__':
 from common import fail_cli
 from build_opensfm_artifact_trial import build, test_downloaded
 import run_odm_full_opensfm_copr_trial as fast
 def fresh_run():
  with tempfile.TemporaryDirectory(prefix='fresh-full-opensfm-') as tmp:
   destination=Path(tmp)/'candidate';destination.mkdir()
   candidate=build(destination);digest=sha256(candidate)
   test_downloaded(destination,digest)
   # Bind every hash check to the just-audited and independently retested build.
   fast.EXPECTED_SHA256=digest
   globals()['EXPECTED_SHA256']=digest
   os.environ['ARTIFACT_DIR']=str(destination)
   print('::notice title=Fresh candidate SHA256::'+digest,flush=True)
   run_with_failure_notice()
 fail_cli(fresh_run)

