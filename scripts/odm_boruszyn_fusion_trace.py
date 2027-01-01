"""Private, pinned OpenMVS fusion instrumentation and fixed-vocabulary log parsing."""
import hashlib
import math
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



APP_SHA256 = 'b3b0ed0685bf4e2940fa05302fae3e7ab13bb33e5d2945fe8731a223168ab6a3'
ROI_INPUT_FIELDS = ('initially_bounded', 'attempted', 'bounded', 'sparse_count', 'sparse_inside',
                    'cameras_count', 'cameras_inside', 'roi_x', 'roi_y', 'roi_z',
                    'sparse_x', 'sparse_y', 'sparse_z', 'camera_x', 'camera_y', 'camera_z')


def instrument_app_text(text):
    if hashlib.sha256(text.encode()).hexdigest() != APP_SHA256:
        raise ScaffoldError('Unexpected OpenMVS app source digest')
    anchor = '\tif (!scene.IsBounded() && OPT::fScaleROI > 0)\n'
    if text.count(anchor) != 1:
        raise ScaffoldError('Unexpected ROI source anchor')
    text = text.replace(anchor, '\tconst bool trace_initial_bound = scene.IsBounded();\n'
                        '\tconst bool trace_attempt = !trace_initial_bound && OPT::fScaleROI > 0;\n' + anchor, 1)
    marker = '\tif (!OPT::strExportROIFileName.empty()) {\n'
    if text.count(marker) != 1 or text.count('#include <boost/program_options.hpp>') != 1:
        raise ScaffoldError('Unexpected ROI metadata anchor')
    snippet = r"""
	{
		const bool bounded = scene.IsBounded();
		unsigned long long sparseCount=0, sparseInside=0, cameraCount=0, cameraInside=0;
		Eigen::Vector3f pmin=Eigen::Vector3f::Constant(std::numeric_limits<float>::max());
		Eigen::Vector3f pmax=Eigen::Vector3f::Constant(-std::numeric_limits<float>::max());
		Eigen::Vector3f cmin=pmin, cmax=pmax;
		if (bounded) {
			for (const auto& point : scene.pointcloud.points) {
				const Eigen::Vector3f v(Cast<float>(point));
				if (!v.allFinite()) continue;
				++sparseCount;
				if (scene.obb.Intersects(v)) ++sparseInside;
				const Eigen::Vector3f q(scene.obb.m_rot * v);
				pmin=pmin.cwiseMin(q); pmax=pmax.cwiseMax(q);
			}
			for (const auto& image : scene.images) {
				if (!image.IsValid()) continue;
				const Eigen::Vector3f v(Cast<float>(image.camera.C));
				if (!v.allFinite()) continue;
				++cameraCount;
				if (scene.obb.Intersects(v)) ++cameraInside;
				const Eigen::Vector3f q(scene.obb.m_rot * v);
				cmin=cmin.cwiseMin(q); cmax=cmax.cwiseMax(q);
			}
		}
		const Eigen::Vector3f ps(sparseCount ? Eigen::Vector3f(pmax-pmin) : Eigen::Vector3f::Zero());
		const Eigen::Vector3f cs(cameraCount ? Eigen::Vector3f(cmax-cmin) : Eigen::Vector3f::Zero());
		const Eigen::Vector3f es(bounded ? Eigen::Vector3f(scene.obb.m_ext*2.f) : Eigen::Vector3f::Zero());
		std::fprintf(stderr, "BORUSZYN_ROI_INPUT_V1 initially_bounded=%u attempted=%u bounded=%u sparse_count=%llu sparse_inside=%llu cameras_count=%llu cameras_inside=%llu roi_x=%.9g roi_y=%.9g roi_z=%.9g sparse_x=%.9g sparse_y=%.9g sparse_z=%.9g camera_x=%.9g camera_y=%.9g camera_z=%.9g\n", (unsigned)trace_initial_bound, (unsigned)trace_attempt, (unsigned)bounded, sparseCount, sparseInside, cameraCount, cameraInside, es[0], es[1], es[2], ps[0], ps[1], ps[2], cs[0], cs[1], cs[2]);
		std::fflush(stderr);
	}
"""
    text = text.replace(marker, snippet + marker, 1)
    return text.replace('#include <boost/program_options.hpp>', '#include <boost/program_options.hpp>\n#include <cstdio>\n#include <limits>', 1)


def parse_roi_input_trace(text):
    floating = r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)'
    pieces = [re.escape(name) + (r'=([01])' if i < 3 else r'=(\d+)' if i < 7 else '='+floating)
              for i, name in enumerate(ROI_INPUT_FIELDS)]
    matches = re.findall(r'BORUSZYN_ROI_INPUT_V1 ' + r'\s+'.join(pieces), text)
    rows = []
    for values in matches:
        row = {name: bool(int(v)) if i < 3 else int(v) if i < 7 else float(v)
               for i, (name, v) in enumerate(zip(ROI_INPUT_FIELDS, values))}
        if all(math.isfinite(row[name]) and row[name] >= 0 for name in ROI_INPUT_FIELDS[7:]):
            rows.append(row)
    return {'present': bool(rows), 'runs': rows,
            'scope': 'Box side lengths and extrema spans in ROI-oriented axes; unverified units, extrema outlier-sensitive, inside counts use initial unexpanded ROI. Not accuracy validation.'}


def instrument(source):
    path = Path(source)/'libs/MVS/SceneDensify.cpp'
    if path.is_symlink() or not path.is_file():
        raise ScaffoldError('Unsafe fusion source')
    app = Path(source)/'apps/DensifyPointCloud/DensifyPointCloud.cpp'
    if app.is_symlink() or not app.is_file():
        raise ScaffoldError('Unsafe ROI app source')
    fusion = instrument_text(path.read_text())
    roi_app = instrument_app_text(app.read_text())
    path.write_text(fusion)
    app.write_text(roi_app)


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
