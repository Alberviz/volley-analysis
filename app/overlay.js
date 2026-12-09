import { num } from './util.js';

const TAIL = 0.9, FADE = 0.35, HOLD = 2.2, POP = 0.18, HZ = 30;
const BALL = '255,216,74';
const KEY = 'va.overlay';

function label(e, model) {
  const pl = e.player ? model.byPlayer[e.player] : null;
  const name = e.type === 'block' ? 'Bloqueo' : 'Remate';
  const head = (pl ? name + ' · ' + pl.nombre : e.team === 'them' ? name + ' rival' : name).toUpperCase();
  const parts = [];
  if (e.hit) parts.push('contacto ' + num(e.hit.h, 2) + ' m' + (e.hit.kmh ? ' · ≈' + e.hit.kmh + ' km/h' : ''));
  else if (e.reach != null) parts.push('manos ' + num(e.reach, 2) + ' m');
  if (e.jump != null) parts.push('salto ' + Math.round(e.jump * 100) + ' cm');
  return { head, value: parts.join(' · '), color: pl ? pl.color : e.team === 'them' ? '#a3adbb' : '#e9edf3' };
}

export function mountOverlay(vid, host, model) {
  const cv = document.createElement('canvas');
  cv.className = 'ov';
  cv.setAttribute('aria-hidden', 'true');
  host.insertBefore(cv, vid.nextSibling);
  const ctx = cv.getContext('2d');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let on = localStorage.getItem(KEY) !== '0';

  const paths = model.points.flatMap((p) => (p.ball ?? []).map(([t0, xy]) => ({ t0, t1: t0 + (xy.length / 2 - 1) / HZ, xy })));
  const shots = model.points.flatMap((p) => p.events.filter((e) => e.hit?.out).map((e) => ({ t0: e.hit.t, t1: e.hit.out.at(-1)[0], pts: [[e.hit.t, e.hit.x, e.hit.y], ...e.hit.out] })));
  const marks = model.points.flatMap((p) => p.events.filter((e) => e.hit || (e.player && e.reach != null)).map((e) => {
    const at = e.hit ? { t: e.hit.t, x: e.hit.x, y: e.hit.y, ring: true } : { t: e.t, x: (e.box[0] + e.box[2]) / 2, y: e.box[1], ring: false };
    return { ...at, ...label(e, model) };
  }));

  function fit() {
    const r = host.getBoundingClientRect(), dpr = devicePixelRatio || 1;
    const W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    const vw = vid.videoWidth || 1920, vh = vid.videoHeight || 1080;
    const k = Math.min(W / vw, H / vh);
    return { k, ox: (W - vw * k) / 2, oy: (H - vh * k) / 2, s: Math.min(Math.max(vw * k / dpr / 1100, 0.8), 1.35) * dpr, W, H };
  }

  function trail(g, p, t) {
    const end = Math.min(t, p.t1), start = Math.max(p.t0, end - TAIL);
    const a = Math.max(0, Math.floor((start - p.t0) * HZ)), b = Math.min(p.xy.length / 2 - 1, Math.floor((end - p.t0) * HZ));
    if (b - a < 1) return;
    const fade = t > p.t1 ? 1 - (t - p.t1) / FADE : 1;
    ctx.lineCap = 'round';
    ctx.lineWidth = 3.2 * g.s;
    for (let i = a; i < b; i++) {
      const u = (i - a + 1) / (b - a);
      ctx.strokeStyle = 'rgba(' + BALL + ',' + (fade * (0.12 + 0.88 * u * u)).toFixed(3) + ')';
      ctx.beginPath();
      ctx.moveTo(g.ox + p.xy[2 * i] * g.k, g.oy + p.xy[2 * i + 1] * g.k);
      ctx.lineTo(g.ox + p.xy[2 * i + 2] * g.k, g.oy + p.xy[2 * i + 3] * g.k);
      ctx.stroke();
    }
  }

  function shot(g, p, t) {
    const vis = p.pts.filter(([pt]) => pt <= t && pt >= t - TAIL);
    if (vis.length < 2) return;
    const fade = t > p.t1 ? 1 - (t - p.t1) / FADE : 1;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.lineWidth = 3.2 * g.s;
    ctx.strokeStyle = 'rgba(' + BALL + ',' + fade.toFixed(3) + ')';
    ctx.beginPath();
    vis.forEach(([, x, y], i) => (i ? ctx.lineTo : ctx.moveTo).call(ctx, g.ox + x * g.k, g.oy + y * g.k));
    ctx.stroke();
  }

  function chip(g, m, alpha, placed) {
    const s = g.s, pad = 9 * s;
    ctx.font = '600 ' + 11 * s + 'px "Barlow Condensed"';
    ctx.letterSpacing = 0.8 * s + 'px';
    const wh = ctx.measureText(m.head).width;
    ctx.letterSpacing = '0px';
    ctx.font = '700 ' + 19 * s + 'px "Barlow Condensed"';
    const wv = m.value ? ctx.measureText(m.value).width : 0;
    const w = Math.max(wh, wv) + 2 * pad, h = (m.value ? 46 : 26) * s;
    const mx = g.ox + m.x * g.k, my = g.oy + m.y * g.k;
    let x = mx + 18 * s, y = my - h - 14 * s;
    if (x + w > g.W - 8 * s) x = mx - 18 * s - w;
    if (y < 8 * s) y = my + 18 * s;
    for (const r of placed) if (x < r.x + r.w && r.x < x + w && y < r.y + r.h + 6 * s && r.y < y + h + 6 * s) y = r.y + r.h + 6 * s;
    y = Math.min(y, g.H - h - 8 * s);
    placed.push({ x, y, w, h });
    ctx.globalAlpha = alpha;
    ctx.fillStyle = 'rgba(11,14,19,.84)';
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 8 * s);
    ctx.fill();
    ctx.fillStyle = m.color;
    ctx.fillRect(x, y + 8 * s, 2.5 * s, h - 16 * s);
    ctx.textBaseline = 'top';
    ctx.font = '600 ' + 11 * s + 'px "Barlow Condensed"';
    ctx.letterSpacing = 0.8 * s + 'px';
    ctx.fillText(m.head, x + pad, y + 7 * s);
    ctx.letterSpacing = '0px';
    if (m.value) {
      ctx.fillStyle = '#e9edf3';
      ctx.font = '700 ' + 19 * s + 'px "Barlow Condensed"';
      ctx.fillText(m.value, x + pad, y + 21 * s);
    }
    ctx.globalAlpha = 1;
  }

  function ring(g, m, age, alpha) {
    const pop = reduce.matches ? 1 : Math.min(1, age / POP);
    const r = (11 + 9 * (1 - pop) * (1 - pop)) * g.s;
    const x = g.ox + m.x * g.k, y = g.oy + m.y * g.k;
    ctx.globalAlpha = alpha * (0.4 + 0.6 * pop);
    ctx.strokeStyle = '#e9edf3';
    ctx.lineWidth = 2.4 * g.s;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = '#e9edf3';
    ctx.beginPath();
    ctx.arc(x, y, 3.2 * g.s, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
  }

  function draw(t) {
    const g = fit();
    ctx.clearRect(0, 0, g.W, g.H);
    if (!on) return;
    for (const p of paths) if (t >= p.t0 && t <= p.t1 + FADE) trail(g, p, t);
    for (const p of shots) if (t >= p.t0 && t <= p.t1 + FADE) shot(g, p, t);
    const placed = [];
    for (const m of marks) {
      const age = t - m.t;
      if (age < 0 || age > HOLD) continue;
      const alpha = Math.min(1, (HOLD - age) / 0.4);
      if (m.ring) ring(g, m, age, alpha);
      chip(g, m, alpha * (reduce.matches ? 1 : Math.min(1, age / POP)), placed);
    }
  }

  return {
    draw,
    get on() { return on; },
    set(v) { on = v; localStorage.setItem(KEY, v ? '1' : '0'); draw(vid.currentTime); },
    empty: !paths.length && !marks.length && !shots.length,
  };
}
