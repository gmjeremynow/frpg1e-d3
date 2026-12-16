"""Build data/*.json for the D3 Vault of the Drow module from src/*.py and the frpg1e system data."""
import json, os, sys, re, copy, hashlib, html
ROOT = os.path.dirname(os.path.abspath(__file__))
SYS = os.environ.get("FRPG1E_DATA", "/home/claude/frpg1e/data")
sys.path.insert(0, f"{ROOT}/src")
import d3, extra, actors as A_
MID = "frpg1e-d3"
SRC = "D3 Vault of the Drow"
FOLDER = "Vault of the Drow"
e = html.escape
PROBLEMS = []
def jload(n): return json.load(open(f"{SYS}/{n}"))
WEAPONS = {w["name"]: w for w in jload("weapons.json")}
MAGIC = {m["name"]: m for m in jload("magic-items.json")}
MONSTERS = {m["name"]: m for f in ("monsters-mm.json", "monsters-mm2.json", "monsters-ff.json") for m in jload(f)}

def uid(*parts):
    h = hashlib.sha1(("|".join(parts)).encode()).hexdigest()
    alpha = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    n = int(h, 16)
    return "".join(alpha[(n >> (6 * i)) % 62] for i in range(16))

def ul(xs): return "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>" if xs else ""

# ---------------------------------------------------------------- structure
PARTS = [  # (journal title, folder, intro pages, areas)
 ("D3 Vault: Introduction", "D3", d3.INTRO, None),
 ("D3 Vault: Passages and Encounter Areas", "D3", None, d3.AREAS_TUNNEL + d3.AREAS_Q249 + d3.AREAS_R247 + d3.AREAS_U248),
 ("D3 Vault: The Vault of the Drow", "D3", None, d3.AREAS_VAULT + d3.AREAS_TERRAIN),
 ("D3 Great Fane: Dungeon", "Great Fane", None, d3.AREAS_F0),
 ("D3 Great Fane: Level 1", "Great Fane", None, d3.AREAS_F1),
 ("D3 Great Fane: Level 2", "Great Fane", None, d3.AREAS_F2),
 ("D3 Great Fane: Level 3", "Great Fane", None, d3.AREAS_F3),
 ("D3 Great Fane: Level 4", "Great Fane", None, d3.AREAS_F4),
 ("D3 Great Fane: Level 5", "Great Fane", None, d3.AREAS_F5),
 ("D3 Creatures", "D3", d3.CREATURES, None),
]
ACTOR_ID, PAGE_ID, ENTRY_ID, ITEM_ID = {}, {}, {}, {}

def merged_actors():
    out = []
    for a in A_.ACTORS:
        b = copy.deepcopy(a); b["mod"] = "D3"; out.append(b)
    return out
ALL_ACTORS = merged_actors()

def assign_ids():
    for a in ALL_ACTORS: ACTOR_ID[a["n"]] = uid("actor", a["n"])
    for it in extra.ITEMS: ITEM_ID[it["n"]] = uid("item", it["n"])
    for title, key, intro, areas in PARTS:
        jid = uid("journal", title); ENTRY_ID[title] = jid
        for ar in areas or []:
            PAGE_ID[(ar["scene"], ar["id"])] = (jid, uid("page", title, ar["id"]), ar["title"])

def alink(n): return f"@UUID[Actor.{ACTOR_ID[n]}]{{{e(n)}}}" if n in ACTOR_ID else e(n)
def ilink(n): return f"@UUID[Item.{ITEM_ID[n]}]{{{e(n)}}}" if n in ITEM_ID else e(n)

AREA_RE = re.compile(r"(?<!up )\b(area|see|at|to|areas) (\d+[A-Za-z]?)\b(?![-%]| ?(?:feet|foot|miles?|hp|gp|pp|sp|ep|cp|rounds?|turns?|HD|inches|pounds|per|or|x|th|days?)\b)")
def linkify(text, key):
    if not key: return text
    def sub(m):
        k = (key, m.group(2))
        if k not in PAGE_ID: return m.group(0)
        j, p, t = PAGE_ID[k]
        return f"{m.group(1)} @UUID[JournalEntry.{j}.JournalEntryPage.{p}]{{{m.group(2)}}}"
    # only link "area N" when the sentence does not name another level/module
    return AREA_RE.sub(sub, text)

def safe_link(x, key):
    # Avoid linking references that point to other levels or modules.
    if re.search(r"G1-2-3|D1-2|\bG3\b|hex|level \d|Vault area|dungeon area", x): return e(x)
    return linkify(e(x), key)

# ---------------------------------------------------------------- actors
def monster(a):
    base = MONSTERS.get(a["mm"])
    if not base: PROBLEMS.append(f"MM {a['mm']}"); return None
    s = copy.deepcopy(base["system"])
    if a.get("hd"): s["hd"] = str(a["hd"])
    if a.get("hp") is not None:
        s["hp"] = {"value": a["hp"], "max": a["hp"]}; s["hpNoRoll"] = True
        s["hpNote"] = f"{SRC}: {a['hp']} hp for this individual; other members of the kind use the hit points listed in each area."
    else:
        s["hpNote"] = "Hit points for each creature are listed in its area page."
    if a.get("ac") is not None: s["ac"] = a["ac"]; s["acText"] = str(a["ac"])
    if a.get("att"): s["attacks"] = str(a["att"])
    if a.get("dmg"): s["damage"] = a["dmg"]
    if a.get("attackAs"):
        aa = a["attackAs"]
        s["attackAs"] = MONSTERS[aa]["system"]["hd"] if aa in MONSTERS else aa
    s["source"] = f"{base['system'].get('source', 'MM')}; {SRC}"
    notes = [e(x) for x in a.get("txt", [])]
    parts = []
    if notes: parts.append(f"<h3>In {SRC}</h3>" + ul(notes))
    parts.append(f"<h3>The 1e {e(base['name'])} ({e(base['system'].get('source', 'MM'))})</h3>" + base["system"].get("description", ""))
    s["description"] = "".join(parts)
    return {"_id": ACTOR_ID[a["n"]], "name": a["n"], "type": "monster", "img": base.get("img", "icons/svg/mystery-man.svg"),
            "folder": a["mod"], "system": s, "items": [], "prototypeToken": {"name": a["n"], "actorLink": False}}

def npc(a):
    ab = {"str": 10, "int": 10, "wis": 10, "dex": 10, "con": 10, "cha": 10}
    given = a.get("ab", {})
    ab.update(given)
    abilities = {k: {"value": v} for k, v in ab.items()}
    if a.get("strx"): abilities["str"]["pct"] = a["strx"]
    bio = list(a.get("bio", []))
    missing = [k for k in ("str", "int", "wis", "dex", "con", "cha") if k not in given]
    if missing: bio.append(f"{SRC} gives no score for {', '.join(m.upper() for m in missing)}; the sheet shows 10.")
    hpv = a.get("hp") or 0
    hp = {"value": hpv, "max": a.get("hpmax") or hpv}
    return {"_id": ACTOR_ID[a["n"]], "name": a["n"], "type": "npc", "img": "icons/svg/mystery-man.svg", "folder": a["mod"],
            "system": {"abilities": abilities,
                       "details": {"race": a.get("race", "human"), "alignment": a.get("al", ""), "deity": "",
                                   "biography": ul([e(x) for x in bio]) + f'<p class="item-ref">{SRC}</p>'},
                       "classes": [{"key": k, "level": l, "xp": 0, "matrix": "", "save": "", "hitDie": 0} for k, l in a["cls"]],
                       "hp": hp, "ac": {"misc": 0, "override": a["ac"]}, "npc": {"role": "enemy" if "Evil" in a.get("al", "") else "independent"}},
            "items": [], "prototypeToken": {"name": a["n"], "actorLink": True}}

# ---------------------------------------------------------------- items
def roll(label, kind, formula):
    return {"label": label, "kind": kind, "formula": formula, "save": "", "each": "", "fn": "", "charges": 0, "note": "", "mode": "",
            "x": "", "choices": [], "table": {"formula": "", "rows": []}}

def items():
    out = []
    for it in extra.ITEMS:
        desc = ul([e(x) for x in it["fx"]]) + f'<p class="item-ref">{SRC}, {e(it["mod"])}</p>'
        rolls = [roll(*r) for r in it.get("rolls", [])]
        if it.get("type", "magic") == "weapon":
            d = copy.deepcopy(WEAPONS[it["base"]]); d.pop("_id", None)
            d["system"].update(magic={"hit": it["hit"], "dmg": it["dmg"], "vs": []}, description=desc, source="D3", rolls=rolls, equipped=False)
        else:
            d = {"type": "magic", "img": "icons/svg/item-bag.svg",
                 "system": {"source": "D3", "xp": "", "gpValue": "", "category": it.get("cat", "misc"), "usable": "", "description": desc, "rolls": rolls,
                            "quantity": 1, "weight": 0, "weightSource": "unspecified"}}
        d["name"] = it["n"]; d["_id"] = ITEM_ID[it["n"]]; d["folder"] = "Items"
        out.append(d)
    for sp in extra.SPELLS:
        out.append({"_id": uid("spell", sp["n"]), "name": sp["n"], "type": "spell", "img": "icons/svg/book.svg", "folder": "Items",
                    "system": {"list": "magicuser", "level": sp["level"], "school": sp["school"], "reversible": False, "components": sp["comp"],
                               "range": sp["range"], "castingTime": sp["ct"], "duration": sp["dur"], "save": sp["save"], "aoe": sp["aoe"],
                               "description": ul([e(x) for x in sp["desc"]]) + f'<p class="item-ref">{SRC}, New Spells</p>', "source": "D3", "rolls": []}})
    return out

# ---------------------------------------------------------------- journals
def page(pid, name, content, sort):
    return {"_id": pid, "name": name, "type": "text", "title": {"show": True, "level": 1}, "text": {"format": 1, "content": content.strip()}, "sort": sort}

def area_html(ar, key):
    parts = [ul([safe_link(x, key) for x in ar["gm"]])]
    if ar.get("actors"):
        for n in ar["actors"]:
            if n not in ACTOR_ID: PROBLEMS.append(f"{key} {ar['id']} actor {n}")
        parts.append("<p><strong>Actors:</strong> " + ", ".join(alink(n) for n in ar["actors"]) + "</p>")
    if ar.get("items"):
        for n in ar["items"]:
            if n not in ITEM_ID: PROBLEMS.append(f"{key} {ar['id']} item {n}")
        parts.append("<p><strong>Items:</strong> " + ", ".join(ilink(n) for n in ar["items"]) + "</p>")
    return "".join(parts)

def journals():
    out = []
    for title, key, intro, areas in PARTS:
        jid = ENTRY_ID[title]; ps, sort = [], 100000
        mod = key
        for name, paras in intro or []:
            ps.append(page(uid("page", title, name), name, ul([e(x) for x in paras]), sort)); sort += 100000
        for ar in areas or []:
            j, pid, t = PAGE_ID[(ar["scene"], ar["id"])]
            name = f"{ar['id']}. {t}" if ar["id"][0].isdigit() else t
            ps.append(page(pid, name, area_html(ar, ar["scene"]), sort)); sort += 100000
        out.append({"_id": jid, "name": title, "folder": mod, "pages": ps})
    return out

# ---------------------------------------------------------------- tables
def tables():
    out = []
    for name, formula, rows, desc in d3.TABLES:
        res = [{"_id": uid("result", name, str(lo)), "type": "text", "text": e(t), "description": e(t), "range": [lo, hi], "weight": hi - lo + 1,
                "img": "icons/svg/d20-black.svg"} for lo, hi, t in rows]
        out.append({"_id": uid("table", name), "name": name, "formula": formula, "replacement": True, "displayRoll": True,
                    "folder": "D3", "description": f"<p>{e(desc)}</p>", "results": res})
    return out

if __name__ == "__main__":
    assign_ids()
    actors = [a for a in (npc(x) if x.get("npc") else monster(x) for x in ALL_ACTORS) if a]
    js, tb, it = journals(), tables(), items()
    os.makedirs(f"{ROOT}/data", exist_ok=True)
    for name, data in (("actors", actors), ("journals", js), ("tables", tb), ("items", it)):
        json.dump(data, open(f"{ROOT}/data/{name}.json", "w"), ensure_ascii=False, indent=0)
    json.dump({"pages": {f"{k[0]}|{k[1]}": list(v) for k, v in PAGE_ID.items()}}, open(f"{ROOT}/data/ids.json", "w"), indent=0)
    print(len(actors), "actors,", sum(len(j["pages"]) for j in js), "pages,", len(tb), "tables,", len(it), "items")
    for p in sorted(set(PROBLEMS)): print("PROBLEM", p)
