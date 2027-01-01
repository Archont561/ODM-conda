import json
import subprocess
import sys
from pathlib import Path

import pytest
from common import ScaffoldError
import odm_cpu_scope_prototype as prototype


def make_project(tmp_path):
    runner = tmp_path/'runner'; runner.write_text('#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\nsys.exit(7)\n'); runner.chmod(0o755)
    root=tmp_path/'projects'; (root/'scene/images').mkdir(parents=True)
    return runner,root


def test_executes_only_allowlisted_flags_and_preserves_status(tmp_path):
    runner,root = make_project(tmp_path)
    control = tmp_path/'control.txt'; control.write_text('fixture')
    script=Path(prototype.__file__)
    done=subprocess.run([sys.executable,str(script),'--research-runner',str(runner),'--project-path',str(root),'--gcp',str(control),'scene'],text=True,capture_output=True)
    assert done.returncode == 7
    args=json.loads(done.stdout)
    assert args[:3] == ['--dsm','--skip-3dmodel','--skip-report']
    assert args[-5:] == ['--gcp',str(control),'--project-path',str(root),'scene']
    assert '--pc-classify' not in args and '--dtm' not in args


@pytest.mark.parametrize('unexpected', [['--dtm'],['--pc-classify'],['--dem-res','20'],['--max-concurrency','65'],['--dem-resolution','nan'],['--pc-quality','low']])
def test_rejects_unknown_abbreviated_and_invalid_options(tmp_path, unexpected):
    runner,root=make_project(tmp_path)
    with pytest.raises(SystemExit): prototype.parser().parse_args(['--research-runner',str(runner),'--project-path',str(root),*unexpected,'scene'])


def test_refuses_nonexistent_relative_or_traversing_inputs(tmp_path):
    runner,root=make_project(tmp_path)
    def parse(*extra): return prototype.parser().parse_args(['--research-runner',str(runner),'--project-path',str(root),*extra])
    for name in ('..','../scene','-scene','missing'):
        with pytest.raises((ScaffoldError,SystemExit)):
            prototype.command(parse(name))
    with pytest.raises(ScaffoldError): prototype.command(parse('--gcp','relative','scene'))
    args=parse('scene'); args.research_runner=Path('runner')
    with pytest.raises(ScaffoldError): prototype.command(args)
