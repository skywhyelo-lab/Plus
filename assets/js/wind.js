'use strict';
// Ветер на холме. Качает травинки на готовой картинке: корни стоят, верхушки ходят, по склону бегут порывы.
// Нет WebGL, включено «меньше движения» или страница открыта с диска — остаётся обычная картинка.
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || location.protocol === 'file:') return;
  const root = document.documentElement;
  const MAP = 'assets/images/hill-wind.webp';
  const LIGHT = { standard: '.h-day', game: '.h-eve', max: '.h-sun' };
  const FADE = 1000, FRAME = 1000 / 62;

  const VERT = 'attribute vec2 p; varying vec2 v; void main() { v = vec2(p.x * .5 + .5, .5 - p.y * .5); gl_Position = vec4(p, 0., 1.); }';
  const FRAG = `
precision highp float;
varying vec2 v;
uniform sampler2D a, b, m;
uniform vec4 box;    // какая часть картинки видна: сдвиг и размер
uniform float mixAB, t, aspect;
float hash(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1., 0.)), f.x), mix(hash(i + vec2(0., 1.)), hash(i + vec2(1., 1.)), f.x), f.y);
}
void main() {
  vec2 uv = box.xy + v * box.zw;
  vec2 k = texture2D(m, uv).rg;
  float d = exp(mix(.6931, 4.9416, k.r));                   // расстояние до травы, м
  vec2 w = vec2((uv.x - .5) * 1.385 * d, d);                // место на земле, м
  // волны по склону: узкие поперёк ветра, длинные вдоль холма
  float gust = noise(w * vec2(.17, .045) + vec2(-t * .95, t * .05)) * .68 + noise(w * vec2(.46, .14) + vec2(-t * 2.1, 0.)) * .32;
  gust = smoothstep(.36, .74, gust);
  float far = smoothstep(6., 24., d);
  // вдали травинки меньше пикселя, поэтому там качаем кочками
  float ph = noise(uv * vec2(90., 70. / aspect * 1.6)) * 6.283;
  float sway = sin(t * 2.1 + ph) * .55 + sin(t * 3.4 + ph * 1.7) * .3;
  float bend = (gust * 1.5 + sway * (.4 + gust * .8)) * .028; // отклонение верхушки, м
  float px = bend * mix(k.g, .6 + k.g * .4, far) * .722 / min(d, 15.);  // то же в долях ширины картинки
  vec2 s = uv - vec2(px, -px * .28 * aspect);
  vec4 c = mix(texture2D(a, s), texture2D(b, s), mixAB);
  c.rgb *= 1. + (gust - .42) * .26 * smoothstep(3., 14., d) + sway * (.04 + far * .05) * k.g; // порыв светлит склон
  gl_FragColor = c;
}`;

  function start(hill) {
    const cv = document.createElement('canvas');
    const gl = cv.getContext('webgl', { alpha: true, antialias: false, depth: false, powerPreference: 'low-power' });
    if (!gl) return;
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); gl.attachShader(pr, s); };
    const pr = gl.createProgram();
    sh(gl.VERTEX_SHADER, VERT); sh(gl.FRAGMENT_SHADER, FRAG);
    gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return;
    gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.bindAttribLocation(pr, 0, 'p'); gl.linkProgram(pr); gl.useProgram(pr);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const U = n => gl.getUniformLocation(pr, n);
    const u = { box: U('box'), mixAB: U('mixAB'), t: U('t'), aspect: U('aspect') };
    gl.uniform1i(U('a'), 0); gl.uniform1i(U('b'), 1); gl.uniform1i(U('m'), 2);

    // картинку сразу приводим к размеру экрана: меньше памяти и ровнее края травинок
    const k0 = Math.min(devicePixelRatio || 1, 1.5), r0 = hill.getBoundingClientRect();
    const MAXW = Math.min(2880, gl.getParameter(gl.MAX_TEXTURE_SIZE), Math.round(Math.max(screen.width, innerWidth, r0.height * 1.9) * k0));
    const tex = (img, premul) => {
      const w = Math.min(img.naturalWidth, MAXW), h = Math.round(img.naturalHeight * w / img.naturalWidth);
      const id = gl.createTexture();
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, id);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, premul);
      let src = img;
      if (w !== img.naturalWidth) { src = document.createElement('canvas'); src.width = w; src.height = h; src.getContext('2d').drawImage(img, 0, 0, w, h); }
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
      for (const p of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, p, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      return id;
    };
    const bind = (unit, id) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, id); };

    const ready = {}, ratio = { v: 1 };
    const get = async mode => {
      if (ready[mode]) return ready[mode];
      const img = hill.querySelector(LIGHT[mode]);
      if (!img.currentSrc && !img.src) return null;
      await img.decode();
      ratio.v = img.naturalWidth / img.naturalHeight;
      return (ready[mode] = tex(img, true));
    };

    let from = null, to = null, t0 = 0, seen = false, last = 0, raf = 0, dead = false;
    const size = () => {
      const r = hill.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 1.5), w = Math.round(r.width * k), h = Math.round(r.height * k);
      if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; gl.viewport(0, 0, w, h); }
      // то же, что object-fit: cover и object-position: 62% 0
      const box = r.width / r.height, sx = Math.min(1, box / ratio.v), sy = Math.min(1, ratio.v / box);
      gl.uniform4f(u.box, (1 - sx) * .62, 0, sx, sy);
      gl.uniform1f(u.aspect, ratio.v);
    };
    const draw = now => {
      raf = requestAnimationFrame(draw);
      if (now - last < FRAME - 1) return;
      last = now;
      const k = Math.min(1, (now - t0) / FADE);
      gl.uniform1f(u.mixAB, k * k * (3 - 2 * k));
      gl.uniform1f(u.t, now / 1000 % 3600);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const run = () => {
      const on = seen && !document.hidden && to && !dead;
      if (on && !raf) raf = requestAnimationFrame(draw);
      if (!on && raf) { cancelAnimationFrame(raf); raf = 0; }
    };
    const show = async mode => {
      const id = await get(mode).catch(() => null);
      if (!id || id === to || root.dataset.mode !== mode) return;
      from = to || id; to = id; t0 = performance.now();
      bind(0, from); bind(1, to);
      size(); run();
      if (!cv.isConnected) { hill.append(cv); requestAnimationFrame(() => requestAnimationFrame(() => hill.classList.add('live'))); }
    };
    const map = new Image();
    map.src = MAP;
    map.decode().then(() => {
      bind(2, tex(map, false));
      show(root.dataset.mode);
      new MutationObserver(() => show(root.dataset.mode)).observe(root, { attributes: true, attributeFilter: ['data-mode'] });
      hill.addEventListener('hill-ready', () => show(root.dataset.mode));
      new IntersectionObserver(es => { seen = es[es.length - 1].isIntersecting; run(); }).observe(hill);
      new ResizeObserver(size).observe(hill);
      document.addEventListener('visibilitychange', run);
    }).catch(() => {});
    cv.addEventListener('webglcontextlost', () => { dead = true; run(); cv.remove(); hill.classList.remove('live'); });
  }
  const boot = () => document.querySelectorAll('.hill').forEach(start);
  if (document.readyState === 'complete') boot(); else addEventListener('load', boot);
})();
