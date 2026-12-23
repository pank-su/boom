import {createGame} from './engine.mjs';

const $ = id => document.getElementById(id);
const canvas = document.querySelector('canvas');
const ctx = canvas.getContext('2d', {alpha: false});
const image = ctx.createImageData(320, 200);
const phase = $('phase'), level = $('level'), skill = $('skill');
const hashes = [
  '7323bcc168c5a45ff10749b339960e98314740a734c30d4b9f3337001f9e703d',
  'a8772e088847032510d97ba2312406a6998f21cbab44d4ff10696faa9c0ecd4b'
];
let game, module, data, loadedPhase, audio, gain, nextSound = 0;
let active = false, loading = false, dead = false, enabled = true, deadline = 0;
let mouse = 0, taps = 0, slot = 0, raf = 0;
const pressed = new Map();
const bindings = {KeyW:1,ArrowUp:1,KeyS:2,ArrowDown:2,KeyA:4,KeyD:8,
  ArrowLeft:16,ArrowRight:32,ShiftLeft:64,ShiftRight:64,Space:128,
  ControlLeft:128,ControlRight:128,KeyE:256,Tab:512,Minus:32768,Equal:65536};

function maps() {
  level.replaceChildren();
  const one = phase.value === '1';
  for (let i=0; i<(one ? 36 : 32); i++) {
    const name = one ? `E${Math.floor(i/9)+1}M${i%9+1}` : `MAP${String(i+1).padStart(2,'0')}`;
    level.add(new Option(name, String(i+1)));
  }
  selection();
}
function selection() {
  if (game) return;
  $('caption').textContent = `Freedoom / Phase ${phase.value}`;
  $('where').textContent = $('title').textContent = level.selectedOptions[0].text;
}
phase.onchange = maps;
level.onchange = selection;
maps();
['Fist','Pistol','Shotgun','Chaingun','Rocket launcher','Plasma','BFG','Chainsaw','Super shotgun']
  .forEach((name,i) => $('weapon').add(new Option(name,String(i+1))));
$('weapon').onchange = e => {slot = Number(e.target.value); e.target.value = '0'; canvas.focus({preventScroll:true});};

function unlockAudio() {
  if (!enabled) return;
  try {
    if (!audio) {
      audio = new AudioContext();
      gain = audio.createGain();
      gain.gain.value = 0.6;
      gain.connect(audio.destination);
    }
    audio.resume().catch(disableSound);
  } catch { disableSound(); }
}
function disableSound() {
  enabled = false;
  $('sound').textContent = 'Sound off';
  $('sound').setAttribute('aria-pressed','false');
  if (gain) gain.gain.value = 0;
}
function queue(samples) {
  if (!enabled || !audio || audio.state !== 'running' || !samples.length) return;
  const now = audio.currentTime;
  if (nextSound > now + 0.18) return;
  const buffer = audio.createBuffer(1, samples.length, 22050);
  const out = buffer.getChannelData(0);
  for (let i=0; i<samples.length; i++) out[i]=(samples[i]-128)/128;
  const source = audio.createBufferSource();
  source.buffer = buffer;
  source.connect(gain);
  if (nextSound < now) nextSound = now + 0.055;
  source.start(nextSound);
  nextSound += buffer.duration;
}
$('sound').onclick = () => {
  if (enabled) disableSound();
  else {
    enabled = true;
    unlockAudio();
    if (enabled) {
      gain.gain.value = 0.6;
      $('sound').textContent = 'Sound on';
      $('sound').setAttribute('aria-pressed','true');
    }
  }
};
function clearInput() { pressed.clear(); mouse = taps = slot = 0; }
function stop() {
  active = false;
  cancelAnimationFrame(raf);
  clearInput();
  if (document.pointerLockElement === canvas) document.exitPointerLock();
  if (audio) audio.suspend().catch(disableSound);
  $('pause').disabled = true;
}
function cover(title, label, status) {
  $('cover').hidden = false;
  $('title').textContent = title;
  $('play').textContent = label;
  $('status').textContent = status;
}
function pause() {
  if (!active) return;
  stop();
  cover('Paused', '▶ Resume', 'Press P to resume');
}
function start() {
  if (!game || active || loading) return;
  clearInput();
  unlockAudio();
  active = true;
  $('cover').hidden = true;
  $('pause').disabled = false;
  canvas.focus({preventScroll:true});
  deadline = performance.now() + 1000/35;
  raf = requestAnimationFrame(loop);
}
function fail(error) {
  stop();
  game = null;
  $('restart').disabled = true;
  $('change').hidden = true;
  cover('Error', 'Retry', error.message || 'Could not load the game');
}
function render(frame) {
  if (!frame) {
    stop(); game = null; $('restart').disabled = true; $('change').hidden = true;
    cover('Complete', 'Play again', 'End of campaign. Choose a map to play again.');
    return;
  }
  const {pixels,pcm,level:map,tic,hp,kills} = frame;
  const dst = image.data;
  for (let i=0,j=0; i<pixels.length; i++) {
    const x = pixels[i];
    dst[j++] = x >>> 16; dst[j++] = (x >>> 8)&255; dst[j++] = x&255; dst[j++] = 255;
  }
  ctx.putImageData(image,0,0);
  canvas.dataset.tic = String(tic);
  canvas.dataset.level = map;
  if ($('where').textContent !== map) $('where').textContent = map;
  queue(pcm);
  if (hp<=0) {
    dead = true; stop();
    cover('You died', 'Restart', `${kills} kills · Press R to retry`);
  }
}
function loop(now) {
  if (!active) return;
  try {
    if (now-deadline > 160) deadline=now;
    while (active && now>=deadline) {
      let keys=taps | (slot<<10) | (Math.max(-16384,Math.min(16383,Math.round(mouse)))<<17);
      for (const held of pressed.values()) keys |= held;
      taps=mouse=slot=0;
      render(game.frame(keys));
      deadline += 1000/35;
    }
    if (active) raf=requestAnimationFrame(loop);
  } catch (e) {fail(e);}
}
async function fetchFile(file) {
  const r = await fetch(file);
  if (!r.ok) throw Error(`Download failed (${r.status})`);
  return r;
}
async function campaign(n) {
  const response = await fetchFile(`phase${n}.gz`);
  const compressed = new Uint8Array(await response.arrayBuffer());
  // Some static servers already set Content-Encoding: gzip.
  const bytes = compressed[0] === 31 && compressed[1] === 139
    ? new Uint8Array(await new Response(new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
    : compressed;
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  if (Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('') !== hashes[n-1]) throw Error('Freedoom data failed verification');
  return bytes;
}
async function load() {
  if (loading) return;
  stop(); unlockAudio();
  loading = true; dead = false; game = null;
  const controls = [phase,level,skill,$('play'),$('restart'),$('change')];
  controls.forEach(c=>c.disabled=true);
  const n = Number(phase.value);
  selection();
  cover(level.selectedOptions[0].text, 'Loading…', `Preparing Freedoom: Phase ${n}`);
  try {
    const [compiled, bytes] = await Promise.all([
      module ?? fetchFile('boom.wasm').then(r=>r.arrayBuffer()).then(b=>WebAssembly.compile(b)),
      loadedPhase === n ? data : campaign(n)
    ]);
    module=compiled; data=bytes; loadedPhase=n;
    game = createGame(module,data,Number(level.value),Number(skill.value));
    $('cover').classList.add('live');
    $('change').hidden=false;
    render(game.frame());
  } catch (e) {fail(e);}
  finally {
    loading = false;
    controls.forEach(c=>c.disabled=false);
    $('restart').disabled = !game;
  }
  if (game) {start(); if (document.hidden) pause();}
}
function restart() {
  if (!game || loading) return;
  try {clearInput(); dead=false; render(game.frame(16384)); start();}
  catch (e) {fail(e);}
}
$('play').onclick = () => !game ? load() : dead ? restart() : start();
$('pause').onclick = pause;
$('change').onclick = load;
$('restart').onclick = restart;
if (!document.fullscreenEnabled) $('full').hidden=true;
$('full').onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await $('cabinet').requestFullscreen();
  } catch { $('full').hidden=true; }
};
document.onfullscreenchange = () => { $('full').textContent=document.fullscreenElement?'Exit':'Fullscreen'; };
window.addEventListener('blur',pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});
function press(code, id) {
  if (!active) return;
  const key = bindings[code];
  if (!key) return;
  taps |= key;
  if (key<512) pressed.set(id, key);
}
window.addEventListener('keydown', e => {
  if (!game || e.target instanceof HTMLSelectElement || e.altKey || e.metaKey || e.ctrlKey && !e.code.startsWith('Control')) return;
  if (e.code==='KeyP' || e.code==='Escape') {
    if (!e.repeat && !dead) { if (active) pause(); else if (e.code==='KeyP') start(); }
    return;
  }
  if (e.code==='KeyR' && !e.repeat) return restart();
  if (!active) return;
  if (e.code.startsWith('Digit')) slot=Number(e.code.slice(-1));
  if (bindings[e.code]) {
    e.preventDefault();
    if (!e.repeat) press(e.code,e.code);
  }
});
window.addEventListener('keyup',e=>pressed.delete(e.code));
for (const el of document.querySelectorAll('[data-key]')) {
  el.onpointerdown = e => {
    e.preventDefault(); el.setPointerCapture(e.pointerId);
    press(el.dataset.key,e.pointerId);
  };
  el.onlostpointercapture = e => pressed.delete(e.pointerId);
}
canvas.onpointerdown = e => {
  if (!active || e.button!==0) return;
  canvas.focus({preventScroll:true});
  if (e.pointerType==='touch') {canvas.setPointerCapture(e.pointerId); return;}
  if (!document.pointerLockElement) canvas.requestPointerLock?.()?.catch(()=>{});
  press('Space','mouse');
};
window.addEventListener('mouseup',()=>pressed.delete('mouse'));
canvas.onpointermove = e => {if (active && e.pointerType==='touch' && e.buttons) mouse-=e.movementX*65;};
document.addEventListener('mousemove',e=>{if(active && document.pointerLockElement===canvas)mouse-=e.movementX*29;});
document.addEventListener('pointerlockchange',()=>{if(!document.pointerLockElement)pause();});
