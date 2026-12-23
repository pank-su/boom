// Smoke-test the actual WebAssembly loop, without a DOM or SDL.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {join} from 'node:path';
import {createGame, makeFrameCopy} from './public/engine.mjs';

// Check RGB -> opaque RGBA against the original byte loop. Include a
// non-zero target offset, reused storage and an unaligned fallback.
function reference(pixels) {
  const data = new Uint8ClampedArray(pixels.length * 4);
  for (let i=0, j=0; i<pixels.length; i++) {
    const x = pixels[i];
    data[j++] = x >>> 16; data[j++] = (x >>> 8)&255;
    data[j++] = x&255; data[j++] = 255;
  }
  return data;
}
const sample = new Uint32Array([0, 0xffffff, 0xff0000, 0xff00, 0xff, 0x123456, 0x8910fe]);
for (const offset of [4, 5]) {
  const bytes = new Uint8ClampedArray(sample.length*4 + offset + 1).fill(71);
  const target = bytes.subarray(offset, bytes.length-1);
  const copy = makeFrameCopy(target);
  copy(sample);
  assert.deepEqual(target, reference(sample));
  copy(sample.slice().reverse());
  assert.deepEqual(target, reference(sample.slice().reverse()));
  assert.ok(bytes.subarray(0,offset).every(x=>x===71));
  assert.equal(bytes.at(-1),71);
  assert.throws(() => copy(sample.subarray(1)), RangeError);
}
assert.throws(() => makeFrameCopy(new Uint8ClampedArray(7)), RangeError);
const rgba = new Uint8ClampedArray(320*200*4);
const copyFrame = makeFrameCopy(rgba);
function verifyFrame(pixels) {
  const before = pixels.slice();
  copyFrame(pixels);
  assert.deepEqual(rgba, reference(before));
  assert.deepEqual(pixels, before);
}

const dir = process.argv[2];
const module = await WebAssembly.compile(readFileSync(join(dir, 'boom.wasm')));
for (const phase of [1, 2]) {
  const wad = gunzipSync(readFileSync(join(dir, `phase${phase}.gz`)));
  const game = createGame(module, wad, 1, 2);
  const first = game.frame();
  assert.equal(first.level, phase === 1 ? 'E1M1' : 'MAP01');
  assert.equal(first.tic, 0);
  assert.equal(first.pixels.length, 64000);
  assert.ok(new Set(first.pixels).size > 16);
  verifyFrame(first.pixels);
  const start = first.pixels.slice();
  let audible = false;
  for (let i=1; i<=35; i++) {
    const next = game.frame(1 | 128);
    assert.equal(next.tic, i);
    verifyFrame(next.pixels);
    assert.equal(next.pcm.length, 630);
    audible ||= next.pcm.some(x => x !== 128);
    if (i === 35) assert.notDeepEqual(next.pixels, start);
  }
  assert.ok(audible);
  assert.equal(game.frame(1 << 14).tic, 0);
  assert.deepEqual(game.frame(16384).pixels, start);
  assert.throws(() => createGame(module, wad, 0, 2).frame(), /Level loading failed/);
  const count = phase === 1 ? 36 : 32;
  for (let i=1; i<=count; i++) {
    const run = createGame(module, wad, i, 2);
    const expected = phase === 1 ? `E${Math.ceil(i/9)}M${1+(i-1)%9}` : `MAP${String(i).padStart(2,'0')}`;
    const initial = run.frame();
    assert.equal(initial.level, expected);
    verifyFrame(initial.pixels);
    assert.equal(run.frame(1).tic, 1);
  }
  console.log(first.level, '35 live tics, audio and restart OK;', count, 'map starts');
}
