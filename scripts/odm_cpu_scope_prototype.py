#!/usr/bin/env python3
"""Experimental allowlisted adapter for an existing ODM dense research runner.

This is not a production launcher, sandbox, release package, or accuracy gate.
Only arguments listed here are passed to ODM. The supplied runner and its
underlying application remain trusted code and can be invoked independently.
"""
import argparse
import math
import os
import re
import subprocess
from pathlib import Path

from common import ScaffoldError, fail_cli

NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')


def bounded_int(text):
    try:
        n = int(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected integer') from exc
    if not 1 <= n <= 64:
        raise argparse.ArgumentTypeError('expected integer from 1 to 64')
    return n


def resolution(text):
    try:
        value = float(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected resolution in centimetres') from exc
    if not math.isfinite(value) or not 1 <= value <= 1000:
        raise argparse.ArgumentTypeError('resolution must be 1 to 1000 centimetres')
    return value


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--research-runner', required=True, type=Path,
                   help='absolute path to the existing private dense research runner')
    p.add_argument('--project-path', required=True, type=Path)
    p.add_argument('--gcp', type=Path, help='optional ODM-formatted controls; checkpoints must be withheld')
    p.add_argument('--max-concurrency', type=bounded_int, default=2)
    p.add_argument('--dem-resolution', type=resolution, default=20.0)
    p.add_argument('--orthophoto-resolution', type=resolution, default=20.0)
    p.add_argument('dataset', help='existing project directory name')
    return p


def command(args):
    runner = args.research_runner
    root = args.project_path
    if not runner.is_absolute() or not runner.is_file() or not os.access(runner,os.X_OK):
        raise ScaffoldError('Research runner must be an absolute executable file')
    if not root.is_absolute() or not root.is_dir():
        raise ScaffoldError('Project path must be an existing absolute directory')
    if not NAME.fullmatch(args.dataset) or args.dataset in ('.','..'):
        raise ScaffoldError('Invalid dataset directory name')
    project = root/args.dataset
    if not project.is_dir() or not (project/'images').is_dir():
        raise ScaffoldError('Existing project and images directory are required')
    gcp = args.gcp
    if gcp is not None and (not gcp.is_absolute() or not gcp.is_file()):
        raise ScaffoldError('Control file must be an existing absolute file')
    result = [str(runner), '--dsm', '--skip-3dmodel', '--skip-report',
              '--pc-quality', 'lowest', '--feature-quality', 'low',
              '--max-concurrency', str(args.max_concurrency),
              '--dem-resolution', str(args.dem_resolution),
              '--orthophoto-resolution', str(args.orthophoto_resolution)]
    if gcp is not None: result.extend(['--gcp',str(gcp)])
    result.extend(['--project-path',str(root),args.dataset])
    return result


def main():
    args = parser().parse_args()
    raise SystemExit(subprocess.run(command(args), check=False).returncode)


if __name__ == '__main__':
    fail_cli(main)
