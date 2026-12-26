"""The season's sale in the Inditex shops. When a sale starts, the reduced items leave the regular lists for a section of their own
(REBAJAS / SALES), whose category keys change from season to season. So the section is found by its key's look, and each category
in it is placed by the garment word in its key. A name that states the garment still wins over this (see merge in each shop)."""
import re

ROOT = re.compile(r"REBAJAS|^SALES_", re.I)
NOT_ROOT = re.compile(r"DIVIDER|LANDING|HIDDEN|SEO|CREATIVIDAD|TEST", re.I)
# personal picks, sizes, the "from 40%" mixes, teens and what the portal does not carry
SKIP = re.compile(r"SPECIAL|PERSONAL|FORYOU|SIZE|TALLA|UP_TO|DESDE|TEEN|SPORT|STWD|TOTAL_LOOK|BAÑO|SWIM|LINGERIE|BRIEF|SOCK|BRAS\b|LEGGING"
                  r"|JEWEL|BISUTERIA|SUNGLASS|HATS|SCARVES|GLOVES|BEANIES|PANUELO|MONEDERO|WALLETS$|TIES$|PYJAMA|PERFU|DIVIDER", re.I)
ALL = re.compile(r"^(ROPA_|_)*(ROPA_)?(VER_?TODO|VIEW_ALL|TODO)", re.I)
L = ["bottom", "long"]
RULES = [(r"BAGS_ACCESS", None), (r"JEANS?|PANTALON|TROUSERS", L), (r"(FALDAS?|SKIRTS?).*SHORTS?|SHORTS?.*SKIRTS?", None), (r"BERMUDAS?|SHORTS", ["bottom", "short"]),
         (r"VESTIDOS?.*FALDAS?", None), (r"VESTIDOS?|DRESSES", ["dress"]), (r"FALDAS?|SKIRTS", ["bottom", "skirt"]),
         (r"BLAZERS_OVERSHIRTS$", None), (r"OVERSHIRTS", ["top", "shirt"]), (r"BLAZERS?|AMERICANAS", ["jacket", "blazer"]),
         (r"CAMISETAS.*(CAMISAS|TOPS)|T.SHIRTS_TOPS", ["top"]), (r"CAMISETAS|T.SHIRTS", ["top", "tee"]), (r"POLO", ["top", "polo"]),
         (r"PUNTO.*SUDADERAS", ["top"]), (r"SUDADERAS|SWEATSHIRTS", ["top", "hood"]), (r"PUNTO|JERSEIS|JUMPERS|KNITWEAR|CARDIGAN", ["top", "knit"]),
         (r"CAMISAS?|SHIRTS", ["top"]), (r"TOPS", ["top"]), (r"LEATHER_JACKETS", ["jacket", "jleather"]),
         (r"ABRIGOS_CHAQUETAS|JACKETS_TRENCH|CHAQUETAS?|CAZADORAS|JACKETS", ["jacket"]), (r"ABRIGOS|COATS", ["coat"]),
         (r"CALZADO|ZAPATOS|SHOES|FOOTWEAR", ["shoes"]), (r"BOLSOS|BAGS", ["acc", "bag"]), (r"CINTURON|BELTS", ["acc", "belt"]),
         (r"SUITS|TRAJES|LEATHER|ACCES", None)]

def key(c): return (c.get("key") or "").split("#")[0]

def place(k):
    """(found, path): path None means the item's own name must say what it is."""
    for rx, path in RULES:
        if re.search(rx, k, re.I): return True, path
    return False, None

def roots(tree, depth=2):
    for c in tree:
        k = key(c)
        if ROOT.search(k) and not NOT_ROOT.search(k) and len(c.get("subcategories") or []) >= 5: yield c
        elif depth > 1: yield from roots(c.get("subcategories") or [], depth - 1)

def targets(tree, g, fit):
    """Lists to read: (order, gender, category id, fallback path). Narrow lists come first, as in the regular sections.
    fit(key remainder, gender) gives the cut a sub-list of jeans or trousers stands for."""
    out = []
    for root in roots(tree):
        for c in root.get("subcategories") or []:
            k = key(c)
            if SKIP.search(k): continue
            tail = re.split(r"REBAJAS|REBA?_|EVENT|SALES_NEW_MENU", k)[-1].strip("_-")
            tail = re.sub(r"^PULL_(MUJER|HOMBRE)_", "", tail)
            if ALL.search(tail): continue
            ok, path = place(tail)
            if not ok: continue
            out.append((1, g, c.get("viewCategoryId") or c["id"], path))
            for s in c.get("subcategories") or []:
                sk = key(s)
                rest = sk[len(k):] if sk.startswith(k) else sk
                if SKIP.search(sk) or ALL.search(rest.strip("_-")): continue
                if path == L:
                    cut = fit(rest, g)
                    if cut: out.append((0, g, s.get("viewCategoryId") or s["id"], L + [cut]))
                elif path is None and rest != sk or path in (["jacket"], ["top"]):
                    ok2, p2 = place(rest)
                    if ok2 and p2 and p2 != path: out.append((0, g, s.get("viewCategoryId") or s["id"], p2))
    return out
