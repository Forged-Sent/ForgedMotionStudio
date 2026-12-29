// Serialized by Playwright. Keep this function self-contained. Request tight
// native planes and only change UV packing. No canvas, scaling or color conversion.
export async function readPlanes({width, height}, movie = document.querySelector('video'), Frame = VideoFrame, signal) {
  signal?.throwIfAborted();
  if (!movie.paused || movie.seeking || movie.readyState < 2) throw Error('Expected a settled paused frame');
  const frame = new Frame(movie);
  const close = () => frame.close();
  signal?.addEventListener('abort', close, {once:true});
  try {
    const {format, timestamp, visibleRect} = frame;
    if (!['NV12', 'I420'].includes(format) || visibleRect.width !== width || visibleRect.height !== height ||
        width % 2 || height % 2) throw Error('Native 4:2:0 decoder planes unavailable');
    const n = width * height;
    const layout = [{offset:0, stride:width}];
    if (format === 'NV12') layout.push({offset:n, stride:width});
    else layout.push({offset:n, stride:width/2}, {offset:n+n/4, stride:width/2});
    const raw = new Uint8Array(n * 3/2);
    const planes = await frame.copyTo(raw, {layout});
    signal?.throwIfAborted();
    if (planes.length !== layout.length || !planes.every(({offset,stride},i) =>
      offset === layout[i].offset && stride === layout[i].stride)) throw Error('Unexpected plane layout');
    if (format === 'NV12') {
      const uv = raw.slice(n);
      for (let i = 0; i < n/4; i++) {
        raw[n+i] = uv[2*i];
        raw[n+n/4+i] = uv[2*i+1];
      }
    }
    const hash = await crypto.subtle.digest('SHA-256', raw);
    signal?.throwIfAborted();
    return {format, timestamp_us:timestamp,
      sha256:Array.from(new Uint8Array(hash), n => n.toString(16).padStart(2,'0')).join('')};
  } finally {
    signal?.removeEventListener('abort', close);
    if (!signal?.aborted) close();
  }
}
