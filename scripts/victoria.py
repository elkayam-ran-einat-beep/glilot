"""Victoria's Secret Israel (victoriassecret.co.il): its clothes and bags only.
Einat does not want lingerie, sleepwear or bras, and the portal has no beauty or sport, so those lists are not read
and what slips into the clothes lists (nightgowns, the VSX sport line, leggings) is dropped by name."""
import re
from idus import run, describe
from classify import color_families
BASE = "https://www.victoriassecret.co.il"
CATS = {
  "apparel/dresses": ("women", ["dress"]), "apparel/evening-wear": ("women", ["dress"]),
  "apparel/tops-and-pants": ("women", ["top"]), "apparel/winter": ("women", ["top"]),
  "accessories/all_hand-bags": ("women", ["acc", "bag"]),
}
SKIP = re.compile(r"כותונת|פיג'מ|פיג׳מ|חלוק|חזי|תחתונ|טייץ|ספורט|\bVSX\b|גרבי|בגד.?ים|ביקיני|שינה|נרתיק|ארנק|תיק איפור|תיק רחצה", re.I)

def collect(log):
    items = [it for it in run("victoria", BASE, CATS, log) if not SKIP.search(it["n"])]
    for it in items:   # the shop's colour names carry a code: "True Teal<i>(34M8)</i>"
        if "<" in it["cn"]:
            it["cn"] = re.sub(r"<.*", "", it["cn"]).strip()
            it["c"] = it["c"] or color_families(it["cn"]) or color_families(it["n"])
    log(f"victoria: {len(items)} left after dropping sleepwear, lingerie and sport")
    return items
