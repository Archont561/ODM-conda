"""Fixed-vocabulary trial failure categories; never emit exception messages."""

RASTER_ERRORS = {
    'Invalid raster dimensions': 'invalid_dimensions',
    'Invalid geotransform': 'invalid_geotransform',
    'Degenerate geotransform': 'degenerate_geotransform',
    'Missing raster CRS': 'missing_crs',
    'Expected at least three raster bands': 'insufficient_bands',
    'Missing or non-finite raster statistics': 'missing_or_nonfinite_statistics',
    'Invalid raster statistics': 'invalid_statistics',
    'Out-of-range Byte raster statistics': 'out_of_range_byte_statistics',
}


def orthophoto_failure(error):
    """Map exact known validator errors; unfamiliar messages never leave process."""
    return RASTER_ERRORS.get(str(error), 'other')


def dsm_failure(stderr):
    """Fixed substring categories only; stderr itself remains private."""
    known = (
        ('DSM is constant; no elevation variation', 'constant'),
        ('DSM has no valid pixels or has unmasked nonfinite pixels', 'empty_or_nonfinite'),
        ('DSM must have positive dimensions and one band', 'invalid_dimensions_or_bands'),
        ('invalid DSM geotransform', 'invalid_geotransform'),
        ('DSM requires a projected CRS', 'invalid_crs'),
        ('DSM pixel read failed', 'pixel_read_failed'),
        ('Cannot open DSM', 'open_failed'),
    )
    return next((category for text, category in known if text in stderr), 'other')
