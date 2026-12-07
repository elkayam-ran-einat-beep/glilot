"""Sleeve length for shirts and heel height for women's boots and heels, read from the name, then the shop's description.
An item whose shop says nothing keeps its plain path; the page shows it under "לא צוין"."""
import html, json, os, re, time

SLEEVE_PATHS = {"top/tee", "top/blouse", "top/shirt"}
HEEL_PATHS = {"shoes/boots", "shoes/heels"}

def wants(path):
    """Whether the collector should keep the shop's description for this item ("_d")."""
    p = "/".join(path) if isinstance(path, (list, tuple)) else path
    return p == "bottom/long" or p in SLEEVE_PATHS or p in HEEL_PATHS

def clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(text or "")))
    return re.sub(r"\s+", " ", text.replace("׳", "'").replace("״", '"').replace("”", '"').replace("&quot;", '"'))

H = r"(?<![א-ת])[ובהלמשכ]{0,2}"
SLEEVE_LONG = re.compile(H + r"שרוול(?:ים)?\s+ארו[כך]|" + H + r"ארו[כך](?:ת|י)\s+שרוול|" + H + r"שרוול(?:ים|י)?\s+(?:באורך\s+)?3/4|"
                         r"שלושת\s+רבעי|\blong[- ]sleeve|\bLS\b|\blongsleeve|3/4[- ]sleeve|three[- ]quarter[- ]sleeve|"
                         + H + r"(?:טי\s*שירט|טישירט|טי)\s+ארו[כך]|חולצת\s+טי\s+ארוכה", re.I)
SLEEVE_SHORT = re.compile(H + r"שרוול(?:ים)?\s+קצר|" + H + r"קצר(?:ת|י)\s+שרוול|(?:ללא|בלי)\s+שרוול|" + H + r"שרוול(?:י)?\s+כנף|"
                          r"\bshort[- ]sleeve|\bsleeveless\b|\bcap[- ]sleeve", re.I)

def sleeve(text):
    """"long", "short" or None. When both are said (a set, or a description of the whole range), say nothing."""
    t = clean(text)
    lo, sh = SLEEVE_LONG.search(t), SLEEVE_SHORT.search(t)
    if lo and not sh: return "sllong"
    if sh and not lo: return "slshort"
    return None

CM = r"(\d+(?:[.,]\d+)?)\s*(?:ס\"מ|ס'מ|סמ|ס\.מ|cm)"
NUM = r"(\d+(?:[.,]\d+)?)(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?\s*(?:ס\"מ|ס'מ|סמ|ס\.מ|cm)"   # "6-8 ס"מ" counts as its first number
HEEL_CM = re.compile(r"(?:גובה\s*(?:ה)?עקב|heel(?:\s*height)?|עקב(?:ים)?(?:\s+[א-ת]+){0,2}\s+(?:בגובה(?:\s+של)?|של)|גובה\s*(?:ה)?(?:פלטפורמה|סוליה))\s*:?\s*" + NUM
                     + r"|" + r"(\d+(?:[.,]\d+)?)\s*(?:ס\"מ|ס'מ|סמ|cm)\s+(?:של\s+)?(?:עקב|heel)", re.I)
HEEL_HIGH = re.compile(H + r"עקב(?:ים)?\s+גבוה|\bhigh[- ]heel|סטילטו|\bstiletto", re.I)
HEEL_MID = re.compile(H + r"עקב(?:ים)?\s+(?:בינוני|ביניים)|\bmid[- ]heel", re.I)
HEEL_LOW = re.compile(r"קיטן|\bkitten|" + H + r"עקב(?:ים)?\s+(?:נמוך|קטן)|\blow[- ]heel|" + H + r"שטוח|\bflat\b|סוליה\s+שטוחה", re.I)

def bucket(cm):
    return "hlow" if cm <= 4 else "hmid" if cm < 8 else "hhigh"

def heel_cm(text):
    """The bucket of a stated height, or None. The heel's own height wins over the sole's or the platform's."""
    found = [(m.group(0), float((m.group(1) or m.group(2)).replace(",", "."))) for m in HEEL_CM.finditer(clean(text))]
    own = [cm for s, cm in found if "עקב" in s or "heel" in s.lower()]
    if own: return bucket(max(own))
    if found: return bucket(max(cm for _, cm in found))
    return None

def heel_words(text):
    """A guess from words alone ("עקב גבוה", "קיטן", "שטוח"), only when they point one way."""
    t = clean(text)
    hi, mid, lo = HEEL_HIGH.search(t), HEEL_MID.search(t), HEEL_LOW.search(t)
    if sum(bool(x) for x in (hi, mid, lo)) == 1: return "hhigh" if hi else "hmid" if mid else "hlow"
    return None

def heel(text):
    return heel_cm(text) or heel_words(text)

CUE = re.compile(r"שרוול|sleeve|עקב|heel|סולי|פלטפורמ|platform|שטוח|flat|קיטן|kitten|סטילטו|stiletto", re.I)

def snip(text):
    """Only the bits around sleeve and heel words, so the cache stays small."""
    t = clean(text)
    return " … ".join(t[max(0, m.start() - 40):m.end() + 40] for m in CUE.finditer(t))[:600]

def kind_of(it):
    if it["p"] in SLEEVE_PATHS: return "sleeve"
    if it["p"] in HEEL_PATHS and it["g"] == "women": return "heel"
    return None

def refine(items, module, store, out_dir, log, max_fetch=350):
    """Adds the sleeve or heel level to the path. Shops whose list carries no description are asked page by page
    (module.describe), at most max_fetch new pages a night; what was read is cached by address, so the rest fill in on later nights.
    Sleeve: the name first, then the description. Heel: a stated height (name, then description) before words (same order)."""
    cache_path = os.path.join(out_dir, f"details-{store}.json")
    cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}
    describe = getattr(module, "describe", None)
    fresh = {}
    stats = {"name": 0, "desc": 0, "guess": 0, "none": 0}
    budget = {"fetched": 0, "errors": 0}

    def description(it):
        desc = it.get("_d")
        if desc is not None or not describe: return desc or ""
        u = it["u"]
        if u in fresh: return fresh[u]
        if u in cache: fresh[u] = cache[u]; return fresh[u]
        if budget["fetched"] >= max_fetch or budget["errors"] >= 15: return ""
        budget["fetched"] += 1
        try:
            fresh[u] = snip(describe(it)); budget["errors"] = 0
        except Exception as ex:
            budget["errors"] += 1; log(f"   {store} details failed: {ex}"); fresh[u] = None
        time.sleep(0.4)
        return fresh[u] or ""

    for it in items:
        kind = kind_of(it)
        if not kind: continue
        name = (it.get("n") or "") + " " + (it.get("en") or "")
        if kind == "sleeve":
            val, how = sleeve(name), "name"
            if not val: val, how = sleeve(description(it)), "desc"
        else:
            val, how = heel_cm(name), "name"
            if not val: val, how = heel_cm(description(it)), "desc"
            if not val: val, how = heel_words(name) or heel_words(description(it)), "guess"
        stats[how if val else "none"] += 1
        if val: it["p"] += "/" + val
    if describe:
        keep = {u: v for u, v in fresh.items() if v is not None}   # failed pages are tried again another night
        with open(cache_path, "w", encoding="utf-8") as f: json.dump(keep, f, ensure_ascii=False, separators=(",", ":"))
    if any(stats.values()):
        log(f"   sleeve/heel: {stats['name']} from the name, {stats['desc']} from the description, {stats['guess']} heel guessed from words, "
            f"{stats['none']} not stated ({budget['fetched']} pages read)")
