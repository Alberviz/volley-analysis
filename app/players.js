import { $, esc, num, plural } from './util.js';

const PALETTE = ['#5b9bff', '#ff5d52', '#c58cff', '#ff9f43', '#3fd0d4', '#f06bb0'];
const ROLES = ['receptor', 'opuesto', 'central', 'colocador', 'líbero'];
const TOP = ['roja', 'marino', 'azul', 'blanca', 'negra', 'amarilla', 'gris'];
const BOTTOM = ['rojo', 'marino', 'azul', 'blanco', 'negro', 'amarillo', 'gris'];
const SAME = 0.45;
const REACH_RATIO = 1.33;
const CHECK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
const CROSS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M7 7l10 10M17 7L7 17"/></svg>';

const dist = (a, b) => a.torso.reduce((s, v, i) => s + Math.abs(v - b.torso[i]), 0) + 0.6 * a.shorts.reduce((s, v, i) => s + Math.abs(v - b.shorts[i]), 0);
const mean = (xs) => xs[0].map((_, i) => Math.round(xs.reduce((s, x) => s + x[i], 0) / xs.length * 100) / 100);
const slug = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'jugador';

function clothes(f) {
  const top = f.torso.indexOf(Math.max(...f.torso)), bot = f.shorts.indexOf(Math.max(...f.shorts));
  return 'Camiseta ' + TOP[top] + (Math.max(...f.shorts) > 0.15 ? ', pantalón ' + BOTTOM[bot] : '');
}

export function mountPlayers(state, analyzed) {
  const root = $('v-players');
  let frames = null, players = {}, cur = 0, draft = null, built = false, busy = false, analyzeError = null;
  const imgs = [];

  const sameSample = (s, fi, b) => s.fi === fi && Math.abs(s.box[0] - b[0]) < 2 && Math.abs(s.box[1] - b[1]) < 2;

  function sampled(fi, k) {
    const b = frames.frames[fi].people[k].b;
    return Object.entries(players).find(([, p]) => (p.muestras ?? []).some((s) => sameSample(s, fi, b)))?.[0] ?? null;
  }

  function looksLike(fi) {
    const people = frames.frames[fi].people;
    const out = {};
    for (const [id, p] of Object.entries(players)) {
      if (!p.firma || draft?.id === id) continue;
      let best = null;
      people.forEach((q, k) => {
        const d = dist(q, p.firma);
        if (d < SAME && (!best || d < best.d)) best = { k, d };
      });
      if (best && !(best.k in out)) out[best.k] = id;
    }
    return out;
  }

  function crop(fi, b, h) {
    const img = imgs[fi];
    const c = document.createElement('canvas');
    const pad = 0.12 * (b[3] - b[1]);
    const x0 = Math.max(0, b[0] - pad), y0 = Math.max(0, b[1] - pad), x1 = Math.min(img.naturalWidth, b[2] + pad), y1 = Math.min(img.naturalHeight, b[3] + pad);
    c.height = h * devicePixelRatio;
    c.width = Math.round((x1 - x0) / (y1 - y0) * c.height);
    c.style.height = h + 'px';
    const draw = () => c.getContext('2d').drawImage(img, x0, y0, x1 - x0, y1 - y0, 0, 0, c.width, c.height);
    img.complete ? draw() : img.addEventListener('load', draw, { once: true });
    return c;
  }

  function twins(f) {
    return frames.frames.filter((fr) => fr.people.filter((q) => dist(q, f) < SAME).length > 1).length;
  }

  function candidates() {
    const f = { torso: mean(draft.samples.map((s) => s.torso)), shorts: mean(draft.samples.map((s) => s.shorts)) };
    const out = [];
    frames.frames.forEach((fr, fi) => {
      if (draft.samples.some((s) => s.fi === fi) || draft.rejected.some((s) => s.fi === fi)) return;
      let best = null;
      fr.people.forEach((q, k) => {
        const owner = sampled(fi, k);
        if (owner && owner !== draft.id) return;
        const d = dist(q, f);
        if (!best || d < best.d) best = { fi, k, d };
      });
      if (best && best.d < 2 * SAME) out.push(best);
    });
    return out.sort((a, b) => a.d - b.d).slice(0, 3);
  }

  function boxes() {
    const fr = frames.frames[cur];
    const guess = looksLike(cur);
    return fr.people.map((q, k) => {
      const [x0, y0, x1, y1] = q.b;
      const own = sampled(cur, k);
      const inDraft = draft?.samples.some((s) => sameSample(s, cur, q.b));
      const id = inDraft ? draft.id : own ?? guess[k] ?? null;
      const p = inDraft ? draft : id ? players[id] : null;
      const cls = 'pbox' + (inDraft ? ' sel' : own ? ' own' : id ? ' guess' : '');
      const name = p ? (inDraft ? (draft.nombre || 'Nuevo jugador') : p.nombre) : '';
      return '<button class="' + cls + '" data-k="' + k + '" style="left:' + (x0 / fr.w * 100) + '%;top:' + (y0 / fr.h * 100) + '%;width:' + ((x1 - x0) / fr.w * 100) + '%;height:' + ((y1 - y0) / fr.h * 100) + '%' + (p ? ';--c:' + (p.color ?? 'var(--ink)') : '') + '" aria-label="' + (name ? esc(name) : 'Persona ' + (k + 1)) + '">' + (name ? '<span>' + esc(name) + (id && !own && !inDraft ? '?' : '') + '</span>' : '') + '</button>';
    }).join('');
  }

  function paintShot() {
    const fr = frames.frames[cur];
    $('pimg').src = '/api/setup/' + fr.img;
    $('pimg').alt = 'Fotograma ' + (cur + 1) + ' del partido';
    $('pboxes').innerHTML = boxes();
    $('pboxes').querySelectorAll('.pbox').forEach((b) => b.addEventListener('click', () => pick(cur, +b.dataset.k)));
    $('pstrip').querySelectorAll('button').forEach((b, i) => {
      b.setAttribute('aria-current', String(i === cur));
      const ids = new Set(frames.frames[i].people.map((_, k) => sampled(i, k)).filter(Boolean));
      b.querySelector('.marks').innerHTML = [...ids].map((id) => '<i class="dot" style="--c:' + players[id].color + '"></i>').join('');
    });
  }

  function pick(fi, k) {
    const q = frames.frames[fi].people[k];
    const owner = sampled(fi, k);
    if (draft) {
      if (draft.samples.some((s) => sameSample(s, fi, q.b))) return;
      if (owner && owner !== draft.id) return edit(owner);
      draft.samples.push({ fi, box: q.b, t: frames.frames[fi].t, torso: q.torso, shorts: q.shorts });
      return render();
    }
    if (owner) return edit(owner);
    draft = { id: null, nombre: '', rol: '', estatura_m: '', alcance_parado_m: '', color: PALETTE.find((c) => !Object.values(players).some((p) => p.color === c)) ?? PALETTE[0], samples: [{ fi, box: q.b, t: frames.frames[fi].t, torso: q.torso, shorts: q.shorts }], rejected: [] };
    render();
    $('fname')?.focus();
  }

  function edit(id) {
    const p = players[id];
    const samples = (p.muestras ?? []).map((s) => {
      const q = frames.frames[s.fi]?.people.find((x) => sameSample(s, s.fi, x.b));
      return q ? { ...s, torso: q.torso, shorts: q.shorts } : null;
    }).filter(Boolean);
    draft = { id, nombre: p.nombre, rol: p.rol ?? '', estatura_m: p.estatura_m != null ? num(p.estatura_m, 2) : '', alcance_parado_m: p.alcance_parado_m != null ? num(p.alcance_parado_m, 2) : '', color: p.color ?? PALETTE[0], samples, rejected: [], firma: p.firma };
    if (samples.length) cur = samples[0].fi;
    render();
  }

  async function save(next) {
    busy = true;
    render();
    try {
      const r = await fetch('/api/players', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(next) });
      const body = await r.json().catch(() => ({ error: 'El servidor no acepta cambios (versión anterior: reinícialo).' }));
      if (!r.ok) throw new Error(body.error ?? 'Error ' + r.status);
      players = body;
      draft = null;
    } catch (e) {
      draft.error = e.message;
    }
    busy = false;
    render();
  }

  function commit() {
    const nombre = draft.nombre.trim();
    if (!nombre) { draft.error = 'Ponle un nombre.'; return render(); }
    const est = parseFloat(String(draft.estatura_m).replace(',', '.'));
    const alc = parseFloat(String(draft.alcance_parado_m).replace(',', '.'));
    let id = draft.id ?? slug(nombre);
    if (!draft.id) for (let n = 2; players[id]; n++) id = slug(nombre) + '-' + n;
    const firma = draft.samples.length ? { torso: mean(draft.samples.map((s) => s.torso)), shorts: mean(draft.samples.map((s) => s.shorts)) } : draft.firma;
    const p = { nombre, rol: draft.rol || undefined, estatura_m: Number.isFinite(est) ? est : undefined, alcance_parado_m: Number.isFinite(alc) ? alc : undefined, color: draft.color, firma, muestras: draft.samples.map(({ fi, t, box }) => ({ fi, t, box })) };
    save({ ...players, [id]: p });
  }

  async function analyze() {
    busy = true;
    analyzeError = null;
    render();
    try {
      const r = await fetch('/api/analyze', { method: 'POST' });
      const body = await r.json().catch(() => ({ error: 'Este servidor es de una versión anterior: reinícialo con python engine/server.py.' }));
      if (!r.ok) throw new Error(body.error ?? 'Error ' + r.status);
      location.reload();
      return;
    } catch (e) {
      analyzeError = e.message;
    }
    busy = false;
    render();
  }

  function remove() {
    const next = { ...players };
    delete next[draft.id];
    save(next);
  }

  function listPanel() {
    const rows = Object.entries(players).map(([id, p]) => '<li><button data-id="' + esc(id) + '"><i class="dot" style="--c:' + p.color + '"></i><span class="n">' + esc(p.nombre) + '<small>' + esc([p.rol, p.estatura_m ? num(p.estatura_m, 2) + ' m' : ''].filter(Boolean).join(' · ')) + '</small></span><span class="m">' + ((p.muestras ?? []).length ? (p.muestras.length === 1 ? '1 muestra' : p.muestras.length + ' muestras') : 'Sin muestras') + '</span></button></li>').join('');
    return '<div class="ph"><h2>Jugadores</h2></div>' +
      '<p class="lead">' + (rows ? 'Los que sigue el análisis. Pulsa una persona del fotograma para añadir otro.' : 'Pulsa en el fotograma a cada jugador que quieras seguir: la app aprende su ropa y le asigna sus acciones.') + '</p>' +
      (rows ? '<ol class="plrows">' + rows + '</ol>' : '') +
      '<div class="foot">' + (analyzeError ? '<p class="err" role="alert">' + esc(analyzeError) + '</p>' : '') +
      (analyzed && rows ? '<button class="quiet line" id="panalyze"' + (busy ? ' disabled' : '') + '>' + (busy ? 'Recalculando el partido…' : 'Recalcular el partido con estos jugadores') + '</button>' +
        '<p class="note">Se guardan en <code>players.json</code> de la carpeta del partido. Recalcular vuelve a asignar las acciones a cada jugador (unos 25 segundos).</p>'
        : '<p class="note">Se guardan en <code>players.json</code> de la carpeta del partido' + (analyzed ? '.' : ' y se aplican al analizarlo (pasos en <code>docs/03-motor.md</code>).') + '</p>') + '</div>';
  }

  function formPanel() {
    const est = parseFloat(String(draft.estatura_m).replace(',', '.'));
    const guess = Number.isFinite(est) ? num(est * REACH_RATIO, 2) : null;
    const f = draft.samples.length ? { torso: mean(draft.samples.map((s) => s.torso)), shorts: mean(draft.samples.map((s) => s.shorts)) } : draft.firma;
    const tw = f ? twins(f) : 0;
    return '<div class="ph"><h2>' + (draft.id ? esc(players[draft.id].nombre) : 'Nuevo jugador') + '</h2></div>' +
      '<div class="who"><div class="crops" id="crops"></div><p>' + (f ? clothes(f) : 'Sin muestras en estos fotogramas') + '<small>' + (draft.samples.length ? (draft.samples.length === 1 ? '1 muestra' : draft.samples.length + ' muestras') + ' · pulsa más apariciones en otros fotogramas para afinar' : 'Pulsa a ' + esc(draft.nombre || 'este jugador') + ' en el fotograma para añadir una muestra') + '</small></p></div>' +
      (tw ? '<p class="warn" role="note">Hay otra persona con ropa casi igual en ' + plural(tw, 'fotograma', 'fotogramas') + ': el análisis puede confundirlos.</p>' : '') +
      '<form id="pform" novalidate>' +
      '<label class="fld"><span>Nombre</span><input id="fname" autocomplete="off" value="' + esc(draft.nombre) + '"></label>' +
      '<fieldset class="fld"><legend>Rol</legend><div class="chips">' + ROLES.map((r) => '<label><input type="radio" name="rol" value="' + r + '"' + (draft.rol === r ? ' checked' : '') + '><span>' + r + '</span></label>').join('') + '</div></fieldset>' +
      '<div class="two"><label class="fld"><span>Estatura</span><span class="unit"><input id="fest" inputmode="decimal" value="' + esc(draft.estatura_m) + '" placeholder="1,80"><i>m</i></span></label>' +
      '<label class="fld"><span>Alcance de pie</span><span class="unit"><input id="falc" inputmode="decimal" value="' + esc(draft.alcance_parado_m) + '" placeholder="' + (guess ?? '2,39') + '"><i>m</i></span></label></div>' +
      '<p class="note" id="fguess">' + (guess ? 'Sin alcance se estima ' + guess + ' m (1,33 × estatura); el salto saldrá aproximado.' : 'El alcance de pie sirve para medir el salto.') + '</p>' +
      '<fieldset class="fld"><legend>Color en la app</legend><div class="sw">' + PALETTE.map((c) => '<label><input type="radio" name="color" value="' + c + '"' + (draft.color === c ? ' checked' : '') + ' aria-label="' + c + '"><i style="--c:' + c + '"></i></label>').join('') + '</div></fieldset>' +
      '<div class="cands" id="cands" hidden><h4>¿Es también esta persona?</h4><div class="clist" id="clist"></div></div>' +
      (draft.error ? '<p class="err" role="alert">' + esc(draft.error) + '</p>' : '') +
      '<div class="acts">' + (draft.id ? '<button type="button" class="quiet danger" id="fdel">Quitar</button>' : '') + '<button type="button" class="quiet" id="fcancel">Cancelar</button><button class="primary" id="fsave"' + (busy ? ' disabled' : '') + '>' + (busy ? 'Guardando…' : 'Guardar') + '</button></div>' +
      '</form>';
  }

  function bindForm() {
    const form = $('pform');
    const sync = () => {
      draft.nombre = $('fname').value;
      draft.estatura_m = $('fest').value;
      draft.alcance_parado_m = $('falc').value;
      draft.rol = form.querySelector('[name=rol]:checked')?.value ?? '';
      draft.color = form.querySelector('[name=color]:checked')?.value ?? draft.color;
    };
    form.addEventListener('input', (e) => {
      sync();
      if (e.target.name === 'color') paintShot();
      if (e.target.id === 'fest') {
        const est = parseFloat(draft.estatura_m.replace(',', '.'));
        const guess = Number.isFinite(est) ? num(est * REACH_RATIO, 2) : null;
        $('falc').placeholder = guess ?? '2,39';
        $('fguess').textContent = guess ? 'Sin alcance se estima ' + guess + ' m (1,33 × estatura); el salto saldrá aproximado.' : 'El alcance de pie sirve para medir el salto.';
      }
    });
    form.addEventListener('submit', (e) => { e.preventDefault(); sync(); commit(); });
    $('fcancel').addEventListener('click', () => { draft = null; render(); });
    $('fdel')?.addEventListener('click', remove);
    const crops = $('crops');
    draft.samples.forEach((s, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.title = 'Quitar esta muestra';
      b.append(crop(s.fi, s.box, 96));
      b.addEventListener('click', () => { draft.samples.splice(i, 1); render(); });
      crops.append(b);
    });
    const cs = draft.samples.length ? candidates() : [];
    if (cs.length) {
      $('cands').hidden = false;
      for (const c of cs) {
        const q = frames.frames[c.fi].people[c.k];
        const el = document.createElement('div');
        el.className = 'cand';
        el.append(crop(c.fi, q.b, 72));
        el.insertAdjacentHTML('beforeend', '<div><button type="button" class="ib yes" title="Sí, es él">' + CHECK + '</button><button type="button" class="ib no" title="No">' + CROSS + '</button></div>');
        el.querySelector('.yes').addEventListener('click', () => { draft.samples.push({ fi: c.fi, box: q.b, t: frames.frames[c.fi].t, torso: q.torso, shorts: q.shorts }); render(); });
        el.querySelector('.no').addEventListener('click', () => { draft.rejected.push({ fi: c.fi }); render(); });
        $('clist').append(el);
      }
    }
  }

  function render() {
    if (!frames) return;
    const aside = $('ppanel');
    const keep = document.activeElement?.id;
    const pos = keep && document.activeElement.selectionStart;
    aside.innerHTML = draft ? formPanel() : listPanel();
    if (draft) {
      bindForm();
      if (keep && $(keep)) { $(keep).focus(); if (pos != null) $(keep).setSelectionRange(pos, pos); }
    } else {
      aside.querySelectorAll('.plrows button').forEach((b) => b.addEventListener('click', () => edit(b.dataset.id)));
      $('panalyze')?.addEventListener('click', analyze);
    }
    paintShot();
  }

  function stage() {
    root.innerHTML = '<div class="pv"><div class="pcol"><div class="shot"><img id="pimg" src="/api/setup/' + frames.frames[cur].img + '" alt="Fotograma ' + (cur + 1) + ' del partido"><div id="pboxes"></div></div><div class="pstrip" id="pstrip">' +
      frames.frames.map((f, i) => '<button aria-label="Fotograma ' + (i + 1) + '"><img src="/api/setup/' + f.img + '" alt="" loading="lazy"><span class="marks"></span></button>').join('') +
      '</div></div><aside id="ppanel" aria-live="polite"></aside></div>';
    frames.frames.forEach((f, i) => { const im = new Image(); im.src = '/api/setup/' + f.img; imgs[i] = im; });
    $('pstrip').querySelectorAll('button').forEach((b, i) => b.addEventListener('click', () => { cur = i; paintShot(); }));
    render();
  }

  function empty(msg, error) {
    root.innerHTML = '<div class="pempty"><h2>Elige a tus jugadores</h2><p>La app saca 12 fotogramas del partido y busca a las personas en ellos; tú pulsas en cada jugador que quieras seguir. Tarda unos segundos con la GPU.</p>' +
      (error ? '<p class="err" role="alert">' + esc(error) + '</p>' : '') +
      '<button class="primary" id="pgo"' + (busy ? ' disabled' : '') + '>' + (busy ? 'Buscando personas…' : msg) + '</button></div>';
    $('pgo').addEventListener('click', prepare);
  }

  async function prepare() {
    busy = true;
    empty();
    try {
      const r = await fetch('/api/setup', { method: 'POST' });
      const body = await r.json().catch(() => null);
      if (!r.ok || !body?.frames) throw new Error(body?.error ?? (r.status === 501 || r.status === 404 ? 'Este servidor es de una versión anterior: reinícialo con python engine/server.py.' : 'No se pudieron preparar los fotogramas.'));
      frames = body;
      busy = false;
      stage();
    } catch (e) {
      busy = false;
      empty('Volver a intentarlo', e.message);
    }
  }

  async function load() {
    built = true;
    const [f, p] = await Promise.all([fetch('/api/setup'), fetch('/api/players')]);
    players = p.ok ? await p.json().catch(() => ({})) : {};
    if (f.ok) { frames = await f.json(); stage(); } else empty('Preparar fotogramas');
  }

  document.addEventListener('keydown', (e) => {
    if (root.hidden || !frames || e.target.closest('input,textarea')) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { cur = (cur + (e.key === 'ArrowRight' ? 1 : frames.frames.length - 1)) % frames.frames.length; paintShot(); e.preventDefault(); }
    if (e.key === 'Escape' && draft) { draft = null; render(); }
  });

  return { show() { if (!built) load(); } };
}
