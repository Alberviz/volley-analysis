import { $, $$, esc, num, clock, press, actionName, ACTION, plural, listJoin } from './util.js';
import { buildModes } from './model.js';
import { mountOverlay } from './overlay.js';

const CHECK = '<svg class="chk" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
const CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 6l6 6-6 6"/></svg>';
const TOGETHER_S = 1.0;
const DL_ICON = '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/></svg><svg class="spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 4a8 8 0 1 1-8 8"/></svg>';
const PLAY = 'M8 5v14l11-7z', PAUSE = 'M7 5h3.5v14H7zM13.5 5H17v14h-3.5z';

export function mountVideo(model, state) {
  const vid = $('vid'), bars = $('bars'), head = $('head'), tl = $('tl'), tip = $('tip');
  const modes = buildModes(model);
  const P = model.points;
  let mode = modes.find((m) => m.id === state.mode) ?? modes[1];
  const overlay = mountOverlay(vid, $('player'), model);
  const startId = state.point;
  let cur = 0, extra = null, active = null, duration = 0, raf = 0, skipTimer = 0, barEls = [];

  const segOf = (i) => mode.segs?.findIndex((s) => s.i === i) ?? -1;
  const pointAt = (t) => {
    let k = -1;
    for (const p of P) { if (p.t0 <= t + 0.05) k = p.i; else break; }
    return k;
  };

  function seek(t) {
    $('player').classList.add('cut');
    vid.currentTime = t;
  }
  vid.addEventListener('seeked', () => $('player').classList.remove('cut'));

  function toast(html, ms) {
    const s = $('skip');
    s.innerHTML = html;
    s.classList.add('show');
    clearTimeout(skipTimer);
    skipTimer = setTimeout(() => s.classList.remove('show'), ms);
  }

  function flash(p) {
    toast('<span>Punto ' + p.id + '</span>' + p.home + '–' + p.away, 1400);
  }

  let exporting = false;
  $('dl').innerHTML = DL_ICON;
  function paintDl() {
    const b = $('dl');
    b.disabled = !mode.segs || exporting;
    b.classList.toggle('busy', exporting);
    b.setAttribute('aria-busy', String(exporting));
    b.title = exporting ? 'Preparando el vídeo…' : mode.segs ? 'Descargar «' + mode.label + '» como vídeo' : 'Elige un montaje para descargarlo';
    const pb = $('pdl');
    if (pb) {
      pb.disabled = exporting;
      pb.classList.toggle('busy', exporting);
      pb.title = exporting ? 'Preparando el vídeo…' : 'Descargar este punto como vídeo';
    }
  }

  function exportMode() {
    if (mode.segs) exportSegs(mode.label, mode.segs.map((s) => [s.a, s.b]));
  }

  async function exportSegs(label, segs) {
    if (exporting) return;
    exporting = true;
    paintDl();
    toast('<span>Preparando el vídeo</span>' + esc(label) + ' · ' + clock(segs.reduce((a, [x, y]) => a + y - x, 0)), 4000);
    try {
      const name = label.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) || 'montaje';
      const r = await fetch('/api/export', { method: 'POST', body: JSON.stringify({ name, segs }) });
      const body = await r.json().catch(() => ({ error: 'Este servidor es de una versión anterior: reinícialo con python engine/server.py.' }));
      if (!r.ok) throw new Error(body.error ?? 'Error ' + r.status);
      const a = document.createElement('a');
      a.href = body.url;
      a.download = name + '.mp4';
      a.click();
      toast('<span>Listo</span>' + esc(label), 2400);
    } catch (e) {
      toast('<span>No se pudo preparar el vídeo</span>' + esc(e.message), 6000);
    }
    exporting = false;
    paintDl();
  }
  $('dl').addEventListener('click', exportMode);

  function jumpTo(k) {
    const s = mode.segs[k];
    if (!s) return;
    cur = k; extra = null;
    seek(s.a);
    flash(P[s.i]);
  }

  function goPoint(i) {
    const p = P[i];
    if (!mode.segs) { seek(p.t0); return; }
    const k = segOf(i);
    if (k >= 0) return jumpTo(k);
    extra = { a: p.t0, b: p.t1 };
    seek(p.t0);
    flash(p);
  }

  function step(dir) {
    const t = vid.currentTime;
    if (!mode.segs) {
      const a = pointAt(t);
      const i = dir > 0 ? P.findIndex((p) => p.t0 > t + 0.5) : (a >= 0 && t - P[a].t0 > 2 ? a : a - 1);
      if (i >= 0 && P[i]) goPoint(i);
      return;
    }
    const k = extra ? (dir > 0 ? mode.segs.findIndex((s) => s.a > t) : mode.segs.findLastIndex((s) => s.b < t)) : cur + dir;
    if (k >= 0 && k < mode.segs.length) jumpTo(k);
  }

  function setMode(id, { follow = true } = {}) {
    mode = modes.find((m) => m.id === id) ?? mode;
    state.mode = mode.id;
    $('modeLab').textContent = mode.label;
    $('modeN').textContent = mode.segs ? plural(mode.segs.length, 'punto', 'puntos') : clock(duration);
    $$('#modeMenu [data-mode]').forEach((b) => b.setAttribute('aria-checked', String(b.dataset.mode === mode.id)));
    tl.classList.toggle('raw', !mode.segs);
    barEls.forEach((el, i) => el.classList.toggle('out', !!mode.segs && !mode.has.has(i)));
    layout();
    extra = null;
    if (follow && mode.segs) {
      const t = vid.currentTime;
      const inside = mode.segs.findIndex((s) => t >= s.a - 0.05 && t < s.b);
      if (inside >= 0) cur = inside;
      else if (mode.segs.length) jumpTo(Math.max(0, mode.segs.findIndex((s) => s.a > t)));
    }
    state.save();
    paintDl();
    paint();
  }

  function buildMenu() {
    let html = '', group = '';
    for (const m of modes) {
      if (m.group !== group) { html += (group ? '<hr>' : '') + '<h4>' + m.group + '</h4>'; group = m.group; }
      const n = m.segs ? m.segs.length : null;
      const empty = n === 0;
      html += '<button role="menuitemradio" data-mode="' + m.id + '" aria-checked="false"' + (empty ? ' disabled' : '') + '>' + CHECK +
        '<span class="lab">' + (m.color ? '<span style="display:flex;align-items:center;gap:8px"><i class="dot" style="--c:' + m.color + '"></i>' + esc(m.label) + '</span>' : esc(m.label)) +
        (empty ? '<small>Ninguno detectado todavía</small>' : m.hint ? '<small>' + esc(m.hint) + '</small>' : '') + '</span>' +
        '<span class="n">' + (n === null ? '<span data-dur></span>' : empty ? '—' : n + ' · ' + clock(m.total)) + '</span></button>';
    }
    const menu = $('modeMenu');
    menu.innerHTML = html;
    menu.addEventListener('click', (e) => {
      const b = e.target.closest('[data-mode]');
      if (!b || b.disabled) return;
      setMode(b.dataset.mode);
      menu.hidePopover();
    });
    menu.addEventListener('beforetoggle', (e) => {
      const open = e.newState === 'open';
      $('modeBtn').setAttribute('aria-expanded', String(open));
      if (!open) return;
      const r = $('modeBtn').getBoundingClientRect();
      menu.style.left = r.left + 'px';
      menu.style.bottom = (innerHeight - r.top + 8) + 'px';
    });
    menu.addEventListener('toggle', (e) => { if (e.newState === 'open') menu.querySelector('[aria-checked=true]')?.focus(); });
    menu.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
      e.preventDefault();
      const items = $$('[data-mode]:not(:disabled)', menu);
      const k = items.indexOf(document.activeElement);
      items[(k + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length].focus();
    });
  }

  function buildBars() {
    bars.querySelectorAll('.pt').forEach((n) => n.remove());
    barEls = P.map((p) => {
      const b = document.createElement('button');
      b.className = 'pt' + (p.won ? ' w' : '') + (p.hl ? ' hl' : '');
      b.setAttribute('aria-label', 'Punto ' + p.id + ', ' + p.home + '–' + p.away);
      b.innerHTML = '<span class="prog"></span>' + (p.touchers.length ? '<span class="dots">' + p.touchers.map((id) => '<i style="--c:' + model.byPlayer[id].color + '"></i>').join('') + '</span>' : '');
      b.addEventListener('click', (e) => { e.stopPropagation(); goPoint(p.i); });
      b.addEventListener('mouseenter', () => {
        const who = p.touchers.map((id) => model.byPlayer[id].nombre);
        tip.innerHTML = '<b>Punto ' + p.id + ' · ' + p.home + '–' + p.away + '</b>' + (p.won ? 'Ganado' : 'Perdido') + (p.serving ? (p.serving === 'us' ? ' sacando' : ' recibiendo') : '') + (who.length ? ' · ' + esc(listJoin(who)) : '') + (p.hl ? ' · highlight' : '');
        const bb = b.getBoundingClientRect(), tb = tl.getBoundingClientRect();
        tip.style.left = Math.min(Math.max(bb.left - tb.left + bb.width / 2, 110), tb.width - 110) + 'px';
        tip.classList.add('show');
      });
      b.addEventListener('mouseleave', () => tip.classList.remove('show'));
      bars.appendChild(b);
      return b;
    });
    bars.addEventListener('click', (e) => {
      if (mode.segs || !duration) return;
      const r = bars.getBoundingClientRect();
      seek((e.clientX - r.left) / r.width * duration);
    });
  }

  function layout() {
    const foot = $('tlfoot');
    if (!mode.segs && duration) {
      P.forEach((p, i) => {
        barEls[i].style.left = (p.t0 / duration * 100) + '%';
        barEls[i].style.width = 'max(3px, ' + ((p.t1 - p.t0) / duration * 100) + '%)';
      });
    } else {
      const GAP = 1.6;
      let slot = 0;
      const pos = P.map((p, i) => { if (i && p.set !== P[i - 1].set) slot += GAP; return slot++; });
      const unit = 100 / slot;
      P.forEach((p, i) => {
        barEls[i].style.left = (pos[i] * unit) + '%';
        barEls[i].style.width = 'calc(' + unit + '% - 3px)';
      });
      foot._setPos = pos.map((x) => x * unit);
    }
    let h = '';
    const firstOfSet = model.sets.map((s) => P.findIndex((p) => p.set === s));
    const setPos = foot._setPos ?? [];
    firstOfSet.forEach((i, k) => { h += '<span class="setl" style="left:' + (setPos[i] ?? 0) + '%">SET ' + model.sets[k] + '</span>'; });
    if (duration) {
      const stepS = duration > 3600 ? 900 : 300;
      for (let t = 0; t <= duration - stepS / 3; t += stepS) h += '<span class="tick" style="left:' + (t / duration * 100) + '%">' + clock(t) + '</span>';
    }
    foot.innerHTML = h;
  }

  function legend() {
    $('legend').innerHTML = '<span><i class="sw" style="--c:#2b5546"></i>Ganado</span><span><i class="sw" style="--c:var(--lose)"></i>Perdido</span><span><i class="cap"></i>Highlight</span>' +
      model.players.map((p) => '<span><i class="dot" style="--c:' + p.color + ';width:6px;height:6px"></i>Toca ' + esc(p.nombre) + '</span>').join('');
  }

  function who(e) {
    if (e.player) return { label: model.byPlayer[e.player].nombre, color: model.byPlayer[e.player].color };
    if (e.team === 'them') return { label: 'Rival', color: 'var(--line-2)', them: true };
    return { label: '', color: 'var(--ink-3)' };
  }

  function rallyRows(events) {
    const rows = [];
    events.forEach((e, k) => {
      const last = rows.at(-1);
      if (e.team === 'them' && last?.them) last.ks.push(k);
      else if (e.team !== 'them' && !e.player && last?.anon === e.type && e.t - events[last.ks.at(-1)].t <= TOGETHER_S) last.ks.push(k);
      else if (e.team !== 'them' && !e.player) rows.push({ ks: [k], anon: e.type, them: false, turn: !last || last.them });
      else rows.push({ ks: [k], them: e.team === 'them', turn: !last || last.them !== (e.team === 'them') });
    });
    return rows;
  }

  function runs(types) {
    const out = [];
    for (const t of types) {
      if (out.at(-1)?.t === t) out.at(-1).n++;
      else out.push({ t, n: 1 });
    }
    return listJoin(out.map(({ t, n }) => n > 1 ? n + ' ' + (ACTION[t]?.many ?? t) : actionName(t).toLowerCase()));
  }

  function story(p) {
    const names = model.players.map((x) => x.nombre);
    if (!p.ours.length) return '<p class="story empty">' + (names.length === 0 ? 'Sin jugadores seguidos: elígelos en la vista Jugadores.' : names.length === 1 ? esc(names[0]) + ' no aparece en las acciones detectadas de este punto.' : 'Ni ' + esc(names.join(' ni ')) + ' aparecen en las acciones detectadas de este punto.') + '</p>';
    const parts = p.touchers.map((id) => {
      const pl = model.byPlayer[id];
      const by = {};
      p.ours.filter((e) => e.player === id).forEach((e) => { by[e.type] = (by[e.type] || 0) + 1; });
      const verbs = Object.entries(by).map(([t, n]) => (ACTION[t]?.verb ?? t) + (n > 1 ? ' ' + n + ' veces' : ''));
      return '<b style="--c:' + pl.color + '">' + esc(pl.nombre) + '</b> ' + listJoin(verbs);
    });
    let s = parts.join('. ') + '.';
    if (p.highlight?.level >= 3) s += ' Último ataque suyo y punto vuestro.';
    return '<p class="story">' + s + '</p>';
  }

  function panel(i) {
    const aside = $('panel');
    if (i < 0) {
      aside.innerHTML = '<div class="ph"><h2>Antes del partido</h2></div><p class="story empty">El primer punto empieza en ' + clock(P[0]?.t0) + '. Pulsa → para ir a él.</p>';
      return;
    }
    const p = P[i];
    const measured = p.ours.filter((e) => e.reach != null);
    const hits = p.events.filter((e) => e.hit);
    const best = measured.reduce((a, e) => (!a || e.reach > a.reach ? e : a), null);
    const openKey = state.acc ?? 'seq';
    const acc = (key, title, peek, body) => '<details name="acc" data-k="' + key + '"' + (openKey === key ? ' open' : '') + '><summary>' + title + '<span class="peek">' + peek + '</span>' + CHEV + '</summary><div class="body">' + body + '</div></details>';
    const seq = p.events.length
      ? '<ol class="seq">' + rallyRows(p.events).map((r) => {
        const e = p.events[r.ks[0]];
        const cls = (r.them ? 'them' : '') + (r.turn ? ' turn' : '');
        const t = '<span class="m">+' + num(e.t - p.t0, 1) + ' s</span>';
        if (r.them) return '<li data-k="' + r.ks.join(' ') + '" class="' + cls + '"><span class="n"><small>Rival</small>' + runs(r.ks.map((k) => p.events[k].type)) + '</span>' + t + '</li>';
        const w = who(e);
        if (r.ks.length > 1) return '<li data-k="' + r.ks.join(' ') + '" class="' + cls + '" title="Saltan a la vez; el análisis no distingue quién toca el balón"><span class="n"><i class="dot" style="--c:' + w.color + '"></i>' + r.ks.length + ' ' + (ACTION[e.type]?.many ?? e.type) + '<small>a la vez</small></span>' + t + '</li>';
        return '<li data-k="' + r.ks[0] + '" class="' + cls + '" title="' + (e.by === 'balón' ? 'Contacto visto en la trayectoria del balón' : 'Pose sostenida ' + plural(e.frames ?? 0, 'fotograma', 'fotogramas')) + '"><span class="n"><i class="dot" style="--c:' + w.color + '"></i>' + actionName(e.type) + (w.label ? '<small>' + esc(w.label) + '</small>' : '') + '</span>' + t + '</li>';
      }).join('') + '</ol>'
      : '<p>El detector de acciones no encontró nada en este punto.</p>';
    const hitRows = hits.length
      ? '<h4 class="sub">Balón en el remate</h4><dl class="kv">' + hits.map((e) => '<dt>' + (e.player ? esc(model.byPlayer[e.player].nombre) : e.team === 'them' ? 'Rival' : 'Vuestro') + '</dt><span></span><dd>' + num(e.hit.h, 2) + '<small>m</small></dd><dd>' + (e.hit.kmh ? e.hit.kmh + '<small>km/h</small>' : '—') + '</dd>').join('') + '</dl><p class="note" style="margin-top:10px">Altura del balón cuando lo golpea el rematador, medida en el plano del rematador. Velocidad: distancia hasta la defensa entre el tiempo que tarda; solo si se ve el balón llegar.</p>'
      : '';
    const jr = (measured.length
      ? '<dl class="kv">' + measured.map((e) => '<dt>' + actionName(e.type) + ' · ' + esc(model.byPlayer[e.player].nombre) + '</dt><span></span><dd>' + num(e.reach, 2) + '<small>m</small></dd><dd>' + (e.jump != null ? Math.round(e.jump * 100) + '<small>cm</small>' : '—') + '</dd>').join('') + '</dl><p class="note" style="margin-top:10px">Alcance: yemas de los dedos en el punto más alto. Salto: alcance menos el alcance de pie.</p>'
      : '<p>Sin medida en este punto. Se mide en remates y bloqueos de ' + esc(listJoin(model.players.map((x) => x.nombre))) + ' cuando la pose deja ver manos, codos y tobillos.</p>') + hitRows;
    const how = '<p>El punto va de ' + clock(p.t0) + ' a ' + clock(p.t1) + ' del vídeo. ' + (p.start === 'saque' ? 'Empieza un segundo antes del saque y acaba con el cambio de marcador.' : p.start === 'quietud' ? 'El saque no se ve, pero antes de sacar los jugadores se quedan quietos esperando: el punto empieza dos segundos antes de que se vuelvan a mover y acaba con el cambio de marcador.' : 'No se ha visto el saque: son los ' + num(p.t1 - p.t0, 0) + ' s anteriores al cambio de marcador, una ventana aproximada.') + '</p>' +
      (p.inferred ? '<p>El tanteo de este punto se ha deducido: el marcador del vídeo no lo mostró con claridad.</p>' : '') +
      '<p>Las acciones salen de la pose: brazo arriba en el aire cerca de la red (remate), los dos brazos arriba en salto junto a la red (bloqueo), manos altas juntas (colocación) y brazo arriba en el fondo de la pista con el balón encima (saque). Recepciones y defensas salen del balón: el punto donde deja de bajar y sale despedido hacia arriba desde los antebrazos de alguien; si es el primer toque tras el saque es una recepción; si no, una defensa. El balón solo se ve en vuelo en parte de cada punto, así que faltan muchas. El jugador sale del color de su ropa y del seguimiento; el equipo, del lado de la red.</p>';
    aside.innerHTML =
      '<div class="ph"><h2>Punto ' + p.id + '</h2><span class="sc">' + p.home + '–' + p.away + '</span><span class="set">Set ' + p.set + '</span><button class="ib dl" id="pdl" aria-label="Descargar este punto">' + DL_ICON + '</button></div>' +
      '<p class="ps ' + (p.won ? 'w' : 'l') + '">' + (p.won ? 'Punto ganado' : 'Punto perdido') + (p.serving ? '<span class="sv">· ' + (p.serving === 'us' ? 'sacáis' : 'saca el rival') + '</span>' : '') + (p.inferred ? '<span class="flag">tanteo deducido</span>' : '') + '</p>' +
      story(p) +
      '<dl class="hero"' + (best ? '' : ' hidden') + '>' + (best ? '<div><dt>Alcance · ' + esc(model.byPlayer[best.player].nombre) + '</dt><dd>' + num(best.reach, 2) + '<small>m</small></dd></div><div><dt>Salto</dt><dd>' + (best.jump != null ? Math.round(best.jump * 100) + '<small>cm</small>' : '—') + '</dd></div>' : '') + '</dl>' +
      '<div class="accs">' +
      acc('seq', 'Jugada', plural(p.events.length, 'acción', 'acciones'), seq) +
      acc('jr', 'Salto y alcance', best ? num(best.reach, 2) + ' m' : hits.length ? plural(hits.length, 'remate', 'remates') : 'Sin medir', jr) +
      acc('how', 'Cómo se ha medido', p.inferred ? 'Tanteo deducido' : p.start === 'saque' ? 'Desde el saque' : p.start === 'quietud' ? 'Saque estimado' : 'Ventana fija', how) +
      '</div>';
    aside.querySelectorAll('details').forEach((d) => d.addEventListener('toggle', () => { if (d.open) state.acc = d.dataset.k; }));
    aside.querySelectorAll('.seq li').forEach((li) => li.addEventListener('click', () => {
      const e = p.events[+li.dataset.k.split(' ')[0]];
      extra = mode.segs && segOf(p.i) < 0 ? { a: p.t0, b: p.t1 } : extra;
      seek(Math.max(p.t0, e.t - 1.5));
      vid.play();
    }));
    $('pdl').addEventListener('click', () => exportSegs('Punto ' + p.id + ' ' + p.home + '-' + p.away, [[p.t0, p.t1]]));
    paintDl();
  }

  function paint() {
    const t = vid.currentTime;
    const i = pointAt(t);
    if (i !== active) {
      if (barEls[active]) { barEls[active].classList.remove('on'); }
      active = i;
      if (barEls[i]) barEls[i].classList.add('on');
      panel(i);
      if (duration) { state.point = P[i]?.id ?? null; state.save(); }
    }
    if (i >= 0) {
      const p = P[i];
      const prog = barEls[i].firstChild;
      prog.style.transform = 'scaleX(' + Math.min(1, Math.max(0, (t - p.t0) / (p.t1 - p.t0))) + ')';
      let k = -1;
      p.events.forEach((e, j) => { if (e.t <= t + 0.1) k = j; });
      $('panel').querySelectorAll('.seq li').forEach((li) => li.toggleAttribute('aria-current', li.dataset.k.split(' ').includes(String(k)) && t <= p.t1));
    }
    overlay.draw(t);
    if (duration) head.style.transform = 'translateX(' + (t / duration * bars.clientWidth) + 'px)';
    if (mode.segs && mode.segs.length) {
      const s = mode.segs[cur];
      const el = mode.start[cur] + Math.min(Math.max(0, t - s.a), s.b - s.a);
      $('time').innerHTML = '<b>' + clock(extra ? mode.start[cur] : el) + '</b> / ' + clock(mode.total);
    } else {
      $('time').innerHTML = '<b>' + clock(t) + '</b> / ' + clock(duration);
    }
  }

  function loop() {
    const t = vid.currentTime;
    if (mode.segs && mode.segs.length && !vid.paused && !vid.seeking) {
      if (extra) {
        if (t >= extra.b) {
          const k = mode.segs.findIndex((s) => s.a >= t - 0.05);
          k >= 0 ? jumpTo(k) : vid.pause();
        }
      } else if (t >= mode.segs[cur].b - 0.02) {
        cur + 1 < mode.segs.length ? jumpTo(cur + 1) : vid.pause();
      }
    }
    paint();
    raf = vid.paused ? 0 : requestAnimationFrame(loop);
  }

  function setPlayIcon() {
    $('playIcon').setAttribute('d', vid.paused ? PLAY : PAUSE);
    $('play').setAttribute('aria-label', vid.paused ? 'Reproducir' : 'Pausa');
  }
  vid.addEventListener('play', () => { setPlayIcon(); if (!raf) raf = requestAnimationFrame(loop); });
  vid.addEventListener('pause', () => { setPlayIcon(); paint(); });
  vid.addEventListener('seeked', paint);
  vid.addEventListener('error', () => {
    const m = $('vmsg');
    m.hidden = false;
    m.innerHTML = '<div><b>No encuentro el vídeo del partido</b>Enlaza el archivo en la carpeta del partido con el nombre <code>' + esc(model.meta.video) + '</code> y recarga.</div>';
  });
  vid.addEventListener('loadedmetadata', () => {
    duration = vid.duration;
    $$('#modeMenu [data-dur]').forEach((n) => { n.textContent = clock(duration); });
    layout();
    const start = P.findIndex((p) => p.id === startId);
    if (mode.segs) {
      const k = start >= 0 ? segOf(start) : 0;
      if (k >= 0 && mode.segs.length) { cur = k; vid.currentTime = mode.segs[k].a; }
      else if (start >= 0) goPoint(start);
    } else if (start >= 0) vid.currentTime = P[start].t0;
    setMode(mode.id, { follow: false });
  });

  const toggle = () => (vid.paused ? vid.play() : vid.pause());
  $('play').onclick = toggle;
  $('prev').onclick = () => step(-1);
  $('next').onclick = () => step(1);
  $$('.rate').forEach((b) => b.onclick = () => { press($$('.rate'), b); vid.playbackRate = +b.dataset.rate; });
  const setMute = () => { $('muteWave').style.opacity = vid.muted ? 0 : 1; $('mute').setAttribute('aria-label', vid.muted ? 'Activar sonido' : 'Silenciar'); };
  $('mute').onclick = () => { vid.muted = !vid.muted; setMute(); };
  const setOv = () => { $('ov').setAttribute('aria-pressed', String(overlay.on)); $('ov').disabled = overlay.empty; };
  $('ov').onclick = () => { overlay.set(!overlay.on); setOv(); };
  setOv();
  $('fs').onclick = () => (document.fullscreenElement ? document.exitFullscreen() : $('player').requestFullscreen());
  $('player').addEventListener('click', (e) => { if (e.target === vid) toggle(); });
  document.addEventListener('keydown', (e) => {
    if (state.view !== 'video' || e.target.closest('input,textarea,[popover]:popover-open') || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.code === 'Space') { e.preventDefault(); toggle(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); step(1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); step(-1); }
    else if (e.key === ',') { vid.pause(); vid.currentTime -= 1 / 60; }
    else if (e.key === '.') { vid.pause(); vid.currentTime += 1 / 60; }
    else if (e.key === 'm' || e.key === 'M') $('mute').click();
    else if (e.key === 'f' || e.key === 'F') $('fs').click();
    else if (e.key === 'd' || e.key === 'D') $('ov').click();
  });
  new ResizeObserver(() => {
    const r = $('player').getBoundingClientRect();
    $('ctrl').style.setProperty('--cw', r.width + 'px');
    paint();
  }).observe($('player'));

  buildMenu();
  buildBars();
  legend();
  setMode(mode.id, { follow: false });
  setMute();
  vid.src = '/api/video';
  return {
    goPoint: (id) => { const i = P.findIndex((p) => p.id === id); if (i >= 0) goPoint(i); },
    setMode: (id) => setMode(id),
  };
}
