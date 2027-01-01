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


from odm_dem_trace_notices import safe_dir, save, baseline_payload, classify_validation, STAGES, PHASES, identity_payload

PHASE = ["candidate_build"]
REASON = ["candidate_build_failed"]
SPOOL = safe_dir(os.environ['ODM_DEM_TRACE_SPOOL'])


def mark(phase, reason='none'):
 PHASE[0]=phase; REASON[0]=reason
 save(SPOOL,'status',{'phase':phase,'reason':reason})


def report_failure(case, text, code, reason, trace, project):
 from odm_boruszyn_fpc_replay import ply_count
 from odm_registration_diagnostics import classify_last_stage
 stage=classify_last_stage(text).get('last_recognized_stage')
 if stage not in STAGES:stage='unknown'
 data={'case':case,'returncode':code,'validation':'not_run','reason':reason,'last_stage':stage,
       'cloud_counts':{'input':ply_count(project/'opensfm/undistorted/openmvs/scene_dense_dense_filtered.ply'),
                       'filtered':ply_count(project/'odm_filterpoints/point_cloud.ply'),'georeferenced':None},
       'dsm':{'dimensions':None,'minimum':None,'maximum':None,'valid_pixels':None,'masked_pixels':None},'trace':trace}
 baseline_payload(data,case);save(SPOOL,case,data)



def build_with_full_opensfm(work, candidate, crate):
 verify_candidate(candidate)
 original_build, original_configure, original_run = bundle.build_recipe, bundle.configure_odm_research_recipe, bundle.run
 substitutions, audits, recipes = [], [], []
 def build_selected(recipe, name, destination, *, skip_tests=False):
  mark('package_build','candidate_build_failed')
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
  mark('package_build','candidate_build_failed')
  print('Private build phase: baseline packages built',flush=True)
  shutil.rmtree(work); crate.unlink()
  opc=build_recipe(ROOT/'research/recipes/openpointclass-research/recipe.yaml','openpointclass-research',root/'opc')
  dense=build_recipe(ROOT/'research/recipes/openmvs-dense-research/recipe.yaml','openmvs-dense-research',root/'dense')
  mark('package_build','candidate_build_failed')
  print('Private build phase: dense OpenMVS built',flush=True)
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
  mark('prefix_install','unexpected_error')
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
   print('Private build phase: locked prefix verified',flush=True)
   if inventory_identities(inventory(prefix))!=identities:raise ScaffoldError('Relocated inventory differs')
   if (relocated/'pixi.lock').read_bytes()!=(project/'pixi.lock').read_bytes():raise ScaffoldError('Lock changed on replay')
   mark('dataset_prepare','unexpected_error')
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
   mark('fpc_diagnostic_build','unexpected_error')
   # A separate diagnostic binary only; the actual ODM prefix remains unchanged.
   archive=root/'fpc-source.tar.gz'
   run(['curl','--fail','--silent','--show-error','--location','https://codeload.github.com/OpenDroneMap/FPCFilter/tar.gz/6e0c1c0113939823b2ff3c2eef4d5907e7f5db6b','--output',str(archive)])
   if sha256(archive)!='fb303e298ad5e5f246a20095ce0992b97e0cf6605387df5fd3e2d930516025a8':raise ScaffoldError('Unexpected FPCFilter source archive')
   with tarfile.open(archive,'r:gz') as src:src.extractall(path=root,filter='data')
   fpc_source=root/'FPCFilter-6e0c1c0113939823b2ff3c2eef4d5907e7f5db6b'
   packaging_patch=ROOT/'recipes/fpcfilter/patches/0001-Write-no-normals-radius-sampling-results-back.patch'
   if sha256(packaging_patch)!='aae6c9914478ecfaa5d2cd5c8704342752dc2c24d8a441e02c728e60728faa6a':raise ScaffoldError('Unexpected FPCFilter packaging patch')
   run(['patch','--batch','--fuzz=0','-p1','-i',str(packaging_patch)],cwd=fpc_source)
   from fpcfilter_spacing_rng_experiment import transform
   from odm_fpc_spacing_real import VARIANTS
   binaries={}
   for variant in VARIANTS:
    tree=root/('fpc-'+variant);shutil.copytree(fpc_source,tree)
    header=tree/'fastoutlierfilter.hpp';header.write_text(transform(header.read_text(),variant))
    (tree/'FPCFilter.h').write_text('#define FPCFilter_VERSION_MAJOR 0\n#define FPCFilter_VERSION_MINOR 2\n')
    executable=tree/'FPCFilter-diagnostic'
    result=subprocess.run(['g++','-std=c++17','-O2','-fopenmp','-I',str(tree),str(tree/'main.cpp'),'-o',str(executable)],capture_output=True,text=True,check=False)
    if result.returncode:raise ScaffoldError('Spacing diagnostic build failed')
    binaries[variant]=executable
   print('Private filter package identity verified',flush=True)
   mark('instrument_private_dem_sources')
   from odm_dem_trace_instrument import instrument_app, parse_trace
   app=prefix/'share/odm-conda/odm-dense-research/app'
   instrument_app(app,ROOT/'scripts/odm_dem_trace_runtime.py')
   identity={'opensfm_sha256':opensfm[3],'fpcfilter_sha256':records['fpcfilter'][3],'openmvs_sha256':mvs[3],
             'odm_sha256':sha256(odm),'lock_sha256':sha256(project/'pixi.lock'),'private_dem_overlay':True}
   identity_payload(identity);save(SPOOL,'identity',identity)
   print('Private DEM aggregate instrumentation enabled',flush=True)
   successful_cases=[]
   for case in ('repeat_1','repeat_2'):
    mark(case+'_baseline_pipeline')
    projects=root/('projects-'+case);projects.mkdir();odm_project=projects/'boruszyn';odm_project.mkdir()
    shutil.copytree(dataset/'images',odm_project/'images')
    shutil.copyfile(dataset/'gcp_list.txt',odm_project/'controls.txt')
    runenv=env2.copy();runenv.update({'ODM_CONDA_LOCAL_PREFIX':str(prefix),'PROJ_DATA':str(prefix/'share/proj'),'PROJ_LIB':str(prefix/'share/proj'),'PROJ_NETWORK':'OFF','PATH':str(prefix/'bin')+os.pathsep+os.defpath})
    command=[str(prefix/'bin/odm-dense-research'),'--gcp',str(odm_project/'controls.txt'),'--dsm','--pc-quality','lowest','--feature-quality','low','--max-concurrency','2','--matcher-neighbors','40','--skip-3dmodel','--skip-report','--dem-resolution','20','--orthophoto-resolution','20','--project-path',str(projects),'boruszyn']
    log=root/(case+'.log')
    with log.open('wb') as stream:trial=subprocess.run(command,env=runenv,stdout=stream,stderr=subprocess.STDOUT,check=False)
    from odm_registration_diagnostics import classify_log, classify_last_stage
    text=log.read_text(errors='replace')
    traces=parse_trace(text)
    if trial.returncode:
     REASON[0]='baseline_process_failed'
     report_failure(case,text,trial.returncode,REASON[0],traces,odm_project)
     raise ScaffoldError('Private baseline process failed')
    raster=odm_project/'odm_orthophoto/odm_orthophoto.tif';dsm=odm_project/'odm_dem/dsm.tif'
    if not raster.is_file() or not raster.stat().st_size or not dsm.is_file() or not dsm.stat().st_size:
     REASON[0]='missing_output';report_failure(case,text,trial.returncode,REASON[0],traces,odm_project);raise ScaffoldError('Missing dense raster output')
    from odm_raster_sanity import validate
    info=json.loads(subprocess.check_output([str(prefix/'bin/gdalinfo'),'-json','-stats',str(raster)],text=True,env=runenv))
    summary=validate(info)
    from odm_boruszyn_cloud_diagnostics import inspect
    from odm_boruszyn_trace import parse_stage_log
    record=inspect(odm_project,prefix,runenv)
    record['case']=case
    record['stage_log']=parse_stage_log(text)
    checked=subprocess.run([str(prefix/'bin/python'),'-s','-E',str(ROOT/'scripts/validate_dsm_raster.py'),str(dsm)],env=runenv,text=True,capture_output=True)
    validator_reason=classify_validation(checked.returncode,checked.stderr)
    validation=json.loads(checked.stdout) if checked.returncode==0 else {}
    from odm_registration_diagnostics import classify_last_stage
    stage=classify_last_stage(text).get('last_recognized_stage')
    if stage not in STAGES:stage='unknown'
    def count(label):
     value=record['clouds'].get(label,{}).get('point_count')
     return value if type(value) is int and value >= 0 else None
    dsm_summary=record.get('dsm',{})
    summary={'case':case,'returncode':trial.returncode,'validation':'passed' if checked.returncode==0 else 'failed',
             'reason':validator_reason,'last_stage':stage,
             'cloud_counts':{'input':count('openmvs_visibility_filtered_ply'),'filtered':count('filtered_ply'),'georeferenced':count('georeferenced')},
             'dsm':{'dimensions':dsm_summary.get('dimensions'),'minimum':dsm_summary.get('minimum'),'maximum':dsm_summary.get('maximum'),
                    'valid_pixels':validation.get('valid_pixels'),'masked_pixels':validation.get('masked_pixels')},'trace':traces}
    baseline_payload(summary,case);save(SPOOL,case,summary)
    if checked.returncode:
     REASON[0]=validator_reason
     raise ScaffoldError('Private DSM validation failed')
    expected={'renderdem_tiles','tiles_vrt','small_before_fill','small_after_fill','merged_vrt','before_smoothing','after_smoothing','before_crop','after_crop'}
    final_traces=[item for item in traces if item['scope']=='dsm']
    if {item['stage'] for item in final_traces}!=expected or any(item.get('error') or item.get('summary',{}).get('scan_skipped') or any(g.get('skipped_tiles') for g in item.get('groups',[])) for item in final_traces):
     REASON[0]='trace_incomplete';summary['reason']=REASON[0];baseline_payload(summary,case);save(SPOOL,case,summary)
     raise ScaffoldError('Private DSM trace incomplete')
    successful_cases.append((case,odm_project,runenv,text))
   for case,odm_project,runenv,text in successful_cases:
    mark(case+'_private_spacing_replay','spacing_replay_failed')
    from odm_boruszyn_fpc_trace import parse_filter_settings
    from odm_fpc_spacing_real import compare
    settings=parse_filter_settings(text)
    source=odm_project/'opensfm/undistorted/openmvs/scene_dense_dense_filtered.ply'
    output=odm_project/'odm_filterpoints/point_cloud.ply'
    if not settings['available'] or not source.is_file():raise ScaffoldError('Real spacing replay settings or input unavailable')
    result=compare(source,binaries,root/(case+'-spacing-replays'),runenv,settings,output)
    stats_path=odm_project/'odm_filterpoints/point_cloud_stats.json'
    if stats_path.is_file():
     data=json.loads(stats_path.read_text());v=data.get('spacing')
     if type(v) in (int,float) and __import__('math').isfinite(v):result['odm_spacing']=v
    save(SPOOL,'spacing_'+case,{'case':case,'report':result})
    for value in result['cases'].values():
     if not value['fixed_tiebreak_same_sample_sequence_all_threads'] or not value['fixed_tiebreak_same_spacing_all_threads']:
      raise ScaffoldError('Fixed-control spacing is not repeatable')
   mark('complete')




def run_with_failure_notice():
 try:
  main()
 except Exception:
  # Fixed vocabulary only: the reporter never exports exceptions or paths.
  reason=REASON[0] if REASON[0] != 'none' else 'unexpected_error'
  save(SPOOL,'status',{'phase':PHASE[0] if PHASE[0] in PHASES else 'candidate_build','reason':reason})
  raise


if __name__ == '__main__':
 from common import fail_cli
 from build_opensfm_artifact_trial import build, test_downloaded
 import run_odm_full_opensfm_copr_trial as fast
 def fresh_run():
  with tempfile.TemporaryDirectory(prefix='fresh-full-opensfm-') as tmp:
   mark('candidate_build','candidate_build_failed')
   destination=Path(tmp)/'candidate';destination.mkdir()
   candidate=build(destination);digest=sha256(candidate)
   test_downloaded(destination,digest)
   # Bind every hash check to the just-audited and independently retested build.
   fast.EXPECTED_SHA256=digest
   globals()['EXPECTED_SHA256']=digest
   os.environ['ARTIFACT_DIR']=str(destination)
   print('Private full-asset candidate verified',flush=True)
   run_with_failure_notice()
 fail_cli(fresh_run)

