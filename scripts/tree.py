"""Print the category trees of the Inditex shops, to see where a season's sale sits. Usage: tree.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
from common import get_json
import inditex, massimodutti as md

def show(cs, depth, limit):
    for c in cs:
        print("  " * depth + f"{c.get('id')} {c.get('viewCategoryId') or c.get('redirectCategoryId') or ''} [{c.get('key')}] {c.get('name')}", flush=True)
        if depth < limit: show(c.get("subcategories") or [], depth + 1, limit)
print("##### zara")
for sec in get_json("https://www.zara.com/il/en/categories?ajax=true")["categories"]:
    if sec.get("name") in ("WOMAN", "MAN"): show([sec], 0, 4)
print("##### massimodutti")
show(get_json(f"{md.API}/2/catalog/store/{md.STORE}/{md.CATALOG}/category?languageId=-1&typeCatalog=1&appId=1")["categories"], 0, 4)
for sid, cfg in inditex.SHOPS.items():
    print("#####", sid)
    show(get_json(f"https://www.{cfg['host']}.com/itxrest/2/catalog/store/{cfg['store']}/{cfg['catalog']}/category?languageId=-1&typeCatalog=1&appId=1")["categories"], 0, 4)
