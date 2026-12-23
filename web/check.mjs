// Smoke-test the actual WebAssembly loop, without a DOM or SDL.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {join} from 'node:path';
import {createGame} from './public/engine.mjs';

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
  const start = first.pixels.slice();
  let audible = false;
  for (let i=1; i<=35; i++) {
    const next = game.frame(1 | 128);
    assert.equal(next.tic, i);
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
    assert.equal(run.frame().level, expected);
    assert.equal(run.frame(1).tic, 1);
  }
  console.log(first.level, '35 live tics, audio and restart OK;', count, 'map starts');
}
