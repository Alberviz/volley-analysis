const LEAD_IN = 4;

export function buildModel(match) {
  const players = Object.entries(match.players).map(([id, p]) => ({ id, ...p }));
  const byPlayer = Object.fromEntries(players.map((p) => [p.id, p]));
  const points = match.points.map((p, i) => {
    const ours = p.events.filter((e) => e.player);
    const touchers = [...new Set(ours.map((e) => e.player))];
    return { ...p, i, ours, touchers, hl: (p.highlight?.level ?? 0) >= 2 };
  });
  const sets = [...new Set(points.map((p) => p.set))];
  return { match, meta: match.meta, players, byPlayer, points, sets, stats: match.stats };
}

function pointSegs(points, pick, lead) {
  return points.filter(pick).map((p) => {
    const first = lead ? Math.min(...p.ours.filter((e) => lead.includes(e.player)).map((e) => e.t)) : p.t0;
    return { a: Math.max(p.t0, first - LEAD_IN), b: p.t1, i: p.i };
  });
}

export function buildModes(model) {
  const { points, players } = model;
  const ids = players.map((p) => p.id);
  const modes = [
    { id: 'raw', group: 'Partido', label: 'Vídeo completo', hint: 'Sin saltos, incluidos los tiempos muertos', segs: null },
    { id: 'points', group: 'Partido', label: 'Sin vacíos', hint: 'Solo los puntos, uno tras otro', segs: pointSegs(points, () => true) },
    { id: 'hl', group: 'Partido', label: 'Highlights', hint: 'Puntos con remate, bloqueo o punto vuestro', segs: pointSegs(points, (p) => p.hl) },
  ];
  if (points.some((p) => p.serving)) {
    modes.push({ id: 'recv', group: 'Saque', label: 'Recibiendo', hint: 'Puntos con saque del rival', segs: pointSegs(points, (p) => p.serving === 'them') });
    modes.push({ id: 'serve', group: 'Saque', label: 'Sacando', hint: 'Puntos con saque vuestro', segs: pointSegs(points, (p) => p.serving === 'us') });
  }
  for (const pl of players) {
    modes.push({ id: 'p-' + pl.id, group: 'Toques', label: 'Toques de ' + pl.nombre, color: pl.color, segs: pointSegs(points, (p) => p.touchers.includes(pl.id), [pl.id]) });
  }
  if (players.length > 1) {
    modes.push({ id: 'any', group: 'Toques', label: players.length === 2 ? 'De cualquiera de los dos' : 'De cualquiera', hint: 'Puntos en los que toca alguno', segs: pointSegs(points, (p) => p.touchers.length > 0, ids) });
    modes.push({ id: 'all', group: 'Toques', label: players.length === 2 ? 'De los dos' : 'De todos', hint: 'Puntos en los que tocan ' + (players.length === 2 ? 'los dos' : 'todos'), segs: pointSegs(points, (p) => ids.every((id) => p.touchers.includes(id)), ids) });
  }
  for (const m of modes) {
    if (!m.segs) continue;
    let acc = 0;
    m.start = m.segs.map((s) => { const v = acc; acc += s.b - s.a; return v; });
    m.total = acc;
    m.has = new Set(m.segs.map((s) => s.i));
  }
  return modes;
}
