import hashlib
import sqlite3

import pytest

from opensfm_full_assets_fixture import verify_sensor_db


def test_sensor_db_verifier_checks_hash_and_reads_data(tmp_path):
    database = tmp_path / 'sensors.sqlite'
    with sqlite3.connect(database) as connection:
        connection.execute('CREATE TABLE sensors (id TEXT, focal REAL)')
        connection.execute('INSERT INTO sensors VALUES (?, ?)', ('camera model', 4.5))
    digest = hashlib.sha256(database.read_bytes()).hexdigest()
    assert verify_sensor_db(database, digest) == ('camera model', 4.5)
    with pytest.raises(ValueError, match='bytes'):
        verify_sensor_db(database, '0' * 64)
    link = tmp_path / 'link.sqlite'
    link.symlink_to(database)
    with pytest.raises(ValueError, match='unsafe'):
        verify_sensor_db(link, digest)
