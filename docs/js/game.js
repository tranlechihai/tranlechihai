let COLS = 10,
  ROWS = 6;
const phone = matchMedia('(max-width:600px) and (orientation:portrait)');
const W = 66,
  H = 50,
  OX = 16,
  OY = 46,
  D = {
    left: [-1, 0],
    up: [0, -1],
    down: [0, 1],
    right: [1, 0]
  };
const $ = id => document.getElementById(id),
  key = c => c[0] + ',' + c[1],
  same = (a, b) => a[0] === b[0] && a[1] === b[1];
let S,
  busy = false,
  won = false;

function rng(seed) {
  return () => {
    seed = seed + 0x6D2B79F5 | 0;
    let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

function slide(p, d, L) {
  let [x, y] = p;
  while (!same([x, y], L.goal)) {
    const n = [x + d[0], y + d[1]];
    if (n[0] < 0 || n[0] >= COLS || n[1] < 0 || n[1] >= ROWS || L.walls.has(key(n))) break;
    [x, y] = n;
  }
  return [x, y];
}

// Breadth-first search: the shortest list of moves from a tile to the friend.

function solve(from, L) {
  const q = [[from, []]],
    seen = new Set([key(from)]);
  for (let i = 0; i < q.length; i++) {
    const [c, p] = q[i];
    if (same(c, L.goal)) return p;
    for (const n in D) {
      const t = slide(c, D[n], L);
      if (!seen.has(key(t))) {
        seen.add(key(t));
        q.push([t, [...p, n]]);
      }
    }
  }
  return null;
}

function noDeadEnds(L) {
  const q = [L.start],
    seen = new Set([key(L.start)]);
  for (let i = 0; i < q.length; i++) {
    if (!solve(q[i], L)) return false;
    for (const n in D) {
      const t = slide(q[i], D[n], L);
      if (!seen.has(key(t))) {
        seen.add(key(t));
        q.push(t);
      }
    }
  }
  return true;
}

function makeLevel(n) {
  COLS = 10;
  ROWS = 6;
  const r = rng(n * 7919),
    want = Math.min(3 + Math.floor(n / 2), 8);
  for (;;) {
    const cells = [];
    for (let i = 0; i < COLS; i++) for (let j = 0; j < ROWS; j++) cells.push([i, j]);
    for (let i = cells.length - 1; i > 0; i--) {
      const j = Math.floor(r() * (i + 1));
      [cells[i], cells[j]] = [cells[j], cells[i]];
    }
    const L = {
      start: cells[0],
      goal: cells[1],
      walls: new Set(cells.slice(2, 13 + Math.floor(r() * 6)).map(key))
    };
    const p = solve(L.start, L);
    if (p && p.length === want && noDeadEnds(L)) {
      L.best = want;
      return L;
    }
  }
}

// Phones get the same map turned on its side, so tiles stay big enough to see.

function turn(L) {
  const f = c => [c[1], c[0]];
  L.start = f(L.start);
  L.goal = f(L.goal);
  L.walls = new Set([...L.walls].map(k => k.split(',').reverse().join()));
  COLS = 6;
  ROWS = 10;
}

function frame() {
  const w = COLS * W + 32,
    h = ROWS * H + 72;
  $('board').setAttribute('viewBox', `0 0 ${w} ${h}`);
  $('base').setAttribute('width', w - 8);
  $('base').setAttribute('height', h - 38);
  $('tray').setAttribute('width', w - 8);
  $('tray').setAttribute('height', h - 48);
}
const spot = c => [OX + c[0] * W + W / 2, OY + c[1] * H + H * .74];
const put = (el, x, y) => el.style.transform = `translate(${x}px,${y}px)`;

function load(n) {
  const L = makeLevel(n);
  if (phone.matches) turn(L);
  frame();
  S = {
    n,
    L,
    pos: L.start,
    moves: 0
  };
  won = busy = false;
  try {
    localStorage.setItem('puzzle-level', n);
  } catch {}
  let f = '',
    w = '';
  for (let j = 0; j < ROWS; j++) for (let i = 0; i < COLS; i++) {
    const x = OX + i * W,
      y = OY + j * H;
    f += `<rect x="${x + 1.5}" y="${y + 1.5}" width="${W - 3}" height="${H - 3}" rx="8" fill="${(i + j) % 2 ? '#40375a' : '#483e64'}"/>`;
    if (L.walls.has(i + ',' + j)) w += `<rect x="${x + 3}" y="${y - 6}" width="${W - 6}" height="${H + 3}" rx="9" fill="#5e4784"/><rect x="${x + 3}" y="${y - 12}" width="${W - 6}" height="${H - 6}" rx="9" fill="url(#wt)"/><path d="M${x + 13} ${y - 6}h${W - 34}" stroke="#d9c6f5" stroke-opacity=".7" stroke-width="3" stroke-linecap="round"/>`;
  }
  const [gx, gy] = spot(L.goal);
  $('floor').innerHTML = f + `<ellipse cx="${gx}" cy="${gy}" rx="27" ry="12" fill="#c9b0f7" fill-opacity=".25" stroke="#c9b0f7" stroke-width="2"/>` + w;
  $('friend').style.transition = $('bot').style.transition = 'none';
  put($('friend'), gx, gy);
  put($('bot'), ...spot(L.start));
  put($('heartpos'), gx, gy - 80);
  $('heart').style.transform = 'scale(0)';
  $('title').textContent = 'Level ' + n;
  $('best').textContent = L.best;
  $('moves').textContent = 0;
  say('Bring the bot to its friend');
  controls();
}

function say(t) {
  $('msg').textContent = t;
}

function controls() {
  document.querySelectorAll('.dir,#solve').forEach(b => b.disabled = won);
  $('next').hidden = !won;
}

function move(name) {
  if (busy || won) return;
  const to = slide(S.pos, D[name], S.L);
  if (same(to, S.pos)) {
    const e = $('shake');
    e.classList.remove('shake');
    void e.getBoundingClientRect();
    e.classList.add('shake');
    return;
  }
  const dist = Math.abs(to[0] - S.pos[0]) + Math.abs(to[1] - S.pos[1]),
    ms = 140 + dist * 55,
    dx = to[0] - S.pos[0];
  busy = true;
  S.pos = to;
  $('moves').textContent = ++S.moves;
  let [x, y] = spot(to);
  won = same(to, S.L.goal);
  $('bot').style.transition = `transform ${ms}ms cubic-bezier(.45,0,.3,1)`;
  if (won) {
    const side = dx >= 0 ? -1 : 1;
    $('friend').style.transition = `transform ${ms}ms ease-out`;
    put($('friend'), x - side * 18, y);
    x += side * 20;
  }
  put($('bot'), x, y);
  setTimeout(() => {
    busy = false;
    if (!won) return;
    $('heart').style.transform = 'scale(1.3)';
    say(S.moves === S.L.best ? 'Together again, in the fewest moves!' : `Together again in ${S.moves} moves!`);
    controls();
    $('next').focus();
  }, ms);
}

document.querySelectorAll('.dir').forEach(b => b.onclick = () => move(b.dataset.d));
$('solve').onclick = () => {
  if (!busy && !won) move(solve(S.pos, S.L)[0]);
};
$('reset').onclick = () => load(S.n);
$('next').onclick = () => load(S.n + 1);
addEventListener('keydown', e => {
  const n = {
    ArrowLeft: 'left',
    ArrowUp: 'up',
    ArrowDown: 'down',
    ArrowRight: 'right'
  }[e.key];
  if (n && !e.ctrlKey && !e.metaKey && !e.altKey) {
    e.preventDefault();
    move(n);
  }
});
let t0;
$('board').onpointerdown = e => t0 = [e.clientX, e.clientY];
addEventListener('pointerup', e => {
  if (!t0) return;
  const x = e.clientX - t0[0],
    y = e.clientY - t0[1];
  t0 = null;
  if (Math.max(Math.abs(x), Math.abs(y)) > 24) move(Math.abs(x) > Math.abs(y) ? x > 0 ? 'right' : 'left' : y > 0 ? 'down' : 'up');
});

let first = 1;
try {
  first = Math.max(1, parseInt(localStorage.getItem('puzzle-level')) || 1);
} catch {}
load(first);
phone.addEventListener('change', () => load(S.n));
