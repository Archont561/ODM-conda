/* Local-only pixel annotation; no network, geospatial transform, or target recognition. */
'use strict';

function jpegOrientation(bytes) {
  if (bytes.length < 4 || bytes[0] !== 0xff || bytes[1] !== 0xd8) throw Error('Not a JPEG');
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let pos = 2, orientation = null, foundExif = false, reachedScan = false;
  const range = (off, len, end) => { if (off < 0 || len < 0 || off + len > end) throw Error('Malformed EXIF'); };
  while (pos < bytes.length) {
    if (bytes[pos++] !== 0xff) throw Error('Malformed JPEG marker');
    while (pos < bytes.length && bytes[pos] === 0xff) pos++;
    if (pos >= bytes.length) throw Error('Truncated JPEG marker');
    const marker = bytes[pos++];
    if (marker === 0xda || marker === 0xd9) { reachedScan = true; break; }
    if (marker === 0x01 || (marker >= 0xd0 && marker <= 0xd7)) continue;
    range(pos, 2, bytes.length);
    const length = view.getUint16(pos, false), end = pos + length;
    if (length < 2 || end > bytes.length) throw Error('Malformed JPEG segment');
    const start = pos + 2;
    if (marker === 0xe1 && end - start >= 6 &&
        bytes[start] === 0x45 && bytes[start+1] === 0x78 && bytes[start+2] === 0x69 &&
        bytes[start+3] === 0x66 && bytes[start+4] === 0 && bytes[start+5] === 0) {
      if (foundExif) throw Error('Multiple EXIF segments');
      foundExif = true;
      const tiff = start + 6;
      range(tiff, 8, end);
      const endian = view.getUint16(tiff, false);
      if (endian !== 0x4949 && endian !== 0x4d4d) throw Error('Malformed EXIF byte order');
      const little = endian === 0x4949;
      if (view.getUint16(tiff + 2, little) !== 42) throw Error('Malformed EXIF TIFF');
      const ifd = tiff + view.getUint32(tiff + 4, little);
      range(ifd, 2, end);
      const count = view.getUint16(ifd, little);
      range(ifd + 2, count * 12 + 4, end);
      for (let i = 0; i < count; i++) {
        const entry = ifd + 2 + i * 12;
        if (view.getUint16(entry, little) === 0x0112) {
          if (orientation !== null || view.getUint16(entry + 2, little) !== 3 || view.getUint32(entry + 4, little) !== 1)
            throw Error('Invalid EXIF orientation');
          orientation = view.getUint16(entry + 8, little);
        }
      }
    }
    pos = end;
  }
  if (!reachedScan) throw Error('Incomplete JPEG');
  if (orientation !== null && (orientation < 1 || orientation > 8)) throw Error('Invalid EXIF orientation');
  return orientation === null ? 1 : orientation;
}

const safeToken = s => typeof s === 'string' && /^[A-Za-z0-9_.+-]+$/.test(s) && s !== '.' && s !== '..';
function validateManifest(data) {
  if (!data || typeof data !== 'object' || !data.groups || typeof data.groups !== 'object' ||
      Array.isArray(data.groups) || Object.keys(data.groups).length < 2 || !Array.isArray(data.targets))
    throw Error('Manifest requires at least two groups and a targets array');
  const images = new Map();
  for (const [group, entries] of Object.entries(data.groups)) {
    if (!safeToken(group) || !Array.isArray(entries) || !entries.length) throw Error('Invalid group');
    const names = new Set();
    for (const entry of entries) {
      if (!entry || !safeToken(entry.name) || !/\.jpe?g$/i.test(entry.name) ||
          !Number.isSafeInteger(entry.width) || !Number.isSafeInteger(entry.height) || entry.width < 1 || entry.height < 1 || names.has(entry.name))
        throw Error('Invalid group image');
      names.add(entry.name);
      if (images.has(entry.name) && (images.get(entry.name).width !== entry.width || images.get(entry.name).height !== entry.height))
        throw Error('Conflicting image dimensions');
      images.set(entry.name, {width: entry.width, height: entry.height});
    }
  }
  const labels = new Set();
  for (const target of data.targets) {
    if (!target || !safeToken(target.label) || labels.has(target.label) || !['control','checkpoint'].includes(target.role) ||
        !['x','y','z'].every(k => typeof target[k] === 'number' && Number.isFinite(target[k])) || !Array.isArray(target.observations))
      throw Error('Invalid target');
    labels.add(target.label);
    const observed = new Set();
    for (const obs of target.observations) {
      const image = images.get(obs.image);
      if (!image || observed.has(obs.image) || !Number.isFinite(obs.px) || !Number.isFinite(obs.py) ||
          obs.px < 0 || obs.py < 0 || obs.px >= image.width || obs.py >= image.height)
        throw Error('Invalid existing observation');
      observed.add(obs.image);
    }
  }
  if (!data.targets.length) throw Error('Manifest has no targets');
  return images;
}

function clickToPixel(x, y, rect, image) {
  if (!Number.isFinite(x) || !Number.isFinite(y) || rect.width <= 0 || rect.height <= 0 ||
      x < rect.left || y < rect.top || x >= rect.left + rect.width || y >= rect.top + rect.height)
    throw Error('Click outside displayed image');
  return {px: Math.floor((x - rect.left) * image.width / rect.width),
          py: Math.floor((y - rect.top) * image.height / rect.height)};
}
function setObservation(target, image, px, py) {
  const index = target.observations.findIndex(o => o.image === image);
  const observation = {image, px, py};
  if (index < 0) target.observations.push(observation);
  else target.observations[index] = observation;
}
if (typeof module !== 'undefined') module.exports = {jpegOrientation, validateManifest, clickToPixel, setObservation};

if (typeof document !== 'undefined') {
  const $ = id => document.getElementById(id);
  let data = null, dimensions = new Map(), files = new Map(), activeUrl = null, loaded = false, generation = 0;
  const status = text => { $('status').textContent = text; };
  const option = (value, label) => { const o = document.createElement('option'); o.value = value; o.textContent = label; return o; };
  const currentTarget = () => data.targets.find(t => t.label === $('target').value);
  function marker() {
    const obs = currentTarget()?.observations.find(o => o.image === $('image').value);
    const img = dimensions.get($('image').value);
    $('marker').hidden = !obs || !img || !loaded;
    if (obs && img && loaded) { $('marker').style.left = `${100 * (obs.px + .5) / img.width}%`; $('marker').style.top = `${100 * (obs.py + .5) / img.height}%`; }
  }
  function zoom() { if (loaded) $('photo').style.width = `${dimensions.get($('image').value).width * Number($('zoom').value)}px`; }
  function clearPhoto() {
    ++generation; loaded = false; $('photo').removeAttribute('src'); $('marker').hidden = true;
    if (activeUrl) URL.revokeObjectURL(activeUrl);
    activeUrl = null;
  }
  async function showImage() {
    clearPhoto();
    if (!data || !files.has($('image').value)) { status('Select the matching local JPEG files.'); return; }
    const file = files.get($('image').value), name = $('image').value, current = generation;
    try {
      const orientation = jpegOrientation(new Uint8Array(await file.arrayBuffer()));
      if (current !== generation) return;
      if (orientation !== 1) throw Error('JPEG orientation is not 1; normalize a private copy and recheck pixel coordinates.');
      activeUrl = URL.createObjectURL(file);
      $('photo').onload = () => {
        if (current !== generation) return;
        const expected = dimensions.get(name);
        if ($('photo').naturalWidth !== expected.width || $('photo').naturalHeight !== expected.height) {
          clearPhoto(); status('JPEG dimensions do not match manifest.'); return;
        }
        loaded = true; zoom(); marker(); status(`Viewing ${name}. Click the identified ${currentTarget().role} target; verify its identity independently.`);
      };
      $('photo').onerror = () => { if (current === generation) { clearPhoto(); status('Cannot decode JPEG.'); } };
      $('photo').src = activeUrl;
    } catch (err) { if (current === generation) status(String(err.message || err)); }
  }
  $('manifest').addEventListener('change', async e => {
    clearPhoto(); data = null; files = new Map(); $('files').value = '';
    $('target').replaceChildren(); $('image').replaceChildren();
    try {
      const parsed = JSON.parse(await e.target.files[0].text());
      dimensions = validateManifest(parsed); data = parsed;
      for (const target of data.targets) $('target').append(option(target.label, `${target.label} (${target.role})`));
      for (const name of [...dimensions.keys()].sort()) $('image').append(option(name, name));
      status('Manifest loaded. Select matching local JPEG files.');
    } catch (err) { status(String(err.message || err)); }
  });
  $('files').addEventListener('change', e => {
    clearPhoto(); files = new Map();
    for (const file of e.target.files) {
      if (files.has(file.name)) { files = new Map(); status('Duplicate selected image basename.'); return; }
      if (dimensions.has(file.name)) files.set(file.name, file);
    }
    showImage();
  });
  $('image').addEventListener('change', showImage);
  $('target').addEventListener('change', () => { if (data) { marker(); if (loaded) status(`Viewing ${$('image').value}; selected ${currentTarget().role} ${currentTarget().label}.`); } });
  $('zoom').addEventListener('input', zoom);
  $('photo').addEventListener('click', e => {
    if (!loaded || !data) return;
    try {
      const point = clickToPixel(e.clientX, e.clientY, $('photo').getBoundingClientRect(), dimensions.get($('image').value));
      setObservation(currentTarget(), $('image').value, point.px, point.py); marker();
      status(`Recorded ${currentTarget().label} in ${$('image').value} at ${point.px}, ${point.py}. Export to save.`);
    } catch (err) { status(String(err.message || err)); }
  });
  $('remove').addEventListener('click', () => {
    if (!data) return;
    const target = currentTarget(); target.observations = target.observations.filter(o => o.image !== $('image').value);
    marker(); status('Observation removed from the in-memory manifest; export to save.');
  });
  $('export').addEventListener('click', () => {
    if (!data) { status('Load a manifest first.'); return; }
    try {
      validateManifest(data);
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2) + '\n'], {type:'application/json'}));
      const link = document.createElement('a'); link.href = url; link.download = 'checkpoint-manifest.json'; link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status('Exported private manifest. Run the preflight and independently review the actual ODM inputs.');
    } catch (err) { status(String(err.message || err)); }
  });
}
