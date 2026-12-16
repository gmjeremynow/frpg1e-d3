"""Walls from the thin light outlines drawn along wall edges on architectural battle maps.
Doors: cream bars across wall gaps (door line along the bar, plus short caps at both bar ends).
Usage: line_walls.py IMG OUT.json PREV.jpg [--rect x0,y0,x1,y1] [--clear ...] [--anyangle] [--door x0,y0,x1,y1,kind] [--nodoor x,y] [--line x0,y0,x1,y1]"""
import json, math, argparse, cv2, numpy as np
ap = argparse.ArgumentParser()
ap.add_argument("img"); ap.add_argument("out"); ap.add_argument("prev")
ap.add_argument("--rect", action="append", default=[]); ap.add_argument("--clear", action="append", default=[])
ap.add_argument("--anyangle", action="store_true"); ap.add_argument("--th", type=int, default=35)
ap.add_argument("--minlen", type=int, default=40)
ap.add_argument("--g", type=float, default=150)
ap.add_argument("--door", action="append", default=[]); ap.add_argument("--nodoor", action="append", default=[])
ap.add_argument("--line", action="append", default=[]); ap.add_argument("--cutdoor", action="append", default=[], help="x0,y0,x1,y1,kind: cut walls in rect, door along long axis, caps at ends"); ap.add_argument("--cut", action="append", default=[])
ap.add_argument("--noauto", action="store_true"); ap.add_argument("--vdark", type=int, default=58)
A = ap.parse_args(); g = A.g
doors = []
im = cv2.imread(A.img); H, W = im.shape[:2]
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
roi = np.zeros((H, W), np.uint8)
if A.rect:
    for r in A.rect:
        x0, y0, x1, y1 = map(int, r.split(",")); roi[y0:y1, x0:x1] = 1
else: roi[:] = 1
for r in A.clear:
    x0, y0, x1, y1 = map(int, r.split(",")); roi[y0:y1, x0:x1] = 0
th = cv2.morphologyEx(hsv[..., 2], cv2.MORPH_TOPHAT, np.ones((9, 9), np.uint8))
L = ((th > A.th) & (hsv[..., 1] < 70)).astype(np.uint8) & roi
L = cv2.morphologyEx(L, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(L, 8)
keep = np.zeros(n, bool)
for i in range(1, n):
    x, y, w, h, a = st[i]
    if max(w, h) >= A.minlen: keep[i] = True
L = keep[lab].astype(np.uint8)
segs = cv2.HoughLinesP(L * 255, 1, np.pi / 360, 25, minLineLength=A.minlen * 0.6, maxLineGap=6)
segs = [] if segs is None else [tuple(int(v) for v in s.reshape(-1)[:4]) for s in segs]
# snap and merge
groups = {}
for x0, y0, x1, y1 in segs:
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180
    if not A.anyangle:
        snap = min((0, 45, 90, 135, 180), key=lambda a: abs(ang - a))
        if abs(ang - snap) > 6: continue
        snap %= 180
    else:
        snap = round(ang / 3) * 3 % 180
    t = math.radians(snap); dx, dy = math.cos(t), math.sin(t); nx, ny = -dy, dx
    rho = ((x0 + x1) / 2) * nx + ((y0 + y1) / 2) * ny
    a0, a1 = sorted((x0 * dx + y0 * dy, x1 * dx + y1 * dy))
    groups.setdefault(snap, []).append([rho, a0, a1])
walls = []
for snap, items in groups.items():
    t = math.radians(snap); dx, dy = math.cos(t), math.sin(t); nx, ny = -dy, dx
    items.sort()
    clusters = []
    for it in items:
        if clusters and abs(it[0] - clusters[-1][-1][0]) <= 4: clusters[-1].append(it)
        else: clusters.append([it])
    for cl in clusters:
        rho = sum(i[0] * (i[2] - i[1]) for i in cl) / max(1e-6, sum(i[2] - i[1] for i in cl))
        iv = sorted([i[1], i[2]] for i in cl); merged = []
        for a, b in iv:
            if merged and a <= merged[-1][1] + 10: merged[-1][1] = max(merged[-1][1], b)
            else: merged.append([a, b])
        for a, b in merged:
            if b - a < A.minlen * 0.6: continue
            p0 = (a * dx + rho * nx, a * dy + rho * ny); p1 = (b * dx + rho * nx, b * dy + rho * ny)
            walls.append([round(p0[0]), round(p0[1]), round(p1[0]), round(p1[1])])
# keep only outline segments that run along a dark wall band on one side
Vb = cv2.blur(hsv[..., 2], (5, 5)); Sb = cv2.blur(hsv[..., 1], (5, 5))
dark = ((Vb < A.vdark) & (Sb < 60)) | (Vb < 25)
def side_ok(w):
    x0, y0, x1, y1 = w; Lw = math.hypot(x1 - x0, y1 - y0)
    if Lw < 1: return False
    nx, ny = -(y1 - y0) / Lw, (x1 - x0) / Lw; fr = []
    for sgn in (1, -1):
        c = t = 0
        for k in range(12):
            u = (k + 0.5) / 12; px, py = x0 + (x1 - x0) * u + sgn * nx * 12, y0 + (y1 - y0) * u + sgn * ny * 12
            ix, iy = int(px), int(py)
            if 0 <= ix < W and 0 <= iy < H: t += 1; c += dark[iy, ix]
        fr.append(c / max(1, t))
    return max(fr) >= 0.6
walls = [w for w in walls if side_ok(w)]
# windows: pale grey bars in wall bands become walls along the bar plus caps
wm = ((ss_ := hsv[..., 1]) < 45) & (hsv[..., 2] >= 95) & (hsv[..., 2] <= 190)
wm = cv2.morphologyEx(wm.astype(np.uint8) & roi, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
n2, lab2, st2, _ = cv2.connectedComponentsWithStats(wm, 8)
for i in range(1, n2):
    x, y, w, h, a = map(int, st2[i]); Lx, Sx = max(w, h), min(w, h)
    if not (0.15 * g <= Lx <= 0.6 * g and 0.12 * g <= Sx <= 0.36 * g and a > 0.7 * w * h): continue
    nb = dark[max(0, y - 20):y + h + 20, max(0, x - 20):x + w + 20].mean()
    if nb < 0.25: continue
    if A.rect:
        cx, cy = x + w / 2, y + h / 2
        if not any(min(abs(cx - rx0), abs(cx - rx1), abs(cy - ry0), abs(cy - ry1)) < 0.45 * g for rx0, ry0, rx1, ry1 in (map(int, r.split(",")) for r in A.rect)): continue
    walls += [[x, y, x + w, y], [x, y + h, x + w, y + h], [x, y, x, y + h], [x + w, y, x + w, y + h]]
def cut(walls, x0, y0, x1, y1):
    out = []
    for w in walls:
        a, b, c, d = w
        if a == c and x0 <= a <= x1 or b == d and y0 <= b <= y1 or (abs(a - c) <= 2 and x0 <= a <= x1) or (abs(b - d) <= 2 and y0 <= b <= y1):
            if abs(a - c) <= 2:  # vertical
                lo, hi = sorted((b, d))
                if hi <= y0 or lo >= y1: out.append(w); continue
                if lo < y0: out.append([a, lo, a, y0])
                if hi > y1: out.append([a, y1, a, hi])
                continue
            if abs(b - d) <= 2:
                lo, hi = sorted((a, c))
                if hi <= x0 or lo >= x1: out.append(w); continue
                if lo < x0: out.append([lo, b, x0, b])
                if hi > x1: out.append([x1, b, hi, b])
                continue
        out.append(w)
    return out
for r in A.cut:
    walls = cut(walls, *map(int, r.split(",")))
for r in A.cutdoor:
    *v, k = r.split(","); x0, y0, x1, y1 = map(int, v)
    walls = cut(walls, x0, y0, x1, y1)
    if y1 - y0 > x1 - x0:
        cx = (x0 + x1) // 2; doors.append({"c": [cx, y0, cx, y1], "kind": k}); walls += [[x0, y0, x1, y0], [x0, y1, x1, y1]]
    else:
        cy = (y0 + y1) // 2; doors.append({"c": [x0, cy, x1, cy], "kind": k}); walls += [[x0, y0, x0, y1], [x1, y0, x1, y1]]
for l in A.line:
    v = list(map(int, l.split(",")))
    for i in range(0, len(v) - 2, 2): walls.append(v[i:i + 4])
# doors
hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
dm = ((hh >= 8) & (hh <= 32) & (ss >= 35) & (ss <= 120) & (vv >= 150)).astype(np.uint8) & roi
dm = cv2.morphologyEx(dm, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(dm, 8)
if not A.noauto:
    for i in range(1, n):
        x, y, w, h, a = map(int, st[i]); Lx, Sx = max(w, h), min(w, h)
        if not (0.2 * g <= Lx <= 1.1 * g and 0.1 * g <= Sx <= 0.4 * g and a > 0.6 * w * h): continue
        cx, cy = x + w / 2, y + h / 2
        e = 14
        if w >= h: ends = (dark[y:y + h, max(0, x - e):x].mean(), dark[y:y + h, x + w:x + w + e].mean())
        else: ends = (dark[max(0, y - e):y, x:x + w].mean(), dark[y + h:y + h + e, x:x + w].mean())
        if min(ends) < 0.3: continue
        if any(abs(cx - a) < 0.6 * g and abs(cy - b) < 0.6 * g for a, b in (map(int, s.split(",")) for s in A.nodoor)): continue
        if w >= h:
            doors.append({"c": [x, y + h // 2, x + w, y + h // 2], "kind": "door"})
            walls += [[x, y - 3, x, y + h + 3], [x + w, y - 3, x + w, y + h + 3]]
        else:
            doors.append({"c": [x + w // 2, y, x + w // 2, y + h], "kind": "door"})
            walls += [[x - 3, y, x + w + 3, y], [x - 3, y + h, x + w + 3, y + h]]
for d in A.door:
    *c, k = d.split(","); doors.append({"c": list(map(int, c)), "kind": k})
json.dump({"w": W, "h": H, "walls": walls, "doors": doors}, open(A.out, "w"))
p = im.copy()
for s in walls: cv2.line(p, (s[0], s[1]), (s[2], s[3]), (0, 255, 255), 6)
for d in doors: cv2.line(p, tuple(d["c"][:2]), tuple(d["c"][2:]), (255, 0, 255) if d["kind"] == "door" else (0, 0, 255), 14)
cv2.imwrite(A.prev, cv2.resize(p, (1500, int(1500 * H / W))))
print(A.img, len(walls), "walls", len(doors), "doors")
