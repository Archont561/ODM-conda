from report_odm_trial_failure import extract, sanitize


def test_redacts_urls_paths_and_skips_secrets():
    assert sanitize('2026 ERROR: failed /tmp/a/file https://example.com/t?q=x') == 'failed [path] [url]'
    assert sanitize('ERROR: token is private') is None
    assert sanitize('warning: skipped') is None
    result = extract('ERROR: broken /tmp/path\nOut of memory\n')
    assert result['error_lines'] == ['broken [path]']
    assert result['oom_marker_seen'] is True
