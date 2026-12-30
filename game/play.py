"""README sliding puzzle. No dependencies beyond Python 3 and the gh CLI.

  play.py render   redraw the board from game/state.json
  play.py apply    apply every open "move: ..." issue, oldest first
  play.py close    comment on and close the issues handled by apply
"""
import json, os, random, re, subprocess, sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "game/state.json"
README = ROOT / "README.md"
OUT = ROOT / "assets/game"
DONE = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "handled.json"
COLS, ROWS, W, H, OX, OY = 10, 6, 66, 50, 492, 104
DIRS = {"left": (-1, 0), "up": (0, -1), "down": (0, 1), "right": (1, 0)}
ARROW = {"left": "←", "up": "↑", "down": "↓", "right": "→", "reset": "↺", "solver": "🤖"}


def slide(pos, d, walls, goal):
    """Move until something blocks the way, or the flag is reached."""
    x, y = pos
    while (x, y) != goal:
        nx, ny = x + d[0], y + d[1]
        if not (0 <= nx < COLS and 0 <= ny < ROWS) or (nx, ny) in walls:
            break
        x, y = nx, ny
    return x, y


def solve(start, goal, walls):
    dist, q = {start: 0}, deque([start])
    while q:
        c = q.popleft()
        if c == goal:
            return dist[c]
        for d in DIRS.values():
            n = slide(c, d, walls, goal)
            if n not in dist:
                dist[n] = dist[c] + 1
                q.append(n)
    return None


def level(num):
    """Same number, same map. Every map is checked to be solvable."""
    rng = random.Random(num * 7919)
    want = min(4 + num // 3, 7)
    cells = [(i, j) for i in range(COLS) for j in range(ROWS)]
    while True:
        pick = rng.sample(cells, 2 + rng.randint(11, 16))
        start, goal, walls = pick[0], pick[1], set(pick[2:])
        if solve(start, goal, walls) == want:
            return start, goal, walls, want


def spot(c):
    '''Where a character's feet go on a tile.'''
    return OX + c[0] * W + W / 2, OY + c[1] * H + H * .74


BOT = '''<path d="M0 -54v-9" stroke="#c47a4c" stroke-width="3"/><circle class="glow" cx="0" cy="-66" r="4.500" fill="#fff0d6"/>
<rect x="-13" y="-7" width="10" height="8" rx="4" fill="#b5673f"/><rect x="3" y="-7" width="10" height="8" rx="4" fill="#b5673f"/>
<rect x="-22" y="-21" width="8" height="13" rx="4" fill="#e39a69"/><rect x="14" y="-21" width="8" height="13" rx="4" fill="#e39a69"/>
<rect x="-16" y="-26" width="32" height="23" rx="10" fill="#f3b48a"/><rect x="-22" y="-54" width="44" height="33" rx="14" fill="#ffc9a3"/>
<rect x="-17" y="-48" width="34" height="21" rx="9" fill="#2c2036"/><g class="eyes" fill="#ffe3c8"><rect x="-10" y="-43" width="5" height="8" rx="2.500"/><rect x="5" y="-43" width="5" height="8" rx="2.500"/></g>
<path d="M-3 -34q3 3 6 0" fill="none" stroke="#ffe3c8" stroke-width="1.800" stroke-linecap="round"/>
<path d="M-2 -10v-8h-3v9h3zM2 -19v8h3v-9h-3zM-2 -12l4 -5" fill="none" stroke="#6b3a20" stroke-width="1.300"/>'''

FRIEND = '''<g class="wave"><path d="M17 -19q9 -4 9 -13" fill="none" stroke="#b493e0" stroke-width="7" stroke-linecap="round"/></g>
<path d="M-17 -40l-3 -16q0 -4 4 -2l12 8zM17 -40l3 -16q0 -4 -4 -2l-12 8z" fill="#b493e0"/><path d="M-15 -46l-1 -7 6 4zM15 -46l1 -7 -6 4z" fill="#f0c4dc"/>
<path d="M0 -52c15 0 22 11 22 26 0 17 -5 27 -22 27s-22 -10 -22 -27c0 -15 7 -26 22 -26z" fill="#c9b0f7"/><ellipse cx="0" cy="-9" rx="12" ry="9" fill="#efe4ff"/>
<path d="M0 -15l5 3v6l-5 3 -5 -3v-6zM-5 -12l5 3 5 -3M0 -9v6" fill="none" stroke="#8c6cc0" stroke-width="1.400" stroke-linejoin="round"/>
<g class="eyes"><circle cx="-8" cy="-32" r="4.200" fill="#2c2036"/><circle cx="8" cy="-32" r="4.200" fill="#2c2036"/><circle cx="-6.500" cy="-33.500" r="1.500" fill="#fff"/><circle cx="9.500" cy="-33.500" r="1.500" fill="#fff"/></g>
<ellipse cx="-14" cy="-26" rx="3.500" ry="2.200" fill="#f0a9c8"/><ellipse cx="14" cy="-26" rx="3.500" ry="2.200" fill="#f0a9c8"/>
<path d="M-4 -27q2 3 4 0q2 3 4 0" fill="none" stroke="#2c2036" stroke-width="1.700" stroke-linecap="round"/>'''


def board(s):
    _, goal, walls, best = level(s["level"])
    pos, prev = tuple(s["pos"]), tuple(s["prev"])
    (x, y), (px, py), (gx, gy) = spot(pos), spot(prev), spot(goal)
    floor, rows = [], []
    for j in range(ROWS):
        for i in range(COLS):
            tx, ty = OX + i * W, OY + j * H
            floor.append(f'<rect x="{tx+1.5}" y="{ty+1.5}" width="{W-3}" height="{H-3}" rx="8" fill="{"#40375a" if (i + j) % 2 else "#483e64"}"/>')
            if (i, j) in walls:
                rows.append((j, 0, f'<rect x="{tx+3}" y="{ty-6}" width="{W-6}" height="{H+3}" rx="9" fill="#5e4784"/>'
                                   f'<rect x="{tx+3}" y="{ty-12}" width="{W-6}" height="{H-6}" rx="9" fill="url(#wt)"/>'
                                   f'<path d="M{tx+13} {ty-6}h{W-34}" stroke="#d9c6f5" stroke-opacity=".7" stroke-width="3" stroke-linecap="round"/>'))
    floor.append(f'<ellipse class="spot" style="transform-origin:{gx}px {gy}px" cx="{gx}" cy="{gy}" rx="27" ry="12" fill="#c9b0f7" fill-opacity=".25" stroke="#c9b0f7" stroke-width="2"/>')
    rows.append((goal[1], 1, f'<g transform="translate({gx} {gy})"><g class="bob2">{FRIEND}</g></g>'))
    rows.append((pos[1], 1, f'<g transform="translate({x} {y})"><g class="go"><ellipse rx="20" ry="7" fill="#150f1d" opacity=".5"/><g class="bob">{BOT}</g></g></g>'))
    last = s["log"][0] if s["log"] else None
    note = (last["user"][:20], f'moved {last["move"]}!' if last["move"] != "reset" else "restarted!") if last else ("Hi! Which way", "should I go?")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 460" role="img" aria-label="Level {s["level"]}, {s["moves"]} moves so far, solvable in {best}">
<style>{(ROOT / "game/font.css").read_text()}
@keyframes go{{from{{transform:translate({px-x:g}px,{py-y:g}px)}}to{{transform:none}}}}.go{{animation:go .9s cubic-bezier(.5,0,.2,1) .7s backwards}}
@keyframes bob{{50%{{transform:translateY(-4px)}}}}.bob{{animation:bob 1.8s ease-in-out infinite}}.bob2{{animation:bob 1.4s ease-in-out infinite}}
@keyframes eyes{{0%,92%,100%{{transform:none}}96%{{transform:scaleY(.1)}}}}.eyes{{transform-box:fill-box;transform-origin:center;animation:eyes 3.6s infinite}}
@keyframes wave{{50%{{transform:rotate(22deg)}}}}.wave{{transform-origin:17px -19px;animation:wave .7s ease-in-out infinite}}
@keyframes glow{{50%{{fill:#f08f4f}}}}.glow{{animation:glow 1.8s ease-in-out infinite}}@keyframes spot{{50%{{transform:scale(1.15)}}}}.spot{{animation:spot 1.8s ease-in-out infinite}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><radialGradient id="sky" gradientUnits="userSpaceOnUse" cx="820" cy="230" r="640"><stop offset="0" stop-color="#5f4384"/><stop offset=".5" stop-color="#432f5c"/><stop offset="1" stop-color="#2b2135"/></radialGradient>
<radialGradient id="warm" gradientUnits="userSpaceOnUse" cx="100" cy="440" r="420"><stop offset="0" stop-color="#a8623c" stop-opacity=".6"/><stop offset="1" stop-color="#a8623c" stop-opacity="0"/></radialGradient>
<linearGradient id="wt" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b698e2"/><stop offset="1" stop-color="#8d70bb"/></linearGradient></defs>
<rect width="1200" height="460" rx="16" fill="url(#sky)"/><rect width="1200" height="460" rx="16" fill="url(#warm)"/>
<rect x="{OX-12}" y="{OY-10}" width="{COLS*W+24}" height="{ROWS*H+34}" rx="18" fill="#211a2c"/><rect x="{OX-12}" y="{OY-12}" width="{COLS*W+24}" height="{ROWS*H+24}" rx="18" fill="#332b47"/>
{"".join(floor)}
{"".join(r[2] for r in sorted(rows, key=lambda r: r[:2]))}
<g font-weight="700"><text x="60" y="112" font-size="66" letter-spacing="-3.500" fill="#f4efe8">Level {s["level"]}</text><text x="63" y="152" font-size="25" letter-spacing="-.6" fill="#f3b48a">Help the bot reach its friend</text>
<text x="63" y="222" font-size="40" fill="#f4efe8">{s["moves"]}</text><text x="183" y="222" font-size="40" fill="#f4efe8">{best}</text></g>
<g font-weight="500" font-size="20" fill="#d8cbe4"><text x="63" y="250">moves</text><text x="183" y="250">best</text></g>
<g transform="translate(120 424) scale(1.750)"><ellipse rx="22" ry="6" fill="#150f1d" opacity=".4"/><g class="bob">{BOT}</g></g>
<path d="M194 312h230a14 14 0 0 1 14 14v58a14 14 0 0 1 -14 14h-230a14 14 0 0 1 -14 -14v-14l-14 -10 14 -10v-24a14 14 0 0 1 14 -14z" fill="#f4efe8"/>
<g font-size="21" fill="#2c2036"><text x="198" y="348" font-weight="700">{note[0]}</text><text x="198" y="378" font-weight="500">{note[1]}</text></g>
</svg>'''


def render(s):
    OUT.mkdir(parents=True, exist_ok=True)
    # A new file name each turn, so nobody sees a cached board.
    name = f'board-{s["turn"]}.svg'
    for old in OUT.glob("board-*.svg"):
        old.unlink()
    (OUT / name).write_text(board(s), encoding="utf-8")
    text = README.read_text(encoding="utf-8")
    text = re.sub(r"board-\d+\.svg", name, text)
    log = " &nbsp;·&nbsp;\n".join(f'{ARROW[m["move"]]} <a href="https://github.com/{m["user"]}">{m["user"]}</a>'
                        + (" brought them together 💜" if m.get("won") else "") for m in s["log"]) or "none yet"
    text = re.sub(r"(<!-- LOG -->).*?(<!-- /LOG -->)", lambda m: f"{m[1]}\n{log}\n{m[2]}", text, flags=re.S)
    README.write_text(text, encoding="utf-8")


def fresh(num, turn=0, log=(), last=0):
    start = level(num)[0]
    return dict(level=num, pos=start, prev=start, moves=0, turn=turn, last_issue=last, log=list(log))


def move(s, name, user):
    """Return the new state and the reply for the player."""
    entry = {"user": user, "move": name}
    log = ([entry] + s["log"])[:5]
    if name == "reset":
        return fresh(s["level"], s["turn"] + 1, log, s["last_issue"]), "Level restarted."
    _, goal, walls, best = level(s["level"])
    pos = tuple(s["pos"])
    if name == "solver":
        # Breadth-first search picks the move on a shortest path to the flag.
        costs = {n: solve(slide(pos, d, walls, goal), goal, walls) for n, d in DIRS.items()}
        costs = {n: c for n, c in costs.items() if c is not None}
        if not costs:
            return s, "The solver found no way out from here. Restart the level."
        name = min(costs, key=costs.get)
    new = slide(pos, DIRS[name], walls, goal)
    if new == pos:
        return s, "The bot is blocked in that direction. Try another one."
    if new == goal:
        entry["won"] = True
        n = fresh(s["level"] + 1, s["turn"] + 1, log, s["last_issue"])
        return n, f'The bot reached its friend in {s["moves"] + 1} moves (best is {best}). Level {n["level"]} is ready.'
    return {**s, "pos": new, "prev": pos, "moves": s["moves"] + 1, "turn": s["turn"] + 1, "log": log}, "Move played."


def parse(title):
    m = re.fullmatch(r"move: ([a-z-]+)", title.strip())
    return m[1] if m and m[1] in ARROW else None


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def main(cmd):
    if cmd == "close":
        for num, reply in json.loads(DONE.read_text()):
            gh("issue", "close", str(num), "--comment", f"{reply} [Back to the board](https://github.com/{os.environ['OWNER']})")
        return
    s = json.loads(STATE.read_text()) if STATE.exists() else fresh(1)
    if cmd == "apply":
        issues = json.loads(gh("issue", "list", "--state", "open", "--limit", "100", "--json", "number,title,author"))
        handled = []
        for it in sorted(issues, key=lambda i: i["number"]):
            name, user = parse(it["title"]), it["author"]["login"]
            if not name:
                continue
            if it["number"] <= s["last_issue"] or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", user):
                handled.append([it["number"], "Nothing to do here."])
                continue
            s, reply = move(s, name, user)
            s["last_issue"] = it["number"]
            handled.append([it["number"], reply])
        DONE.write_text(json.dumps(handled))
    STATE.write_text(json.dumps(s, indent=1) + "\n")
    render(s)


if __name__ == "__main__":
    main(sys.argv[1])
