"""Build data/scenes.json and maps/*.webp. Usage: python3 tools/build_scenes.py MAPDIR WALLDIR [--no-images]"""
import json, os, sys
import cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from build import uid
MID = "frpg1e-d3"
mapdir, walldir = sys.argv[1], sys.argv[2]
MAPDIRS = [mapdir, "/home/claude/d3/vmaps"]
images = "--no-images" not in sys.argv
def sc(k, pts): return {a: (round(x * k), round(y * k)) for a, (x, y) in pts.items()}
PINS = {
 "fane0": sc(1.928, {"1": (850, 500), "2": (900, 950), "3": (875, 1290), "4": (560, 980), "5": (230, 1010), "6": (240, 520), "7": (600, 640)}),
 "fane1": sc(2.465, {"1": (608, 1190), "2": (608, 880), "3": (425, 775), "4": (790, 775), "5": (250, 920), "6": (970, 920), "7": (420, 640), "8": (800, 640),
                     "9": (225, 640), "10": (995, 640), "11": (608, 300), "12": (420, 460), "13": (790, 460), "14": (608, 130), "15": (230, 440), "16": (990, 440),
                     "17": (230, 220), "18": (990, 220)}),
 "fane2": sc(1.9286, {"About": (470, 330), "1": (350, 770), "2": (350, 925), "3": (350, 1085), "4": (620, 1060), "5": (780, 1060), "6": (935, 1060), "7": (1090, 1060),
                      "8": (1050, 775), "9": (1050, 620), "10": (1050, 465), "11": (1050, 310), "12": (775, 350), "13": (850, 560)}),
 "fane3": sc(1.9286, {"About": (700, 600), "1": (940, 900), "2": (790, 930), "3": (560, 930), "4": (520, 720), "5": (560, 460), "6": (790, 460), "7": (940, 500)}),
 "fane4": sc(1.9286, {"About": (700, 460), "1": (700, 850), "2": (540, 700), "3": (860, 680)}),
 "fane5": sc(1.9286, {"About": (700, 545), "1": (780, 650), "2": (620, 770), "3": (745, 820), "4": (815, 820)}),
 "enc7": {"Q249": (643, 1285), "Barracks": (1870, 500), "Commanders": (1125, 257)},
 "enc8": {"R247": (643, 643), "Statue": (1044, 1141), "Lair": (1044, 1285)},
 "enc9": {"U248": (1050, 900), "1": (180, 600), "2": (315, 255), "E": (690, 255), "3": (1185, 210), "4": (1875, 750), "5": (1905, 1500), "6": (1245, 1590), "7": (840, 1620), "8": (360, 1620)},
 "tunnels": {"Passages": (2476, 2830), "Side Rooms": (2075, 1274), "Side Rooms ": (2783, 1274), "Secondary": (1368, 3302), "Tertiary": (519, 1887)},
}
PINS.update({
 "vault": {'1': (4480, 5700, 'vault|1'), '2': (4518, 4434, 'vault|2'), '3': (3176, 5608, 'vault|3'), '4': (2035, 4404, 'vault|4'), '5': (1876, 4835, 'vault|5'), 'B': (4103, 5655, 'vault|B'), 'T': (3301, 5032, 'vault|T'), '6a': (5260, 5525, 'vault|6'), '6b': (5971, 5281, 'vault|6'), '6c': (7266, 5549, 'vault|6'), '6d': (6979, 4391, 'vault|6'), '6e': (6806, 3292, 'vault|6'), '6f': (5656, 2954, 'vault|6'), '6g': (5658, 4123, 'vault|6'), '6h': (3565, 3499, 'vault|6'), '6i': (2423, 2655, 'vault|6'), '6j': (4209, 2590, 'vault|6'), '6k': (2554, 1055, 'vault|6'), '6l': (1406, 1885, 'vault|6'), '6m': (1578, 3316, 'vault|6'), '6n': (704, 2801, 'vault|6'), '6o': (3412, 1909, 'vault|6'), '6p': (982, 784, 'vault|6'), '7': (6806, 2296, 'vault|7'), '8': (4924, 1675, 'vault|8'), '9': (4907, 1372, 'vault|9'), '10': (5352, 951, 'vault|10'), '11': (5783, 1036, 'vault|11'), '12': (5777, 545, 'vault|12'), '13': (5207, 538, 'vault|13'), '14': (4912, 693, 'vault|14'), '15': (4480, 616, 'vault|15'), '16': (4627, 199, 'vault|16'), '17': (3835, 334, 'vault|17'), '18': (7066, 481, 'vault|18'), '19': (7229, 750, 'vault|19'), '20': (7800, 1380, 'vault|20'), 'About': (3300, 3200, 'vault|About')},
 "wallroad": {"4": (1370, 790, "vault|4")},
 "docks": {"20": (1200, 1150, "vault|20")},
 "road": {"Road": (1400, 1400, "road|Road")},
 "river": {"River": (1400, 1500, "river|River")},
 "forest": {"Forest": (1300, 1250, "forest|Forest")},
})
GRID = {"vault": (152, 240, "yd"), "wallroad": (140, 10, "ft"), "docks": (140, 10, "ft"), "road": (140, 10, "ft"), "river": (140, 10, "ft"), "forest": (140, 10, "ft")}
TARGET = {"tunnels": lambda k: "Side Rooms" if k.startswith("Side") else "Passages"}
LABEL = {"tunnels": {"Passages": "Primary Passage", "Secondary": "Secondary Passage", "Tertiary": "Tertiary Passage", "Side Rooms": "Side Room", "Side Rooms ": "Side Room"},
         "enc7": {"Commanders": "Commanders", "Barracks": "Barracks"}, "enc8": {"Lair": "Secret Stair", "Statue": "Statue"}}
SCENES = [  # key, name, folder
 ("tunnels", "D3 Passage Sections", "D3"),
 ("enc7", "D3 Encounter Area Q249 (Piece VII)", "D3"),
 ("enc8", "D3 Encounter Area R247 (Piece VIII)", "D3"),
 ("enc9", "D3 Encounter Area U248 (Piece IX)", "D3"),
 ("vault", "D3 The Vault of the Drow", "D3"),
 ("wallroad", "D3 Vault: Towered Wall and Road", "D3"),
 ("road", "D3 Vault: Road", "D3"),
 ("river", "D3 Vault: River", "D3"),
 ("forest", "D3 Vault: Fungi Forest", "D3"),
 ("docks", "D3 Vault: Wharf and Galleys", "D3"),
 ("fane0", "Great Fane of Lolth: Dungeon", "Great Fane"),
 ("fane1", "Great Fane of Lolth: Level 1", "Great Fane"),
 ("fane2", "Great Fane of Lolth: Level 2", "Great Fane"),
 ("fane3", "Great Fane of Lolth: Level 3", "Great Fane"),
 ("fane4", "Great Fane of Lolth: Level 4", "Great Fane"),
 ("fane5", "Great Fane of Lolth: Level 5", "Great Fane"),
]
pages = json.load(open(f"{ROOT}/data/ids.json"))["pages"]
TH = {"light": None, "sight": None, "sound": None, "attenuation": False}
def W(**k): return {"light": 20, "move": 20, "sight": 20, "sound": 20, "dir": 0, "door": 0, "ds": 0, "threshold": dict(TH), **k}
KIND = {"door": dict(door=1), "secret": dict(door=2), "locked": dict(door=1, ds=2), "bars": dict(light=0, sight=0, sound=0)}
out, report = [], []
os.makedirs(f"{ROOT}/maps", exist_ok=True)
for key, name, folder in SCENES:
    src = next(f"{d}/{key}.jpg" for d in MAPDIRS if os.path.exists(f"{d}/{key}.jpg"))
    im = cv2.imread(src); H, Wd = im.shape[:2]
    if images and not os.path.exists(f"{ROOT}/maps/{key}.webp"): cv2.imwrite(f"{ROOT}/maps/{key}.webp", im, [cv2.IMWRITE_WEBP_QUALITY, 82])
    w = json.load(open(f"{walldir}/walls_{key}.json")); assert (w["w"], w["h"]) == (Wd, H), key
    walls = [W(_id=uid("wall", key, str(i)), c=[round(v) for v in s[:4]]) for i, s in enumerate(w["walls"])]
    for i, d in enumerate(w["doors"]): walls.append(W(_id=uid("door", key, str(i)), c=[round(v) for v in d["c"]], **KIND[d["kind"]]))
    notes = []
    for label, v in PINS[key].items():
        x, y = v[0], v[1]
        ref = v[2] if len(v) > 2 else f"{key}|{TARGET.get(key, lambda k: k)(label)}"
        jid, pid, title = pages[ref]
        text = LABEL.get(key, {}).get(label) or (label if (label[0].isdigit() or len(label) <= 4) else title)
        notes.append({"_id": uid("note", key, label), "entryId": jid, "pageId": pid, "x": x, "y": y, "text": text,
                      "fontSize": 32 if key != "vault" else 80, "iconSize": 80 if key != "vault" else 160, "texture": {"src": "icons/svg/book.svg", "tint": "#ffb000"}, "textAnchor": 1, "global": False})
    report.append(f"{key}: {len(w['walls'])} walls, {len(w['doors'])} doors, {len(notes)} pins")
    lid = uid("level", key)
    out.append({"_id": uid("scene", key), "name": name, "folder": folder, "navigation": False, "navName": "",
                "width": Wd, "height": H, "padding": 0.1, "backgroundColor": "#000000",
                "levels": [{"_id": lid, "name": "Map", "sort": 0, "background": {"src": f"modules/{MID}/maps/{key}.webp"}}],
                "initialLevel": lid,
                "grid": {"type": 1, "size": GRID.get(key, (150,))[0], "distance": GRID.get(key, (150, 10))[1], "units": GRID.get(key, (150, 10, "ft"))[2], "style": "solidLines", "thickness": 1, "color": "#000000", "alpha": 0.15 if key != "vault" else 0},
                "tokenVision": True, "environment": {"globalLight": {"enabled": False}, "darknessLevel": 1},
                "walls": walls, "notes": notes, "flags": {MID: {"source": "color battle maps supplied by Jeremy; walls traced"}}})
json.dump(out, open(f"{ROOT}/data/scenes.json", "w"), ensure_ascii=False)
print("\n".join(report))
