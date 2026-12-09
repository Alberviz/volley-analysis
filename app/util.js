export const $ = (id) => document.getElementById(id);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
export const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
export const num = (v, d = 1) => v == null || Number.isNaN(v) ? '—' : v.toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });
export const clock = (s) => {
  s = Math.max(0, Math.floor(s || 0));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = String(s % 60).padStart(2, '0');
  return h ? h + ':' + String(m).padStart(2, '0') + ':' + x : String(m).padStart(2, '0') + ':' + x;
};
export const press = (group, btn) => group.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
export const ACTION = {
  serve: { name: 'Saque', many: 'saques', verb: 'saca', code: 'S' },
  reception: { name: 'Recepción', many: 'recepciones', verb: 'recibe', code: 'R' },
  set: { name: 'Colocación', many: 'colocaciones', verb: 'coloca', code: 'E' },
  spike: { name: 'Remate', many: 'remates', verb: 'remata', code: 'A' },
  block: { name: 'Bloqueo', many: 'bloqueos', verb: 'bloquea', code: 'B' },
  defense: { name: 'Defensa', many: 'defensas', verb: 'defiende', code: 'D' },
};
export const actionName = (t) => ACTION[t]?.name ?? t;
export const plural = (n, one, many) => n + ' ' + (n === 1 ? one : many);
export const listJoin = (xs) => xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ' y ' + xs.at(-1);
