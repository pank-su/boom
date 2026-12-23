// Blood retains ownership of the level, framebuffer and audio. Asyncify only
// suspends the exported game loop at the platform boundary between two tics.
export function createGame(module, wad, id, skill) {
  const decoder = new TextDecoder();
  let input = 0, pending = null, started = false, ended = false;
  function present(ptr, count, sound, length, name, size, tic, hp, bullets, kills) {
    if (e.asyncify_get_state() === 2) {
      e.asyncify_stop_rewind();
      return input;
    }
    if (count !== 64000 || (length !== 630 && length !== 0)) throw Error('Invalid frame');
    const buffer = e.memory.buffer;
    pending = {
      pixels: new Uint32Array(buffer, ptr >>> 0, count),
      pcm: new Uint8Array(buffer, sound >>> 0, length),
      level: decoder.decode(new Uint8Array(buffer, name >>> 0, size)),
      tic: tic >>> 0, hp, bullets, kills
    };
    e.asyncify_start_unwind(stack);
    return 0;
  }
  const e = new WebAssembly.Instance(module, {env: {boom_frame: present}}).exports;
  e.__wasm_call_ctors?.();
  const data = e.blood_alloc(wad.length, 16) >>> 0;
  const size = 262144;
  const stack = e.blood_alloc(size, 16) >>> 0;
  if (!data || !stack) throw Error('Not enough memory');
  new Uint8Array(e.memory.buffer, data, wad.length).set(wad);
  new Uint32Array(e.memory.buffer, stack, 2).set([stack + 8, stack + size]);
  return {
    // Consume both views before the next call: memory may grow or be reused.
    frame(keys = 0) {
      if (ended) return null;
      pending = null;
      input = keys | 0;
      if (started) e.asyncify_start_rewind(stack);
      started = true;
      const status = e.boom_play(data, wad.length, id, skill);
      if (e.asyncify_get_state() === 1) {
        e.asyncify_stop_unwind();
        if (pending) return pending;
        throw Error('Missing frame');
      }
      ended = true;
      if (status !== 0) throw Error(`Level loading failed (${status})`);
      return null;
    }
  };
}

// Blood renders 0x00RRGGBB. ImageData needs R,G,B,A in memory. Keep the
// destination view across tics, never the source view into growing WASM memory.
export function makeFrameCopy(bytes) {
  if (bytes.length % 4) throw new RangeError('Invalid RGBA buffer');
  const count = bytes.length / 4;
  const little = new Uint8Array(new Uint32Array([1]).buffer)[0] === 1;
  const words = little && bytes.byteOffset % 4 === 0
    ? new Uint32Array(bytes.buffer, bytes.byteOffset, count) : null;
  return pixels => {
    if (pixels.length !== count) throw new RangeError('Invalid pixel count');
    if (words) {
      for (let i=0; i<count; i++) {
        const x = pixels[i];
        words[i] = 0xff000000 | ((x & 255) << 16) | (x & 0xff00) | (x >>> 16);
      }
    } else {
      for (let i=0,j=0; i<count; i++) {
        const x = pixels[i];
        bytes[j++] = x >>> 16; bytes[j++] = (x >>> 8)&255;
        bytes[j++] = x&255; bytes[j++] = 255;
      }
    }
  };
}
