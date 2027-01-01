"""Private, pinned OpenMVS fusion instrumentation and fixed-vocabulary log parsing."""
import hashlib
import re
from pathlib import Path

from common import ScaffoldError

SOURCE_SHA256 = 'e629b39ec6a6943d9610bafd2e028191757fef21ada5151a4964d50747a35d9b'
FIELDS = ('seed_pixels', 'probe_outside', 'probe_nonpositive', 'probe_used', 'probe_low_confidence',
          'probe_depth_mismatch', 'probe_reprojection', 'probe_normal', 'candidates',
          'few_pixels', 'few_views', 'kept', 'prior_guard_rejected')


def instrument_text(text):
    """Add only counters to the serial dense-fusion path; fail closed on source drift."""
    if hashlib.sha256(text.encode()).hexdigest() != SOURCE_SHA256:
        raise ScaffoldError('Unexpected fusion source digest')
    start = text.index('void DepthMapsData::DenseFuseDepthMaps(')
    end = text.index('} // DenseFuseDepthMaps', start)
    head, block, tail = text[:start], text[start:end], text[end:]
    def swap(old, new):
        nonlocal block
        if block.count(old) != 1:
            raise ScaffoldError('Unexpected fusion instrumentation anchor')
        block = block.replace(old, new, 1)
    declaration = '\n\tunsigned long long ' + ', '.join('trace_'+f+' = 0' for f in FIELDS) + ';'
    swap('\tsize_t nDepths(0);', '\tsize_t nDepths(0);'+declaration)
    for old, new in (
        ('if (!Image8U::isInside(x, depthData.size))\n\t\t\t\treturn;', 'if (!Image8U::isInside(x, depthData.size)) { ++trace_probe_outside; return; }'),
        ('if (depth <= Depth(0))\n\t\t\t\treturn;', 'if (depth <= Depth(0)) { ++trace_probe_nonpositive; return; }'),
        ('if (useMask(x))\n\t\t\t\treturn;', 'if (useMask(x)) { ++trace_probe_used; return; }'),
        ('if (conf < minConfidence)\n\t\t\t\treturn;', 'if (conf < minConfidence) { ++trace_probe_low_confidence; return; }'),
        ('if (!IsDepthSimilar(depth, depthProj, OPTDENSE::fDepthDiffThreshold)) {', 'if (!IsDepthSimilar(depth, depthProj, OPTDENSE::fDepthDiffThreshold)) {\n\t\t\t\t\t++trace_probe_depth_mismatch;'),
        ('if (normSq(diff) > maxReprojErrorSq)\n\t\t\t\t\treturn;', 'if (normSq(diff) > maxReprojErrorSq) { ++trace_probe_reprojection; return; }'),
        ('if (refNormal.dot(normal) < normalError)\n\t\t\t\t\treturn;', 'if (refNormal.dot(normal) < normalError) { ++trace_probe_normal; return; }'),
        ('\t\t\t\tFusePoint(idxImage, ImageRef(j,i), 0);', '\t\t\t\t++trace_seed_pixels;\n\t\t\t\tFusePoint(idxImage, ImageRef(j,i), 0);'),
        ('\t\t\t\tif (!fusedViews.empty() &&\n', '\t\t\t\tif (!fusedViews.empty()) {\n\t\t\t\t\t++trace_candidates;\n\t\t\t\t\tif ((float)fusedPoints[0].size() + virtualSupport < (float)OPTDENSE::nMinPixelsFuse) ++trace_few_pixels;\n\t\t\t\t\tif ((float)fusedViews.size() + virtualSupport < (float)nMinViewsFuse) ++trace_few_views;\n\t\t\t\t}\n\t\t\t\tif (!fusedViews.empty() &&\n'),
        ('\t\t\t\t\t\t// create the corresponding 3D point', '\t\t\t\t\t\t++trace_kept;\n\t\t\t\t\t\t// create the corresponding 3D point'),
        ('\t\t\t\t\t}\n\t\t\t\t}\n\t\t\t\tif (!fusedViews.empty()) {\n\t\t\t\t\tnDepths', '\t\t\t\t\t} else { ++trace_prior_guard_rejected; }\n\t\t\t\t}\n\t\t\t\tif (!fusedViews.empty()) {\n\t\t\t\t\tnDepths'),
    ):
        swap(old, new)
    format_string = 'BORUSZYN_FUSION_TRACE_V1 ' + ' '.join(f+'=%llu' for f in FIELDS) + r'\n'
    args = ', '.join('trace_'+f for f in FIELDS)
    swap('\tprogress.close();', '\tprogress.close();\n\tstd::fprintf(stderr, "'+format_string+'", '+args+');\n\tstd::fflush(stderr);')
    if head.count('#include <atomic>') != 1:
        raise ScaffoldError('Unexpected fusion include')
    head = head.replace('#include <atomic>', '#include <atomic>\n#include <cstdio>', 1)
    # Trace the actual Scene::DenseReconstruction crop without changing the branch.
    scene_start = tail.index('bool Scene::DenseReconstruction(')
    scene_end = tail.index('} // DenseReconstruction', scene_start)
    before, scene, after = tail[:scene_start], tail[scene_start:scene_end], tail[scene_end:]
    def scene_swap(old, replacement):
        nonlocal scene
        if scene.count(old) != 1:
            raise ScaffoldError('Unexpected ROI instrumentation anchor')
        scene = scene.replace(old, replacement, 1)
    scene_swap('\tif (!pointcloud.IsEmpty()) {',
               '\tconst size_t trace_roi_before = pointcloud.GetSize();\n\tbool trace_roi_applied = false;\n\tif (!pointcloud.IsEmpty()) {')
    scene_swap('\t\tif (bCrop2ROI && IsBounded()) {',
               '\t\tif (bCrop2ROI && IsBounded()) {\n\t\t\ttrace_roi_applied = true;')
    scene_swap('\tif (OPTDENSE::bRemoveDmaps) {',
               '\tstd::fprintf(stderr, "BORUSZYN_ROI_TRACE_V1 before=%llu requested=%u applied=%u after=%llu\\n", (unsigned long long)trace_roi_before, (unsigned)bCrop2ROI, (unsigned)trace_roi_applied, (unsigned long long)pointcloud.GetSize());\n\tstd::fflush(stderr);\n\tif (OPTDENSE::bRemoveDmaps) {')
    return head + block + before + scene + after


def instrument(source):
    path = Path(source)/'libs/MVS/SceneDensify.cpp'
    if path.is_symlink() or not path.is_file():
        raise ScaffoldError('Unsafe fusion source')
    path.write_text(instrument_text(path.read_text()))


def parse_trace(text):
    pattern = r'BORUSZYN_FUSION_TRACE_V1 ' + r'\s+'.join(re.escape(f)+r'=(\d+)' for f in FIELDS)
    matches = re.findall(pattern, text)
    if not matches:
        return {'present': False}
    rows = [{name: int(value) for name, value in zip(FIELDS, row)} for row in matches]
    return {'present': True, 'runs': rows,
            'scope': 'Probe counts include recursive calls and overlap; candidate rejection categories can overlap. Instrumented build, not release binary.'}


def parse_roi_trace(text):
    pattern = r'BORUSZYN_ROI_TRACE_V1 before=(\d+) requested=([01]) applied=([01]) after=(\d+)'
    matches = re.findall(pattern, text)
    if not matches:
        return {'present': False}
    return {'present': True, 'runs': [{'before': int(a), 'requested': bool(int(b)),
                                      'applied': bool(int(c)), 'after': int(d)}
                                     for a, b, c, d in matches]}
