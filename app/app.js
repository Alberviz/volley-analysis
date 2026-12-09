import { $, $$, esc, press } from './util.js';
import { buildModel } from './model.js';
import { mountVideo } from './video.js';
import { mountData } from './data.js';
import { mountPlayers } from './players.js';

const VIEWS = { video: 'video', datos: 'data', jugadores: 'players' };
const SLUG = Object.fromEntries(Object.entries(VIEWS).map(([k, v]) => [v, k]));

const q = new URLSearchParams(location.hash.slice(1));
const state = {
  view: VIEWS[q.get('vista')] ?? 'video',
  mode: q.get('modo') ?? 'points',
  point: q.has('punto') ? +q.get('punto') : null,
  acc: null,
  save() {
    const h = new URLSearchParams({ vista: SLUG[state.view], modo: state.mode });
    if (state.point != null) h.set('punto', state.point);
    history.replaceState(null, '', '#' + h);
  },
};

function fatal(title, body) {
  $('main').innerHTML = '<div class="fatal"><h2>' + esc(title) + '</h2><p>' + body + '</p></div>';
}

function header(model) {
  const { meta } = model;
  const sets = meta.sets.map((s) => '<i class="' + (s.partial ? 'live' : '') + '" title="Set ' + s.n + (s.partial ? ', incompleto en el vídeo' : '') + '">' + s.home + '–' + s.away + '</i>').join('');
  $('match').innerHTML = esc(meta.home) + '<span class="sets">' + sets + '</span>' + esc(meta.away);
  document.title = meta.home + ' – ' + meta.away + ' · Volley Analysis';
}

function setView(view, video, data, players) {
  state.view = view;
  press($$('.tabs [data-view]'), $$('.tabs [data-view]').find((b) => b.dataset.view === view));
  $('v-video').hidden = view !== 'video';
  $('v-data').hidden = view !== 'data';
  $('v-players').hidden = view !== 'players';
  if (view !== 'video') $('vid').pause();
  if (view === 'data') data.show();
  if (view === 'players') players.show();
  state.save();
}

async function main() {
  let match;
  try {
    const r = await fetch('/api/match');
    if (!r.ok) throw new Error(r.status);
    match = await r.json();
  } catch {
    fatal('No hay ningún partido analizado', 'Arranca el servidor con la carpeta del partido: <code>python engine/server.py &lt;carpeta&gt;</code>. Dentro tiene que estar <code>match.json</code>.');
    return;
  }
  const model = buildModel(match);
  header(model);
  const video = mountVideo(model, state);
  const players = mountPlayers(state);
  const data = mountData(model, state, (pointId, mode, view) => {
    if (view) return setView(view, video, data, players);
    setView('video', video, data, players);
    if (mode) video.setMode(mode);
    else video.goPoint(pointId);
  });
  $$('.tabs [data-view]').forEach((b) => b.addEventListener('click', () => setView(b.dataset.view, video, data, players)));
  setView(state.view, video, data, players);
}

main();
