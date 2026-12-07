"""Golbary (golbary.co.il), women only. Collected from Einat's computer: the shop refuses the server (see local.py).
Golbary keeps long- and short-sleeve lists of its shirts, so the sleeve is taken from them before any description is read."""
import time
from idus import run, parse, describe
from common import get
from details import SLEEVE_PATHS
BASE = "https://www.golbary.co.il"
CATS = {
  "קולקציה/חולצות": ("women", ["top"]), "סריגים": ("women", ["top", "knit"]),
  "קולקציה/מכנסיים-ואוברולים": ("women", ["bottom", "long"]), "denim-colletion": ("women", ["bottom", "long"]),
  "קולקציה/שמלות-וחצאיות": ("women", ["dress"]), "קולקציה/מעילים": ("women", ["coat"]), "קולקציה/עליונים": ("women", ["jacket"]),
  "אקססוריז/תיקים_וארנקים/תיקים": ("women", ["acc", "bag"]), "אקססוריז/חגורות": ("women", ["acc", "belt"]),
}
SLEEVES = {"קולקציה/חולצות/שרוול-ארוך": "sllong", "קולקציה/חולצות/שרוול-קצר": "slshort"}

def key(url):
    """The product code at the end of the address; the folder before it changes with the list it was read from."""
    return url.rstrip("/").rsplit("/", 1)[-1]

def collect(log):
    items = run("golbary", BASE, CATS, log)
    sleeve = {}
    for path, sl in SLEEVES.items():
        for p in range(1, 40):
            try: rows = parse(get(f"{BASE}/{path}?p={p}", accept="text/html").decode("utf-8", "replace"), BASE)
            except Exception as ex: log(f"golbary {path} p{p}: {ex}"); break
            fresh = [r for r in rows if key(r["url"]) not in sleeve]
            if not fresh: break
            for r in fresh: sleeve[key(r["url"])] = sl
            time.sleep(0.5)
    n = 0
    for it in items:
        if it["p"] in SLEEVE_PATHS and key(it["u"]) in sleeve: it["p"] += "/" + sleeve[key(it["u"])]; n += 1
    log(f"golbary: sleeve from the shop's lists for {n} items ({len(sleeve)} listed)")
    return items
