import { $, esc, num, clock, plural, actionName, ACTION, listJoin } from './util.js';

const ORDER = ['serve', 'reception', 'set', 'spike', 'block', 'defense'];
const CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 6l6 6-6 6"/></svg>';

function playerStats(model, pl) {
  const evs = model.points.flatMap((p) => p.events.filter((e) => e.player === pl.id).map((e) => ({ ...e, point: p })));
  const by = {};
  evs.forEach((e) => { by[e.type] = (by[e.type] || 0) + 1; });
  const reach = evs.filter((e) => e.reach != null);
  const jump = evs.filter((e) => e.jump != null);
  return {
    evs, by,
    closes: model.points.filter((p) => p.closer === pl.id),
    seen: model.points.filter((p) => (p.seen ?? p.players).includes(pl.id)).length,
    reach: reach.length ? Math.max(...reach.map((e) => e.reach)) : null,
    jump: jump.length ? Math.max(...jump.map((e) => e.jump)) : null,
    measured: reach,
  };
}

export function mountData(model, state, go) {
  const root = $('v-data');
  const [A, B] = model.players;
  const N = model.players.length;
  let built = false;

  function face(pl, s, side) {
    return '<div class="pl ' + side + '"><button class="pname" data-mode="p-' + pl.id + '" style="--c:' + pl.color + '" title="Ver sus toques en el vídeo">' + esc(pl.nombre) + '</button>' +
      '<p class="pmeta">' + esc(pl.rol ?? '') + (pl.estatura_m ? ' · ' + num(pl.estatura_m, 2) + ' m' : '') + '</p>' +
      '<p class="pseen">En pista en ' + s.seen + ' de ' + model.points.length + ' puntos</p></div>';
  }

  function row(label, a, b, fmt, unit) {
    const mx = Math.max(a ?? 0, b ?? 0) || 1;
    const cell = (v, other, side, color) => {
      const lead = v != null && (other == null || v >= other);
      const val = v == null ? '<b class="none">—</b><small>sin medir</small>' : '<b class="' + (lead ? '' : 'lag') + '">' + fmt(v) + (unit ? '<small>' + unit + '</small>' : '') + '</b>';
      const bar = '<span class="track"><i style="--w:' + ((v ?? 0) / mx) + ';--c:' + color + '"></i></span>';
      return '<div class="side ' + side + '">' + (side === 'l' ? val + bar : bar + val) + '</div>';
    };
    return '<div class="vrow">' + cell(a, b, 'l', A.color) + '<span class="lab">' + label + '</span>' + cell(b, a, 'r', B.color) + '</div>';
  }

  function h2h(sa, sb) {
    const int = (v) => String(v);
    return '<section class="h2h" aria-label="Cara a cara">' +
      '<div class="faces">' + face(A, sa, 'l') + face(B, sb, 'r') + '</div>' +
      row('Acciones detectadas', sa.evs.length, sb.evs.length, int) +
      row('Puntos que cierra', sa.closes.length, sb.closes.length, int) +
      row('Mejor alcance', sa.reach, sb.reach, (v) => num(v, 2), 'm') +
      row('Salto máximo', sa.jump == null ? null : Math.round(sa.jump * 100), sb.jump == null ? null : Math.round(sb.jump * 100), int, 'cm') +
      '</section>';
  }

  function acts(sa, sb) {
    const types = ORDER.filter((t) => sa.by[t] || sb.by[t]).concat(Object.keys({ ...sa.by, ...sb.by }).filter((t) => !ORDER.includes(t)));
    const mx = Math.max(1, ...types.map((t) => Math.max(sa.by[t] || 0, sb.by[t] || 0)));
    const body = types.length
      ? types.map((t) => {
        const a = sa.by[t] || 0, b = sb.by[t] || 0;
        return '<div class="arow"><b class="' + (a >= b ? '' : 'lag') + '">' + a + '</b><span class="track l"><i style="--w:' + (a / mx) + ';--c:' + A.color + '"></i></span><span class="lab">' + actionName(t) + '</span><span class="track"><i style="--w:' + (b / mx) + ';--c:' + B.color + '"></i></span><b class="' + (b >= a ? '' : 'lag') + '">' + b + '</b></div>';
      }).join('')
      : '<p class="empty">Todavía no hay acciones atribuidas a ' + esc(A.nombre) + ' ni a ' + esc(B.nombre) + '.</p>';
    return '<section class="card acts"><h3>Qué hace cada uno</h3><div class="arows">' + body + '</div></section>';
  }

  function roster(stats) {
    const cell = (v, unit) => v == null ? '<td><b class="none">—</b></td>' : '<td><b>' + v + (unit ? '<small>' + unit + '</small>' : '') + '</b></td>';
    const rows = model.players.map((pl, i) => {
      const s = stats[i];
      return '<tr><th scope="row"><button class="pname" data-mode="p-' + pl.id + '" style="--c:' + pl.color + '" title="Ver sus toques en el vídeo">' + esc(pl.nombre) + '</button><p class="pmeta">' + esc([pl.rol, pl.estatura_m ? num(pl.estatura_m, 2) + ' m' : ''].filter(Boolean).join(' · ')) + '</p></th>' +
        cell(s.evs.length) + cell(s.closes.length) + cell(s.reach == null ? null : num(s.reach, 2), 'm') + cell(s.jump == null ? null : Math.round(s.jump * 100), 'cm') + '</tr>';
    }).join('');
    return '<section class="h2h roster" aria-label="Jugadores"><table><thead><tr><th></th><th>Acciones</th><th>Cierra</th><th>Mejor alcance</th><th>Salto máximo</th></tr></thead><tbody>' + rows + '</tbody></table></section>';
  }

  function actsAll(stats) {
    const types = ORDER.filter((t) => stats.some((s) => s.by[t]));
    const mx = Math.max(1, ...types.flatMap((t) => stats.map((s) => s.by[t] || 0)));
    const body = types.length
      ? '<table class="amatrix"><thead><tr><th></th>' + model.players.map((pl) => '<th style="--c:' + pl.color + '">' + esc(pl.nombre) + '</th>').join('') + '</tr></thead><tbody>' +
        types.map((t) => '<tr><th scope="row">' + actionName(t) + '</th>' + stats.map((s, i) => '<td><b class="' + ((s.by[t] || 0) ? '' : 'lag') + '">' + (s.by[t] || 0) + '</b><span class="track"><i style="--w:' + ((s.by[t] || 0) / mx) + ';--c:' + model.players[i].color + '"></i></span></td>').join('') + '</tr>').join('') + '</tbody></table>'
      : '<p class="empty">Todavía no hay acciones atribuidas a ' + esc(listJoin(model.players.map((p) => p.nombre))) + '.</p>';
    return '<section class="card acts"><h3>Qué hace cada uno</h3>' + body + '</section>';
  }

  function nobody() {
    return '<section class="nobody"><h2>Sin jugadores seguidos</h2><p>El tanteo y las acciones de los dos equipos están, pero las estadísticas personales necesitan saber a quién seguir.</p><button class="primary" data-view="players">Elegir jugadores</button></section>';
  }

  function sets() {
    const us = model.meta.us;
    let html = '';
    for (const sn of model.sets) {
      const pts = model.points.filter((p) => p.set === sn);
      const info = model.meta.sets.find((s) => s.n === sn) ?? {};
      const diff = pts.map((p) => (us === 'home' ? p.home - p.away : p.away - p.home));
      const M = Math.max(3, ...diff.map(Math.abs));
      const n = pts.length;
      const x = (i) => i + 0.5;
      const y = (d) => M - d;
      const line = 'M0 ' + M + ' ' + diff.map((d, i) => 'L' + x(i) + ' ' + y(d)).join(' ');
      const last = pts.at(-1);
      const ours = us === 'home' ? [last.home, last.away] : [last.away, last.home];
      const state = info.partial ? 'Incompleto en el vídeo' : ours[0] > ours[1] ? 'Ganado' : 'Perdido';
      const rug = (pl) => '<div class="rug"><span style="--c:' + pl.color + '">' + esc(pl.nombre) + '</span><svg viewBox="0 0 ' + n + ' 1" preserveAspectRatio="none">' +
        pts.map((p, i) => p.touchers.includes(pl.id) ? '<rect x="' + (i + 0.18) + '" y="0" width="0.64" height="1" fill="' + pl.color + '"/>' : '').join('') + '</svg></div>';
      const cols = pts.map((p, i) => '<button class="col" data-go="' + p.id + '" style="left:' + (i / n * 100) + '%;width:' + (100 / n) + '%" aria-label="Punto ' + p.id + ', ' + p.home + '–' + p.away + '"></button>').join('');
      const rate = (who) => { const ps = pts.filter((p) => p.serving === who); return ps.filter((p) => p.won).length + ' de ' + ps.length; };
      html += '<div class="set"><div class="sethead"><b>Set ' + sn + '</b><span class="' + (state === 'Ganado' ? 'w' : '') + '">' + state + '</span>' +
        (pts.some((p) => p.serving) ? '<span class="so" title="Puntos ganados cuando saca el rival y cuando sacáis vosotros">Recibiendo <b>' + rate('them') + '</b> · Sacando <b>' + rate('us') + '</b></span>' : '') + '</div>' +
        '<div class="plot"><div class="cols">' + cols + '</div>' +
        '<div class="wormbox"><svg class="worm" viewBox="0 0 ' + n + ' ' + (2 * M) + '" preserveAspectRatio="none"><defs><linearGradient id="g' + sn + '" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="0" y2="' + (2 * M) + '"><stop offset="0.5" stop-color="var(--win)" stop-opacity=".22"/><stop offset="0.5" stop-color="var(--ink-3)" stop-opacity=".16"/></linearGradient></defs>' +
        '<path class="area" fill="url(#g' + sn + ')" d="' + line + ' L' + x(n - 1) + ' ' + M + ' Z"/>' +
        '<line x1="0" x2="' + n + '" y1="' + M + '" y2="' + M + '" class="zero"/>' +
        '<path class="line" d="' + line + '"/></svg>' +
        '<span class="end" style="top:' + (y(diff.at(-1)) / (2 * M) * 100) + '%">' + ours[0] + '–' + ours[1] + '</span></div>' +
        model.players.map(rug).join('') + '</div></div>';
    }
    return '<section class="card sets"><div class="cardhead"><h3>Set a set</h3><span class="hint">Por encima de la línea, vais por delante</span></div>' + html + '</section>';
  }

  function zones() {
    const zone = (x) => (x < -1.5 ? 4 : x > 1.5 ? 2 : 3);
    const evs = model.points.flatMap((p) => p.events.filter((e) => e.player && e.X != null && e.Y != null && (e.type === 'spike' || e.type === 'block')).map((e) => ({ e, p, x: e.X * Math.sign(e.Y || 1), y: Math.abs(e.Y) })));
    if (!evs.length) return { peek: 'Sin datos', body: '<p>Aparecerán cuando haya remates o bloqueos atribuidos a vuestros jugadores.</p>' };
    const fav = model.players.map((pl) => {
      const zs = evs.filter((v) => v.e.player === pl.id && v.e.type === 'spike').map((v) => zone(v.x));
      if (!zs.length) return null;
      const z = [4, 3, 2].sort((a, b) => zs.filter((v) => v === b).length - zs.filter((v) => v === a).length)[0];
      return esc(pl.nombre) + ' zona ' + z;
    }).filter(Boolean);
    const X = 6.6, Y = 5.2;
    const dots = evs.map(({ e, p, x, y }) => {
      const c = model.byPlayer[e.player].color;
      const cx = Math.max(-X + 0.3, Math.min(X - 0.3, x)).toFixed(2), cy = Math.min(Y - 0.3, y).toFixed(2);
      return '<circle data-go="' + p.id + '" cx="' + cx + '" cy="' + cy + '" r="0.27" ' + (e.type === 'spike' ? 'fill="' + c + '"' : 'fill="none" stroke="' + c + '" stroke-width="0.12"') + '><title>' + actionName(e.type) + ' de ' + esc(model.byPlayer[e.player].nombre) + ' · punto ' + p.id + ' (' + p.home + '–' + p.away + ')</title></circle>';
    }).join('');
    const court = '<svg class="court" viewBox="' + -X + ' -1.1 ' + 2 * X + ' ' + (Y + 1.1) + '" role="img" aria-label="Campo propio visto desde arriba, red arriba">' +
      '<defs><linearGradient id="cfade" x1="0" x2="0" y1="0" y2="1"><stop offset=".7" stop-color="#fff" stop-opacity=".03"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>' +
      '<rect fill="url(#cfade)" x="-4.5" y="0" width="9" height="' + Y + '"/>' +
      '<line class="ln" x1="-4.5" x2="-4.5" y1="0" y2="' + Y + '"/><line class="ln" x1="4.5" x2="4.5" y1="0" y2="' + Y + '"/>' +
      '<line class="ln" x1="-4.5" x2="4.5" y1="3" y2="3"/><line class="net" x1="' + -X + '" x2="' + X + '" y1="0" y2="0"/>' +
      [[-3, '4'], [0, '3'], [3, '2']].map(([x, z]) => '<text x="' + x + '" y="-0.45">Zona ' + z + '</text>').join('') + dots + '</svg>';
    return {
      peek: fav.join(' · ') || plural(evs.length, 'acción', 'acciones'),
      body: court + '<p class="note">Dónde pisaba cada uno justo antes de saltar, con la red arriba. Relleno: remate · anillo: bloqueo.</p>',
    };
  }

  function accs(stats) {
    const meas = stats.flatMap((s, i) => s.measured.map((e) => [model.players[i], e])).sort((x, y) => y[1].reach - x[1].reach);
    const jr = meas.length
      ? '<table><thead><tr><th>Jugador</th><th>Acción</th><th>Alcance</th><th>Salto</th><th>Punto</th></tr></thead><tbody>' +
        meas.map(([pl, e]) => '<tr data-go="' + e.point.id + '"><td><i class="dot" style="--c:' + pl.color + '"></i>' + esc(pl.nombre) + '</td><td class="t">' + actionName(e.type) + '</td><td>' + num(e.reach, 2) + ' m</td><td>' + (e.jump != null ? Math.round(e.jump * 100) + ' cm' : '—') + '</td><td class="go">' + e.point.id + ' · ' + e.point.home + '–' + e.point.away + '</td></tr>').join('') + '</tbody></table>'
      : '<p>Aún no hay medidas. Se miden en remates y bloqueos cuando la pose deja ver manos, codos y tobillos.</p>';
    const zn = zones();
    const closes = stats.flatMap((s, i) => s.closes.map((p) => [model.players[i], p])).sort((x, y) => x[1].id - y[1].id);
    const cl = closes.length
      ? '<ol class="plist">' + closes.map(([pl, p]) => {
        const e = [...p.events].reverse().find((x) => x.player === pl.id && ['spike', 'block', 'serve'].includes(x.type));
        return '<li data-go="' + p.id + '"><i class="dot" style="--c:' + pl.color + '"></i><span class="n">' + (e ? actionName(e.type) : 'Ataque') + ' de ' + esc(pl.nombre) + '</span><span class="m">Set ' + p.set + ' · ' + p.home + '–' + p.away + '</span></li>';
      }).join('') + '</ol>'
      : '<p>Ningún punto ganado con un ataque final atribuido a ellos.</p>';
    const rel = '<p><b>Fiable:</b> el tanteo de cada punto (lectura del marcador del vídeo, revisada a mano por set) y quién saca, que sale del tanteo.</p>' +
      '<p><b>Aproximado:</b> las acciones (reglas sobre la pose de cada jugador), quién las hace (color de la ropa y seguimiento) y el inicio de cada punto (por el saque o por el momento en que los jugadores dejan de esperarlo). Recepciones y defensas solo aparecen cuando se ve el balón, así que hay muchas menos de las reales.</p>' +
      '<p><b>Estimado:</b> alcances y saltos, medidos con una sola cámara calibrada con las líneas del campo.</p>';
    const acc = (k, title, peek, body, open) => '<details name="dacc"' + (open ? ' open' : '') + '><summary>' + title + '<span class="peek">' + peek + '</span>' + CHEV + '</summary><div class="body">' + body + '</div></details>';
    return '<section class="card dacc">' +
      acc('jr', 'Saltos y alcances', meas.length ? plural(meas.length, 'medida', 'medidas') : 'Sin medidas', jr, true) +
      acc('zn', 'Desde dónde atacan', zn.peek, zn.body) +
      acc('cl', 'Puntos que cierran', closes.length ? plural(closes.length, 'punto', 'puntos') : 'Ninguno', cl) +
      acc('rel', 'Qué fiabilidad tienen estos datos', 'Marcador fiable', rel) +
      '</section>';
  }

  function build() {
    const stats = model.players.map((pl) => playerStats(model, pl));
    const left = N === 2 ? h2h(...stats) + acts(...stats) : N ? roster(stats) + actsAll(stats) : nobody();
    root.innerHTML = '<div class="dv"><div class="dcol">' + left + '</div><div class="dcol">' + sets() + accs(stats) + '</div></div><div class="tip" id="dtip"></div>';
    root.addEventListener('click', (e) => {
      const t = e.target.closest('[data-go],[data-mode],[data-view]');
      if (!t) return;
      if (t.dataset.go) go(+t.dataset.go);
      else if (t.dataset.mode) go(null, t.dataset.mode);
      else go(null, null, t.dataset.view);
    });
    const tip = $('dtip');
    root.addEventListener('mouseover', (e) => {
      const c = e.target.closest('.col');
      if (!c) return tip.classList.remove('show');
      const p = model.points.find((q) => q.id === +c.dataset.go);
      const who = p.touchers.map((id) => model.byPlayer[id].nombre);
      tip.innerHTML = '<b>Punto ' + p.id + ' · ' + p.home + '–' + p.away + '</b>' + (p.won ? 'Ganado' : 'Perdido') + (who.length ? ' · ' + esc(who.join(' y ')) : '');
      const r = c.getBoundingClientRect(), rr = root.getBoundingClientRect();
      tip.style.left = Math.min(Math.max(r.left - rr.left + r.width / 2, 100), rr.width - 100) + 'px';
      tip.style.top = (r.top - rr.top - 8) + 'px';
      tip.classList.add('show');
    });
    root.addEventListener('mouseleave', () => tip.classList.remove('show'));
    built = true;
  }

  return { show() { if (!built) build(); } };
}
