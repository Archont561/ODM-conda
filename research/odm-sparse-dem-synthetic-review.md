# Synthetic sparse DEM: downsampling, fill, and median filtering

This is a controlled mechanism test, not a replay of the discarded private
raster. It does not determine the cause of earlier reconstructions, evaluate
surveyed accuracy or footprint coverage, or propose a production change.
Detailed measurements and binary/source identities are in
`odm-sparse-dem-synthetic-evidence.json`.

## Setup

We built FastRasterFilter from upstream commit
`c5d6c074619e573f641c808f9bdd9d431a0b7e4b`, using the archive SHA-256 pinned
in the recipe, against the local Pixi odm-dev GDAL library. This was a local
source build, **not** a test of the published package binary. Synthetic 59×65
Float32 rasters have 46 valid pixels and all other pixels nodata. The sequence
follows the ODM code path: GDAL's default nearest-neighbour 10% downsample,
GDAL fill-nodata defaults (inverse-distance, maximum distance 100 pixels,
zero smoothing iterations), high-resolution VRT overlay of the sparse input
over the filled raster, then FastRasterFilter radius 4, window size 512 and
one thread. The local `gdal raster fill-nodata` CLI is a surrogate for ODM's
pinned Python wrapper over GDAL FillNodata; it is not the hosted environment.

## Results

| Fixture | Downsample valid | Filled | Merged non-seed pixels | Filtered non-seed pixels | Filtered range |
|---|---:|---|---:|---:|---|
| Isolated samples | 1/30 | Constant | 45/3,835 | 0/3,835 | 10 to 10 |
| Clustered samples | 1/30 | Constant | 45/3,835 | 5/3,835 | 10 to 21 |
| Two downsample anchors | 2/30 | Nonconstant | 3,024/3,835 | 3,031/3,835 | 10 to 21 |

The first fixture independently reproduces the *pattern* observed in hosted
run 53192559656: downsampling leaves one sample, fill propagates its value,
the higher-resolution overlay is nonconstant, and median smoothing returns a
constant raster. The two controls illustrate that spatial arrangement and
surviving downsample anchors matter: a cluster of other values survives in one
case, and two different anchors yield a nonconstant fill and output in another.
They change more than one spatial detail and do not quantify causality for a
real DSM. The original raster geometry and pixel arrangement were discarded,
so the experiment does not establish that the same mechanism caused that run.

## Reproduction

From the repository root with the `odm-dev` Pixi environment installed:

```sh
mkdir -p .cache/dsm-synthetic
curl -fsSL https://codeload.github.com/OpenDroneMap/FastRasterFilter/tar.gz/c5d6c074619e573f641c808f9bdd9d431a0b7e4b -o .cache/dsm-synthetic/source.tar.gz
printf '%s  %s\n' 0dbbb42c4ac63adce825447641b366db1566bffee5d45b3e5fdae757f565993e .cache/dsm-synthetic/source.tar.gz | sha256sum -c -
tar xzf .cache/dsm-synthetic/source.tar.gz -C .cache/dsm-synthetic
src=.cache/dsm-synthetic/FastRasterFilter-c5d6c074619e573f641c808f9bdd9d431a0b7e4b
g++ -O2 -std=c++17 -fopenmp -I .pixi/envs/odm-dev/include "$src/main.cpp" "$src/vendor/mf2d/filter.cpp" -L "$PWD/.pixi/envs/odm-dev/lib" -Wl,-rpath,"$PWD/.pixi/envs/odm-dev/lib" -lgdal -lstdc++fs -o .cache/dsm-synthetic/fastrasterfilter
python scripts/odm_sparse_dem_experiment.py --gdal-library .pixi/envs/odm-dev/lib/libgdal.so --gdal-bin .pixi/envs/odm-dev/bin --filter .cache/dsm-synthetic/fastrasterfilter
```

The experiment creates only synthetic rasters in a temporary directory, removes
them on exit, and reports aggregates. Compiler and library differences may
change binary hashes and floating point results. Future work should evaluate
coverage-aware checks and separately designed alternatives using retained,
permissioned data, without lowering the current constant-raster validator.
