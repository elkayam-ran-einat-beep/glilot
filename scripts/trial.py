"""Collect shops without publishing and say what came out. Usage: trial.py STORE ..."""
import collections, json, os, random, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8")
os.environ["GLILOT_OUT"] = OUT = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect
collect.main(sys.argv[1:])
for s in sys.argv[1:]:
    f = os.path.join(OUT, s + ".json")
    if not os.path.exists(f): print("TRIAL", s, "nothing"); continue
    d = json.load(open(f, encoding="utf-8"))
    old = [i for i in d if i.get("old")]
    print("TRIAL", s, len(d), "items,", len(old), "reduced,", sum(1 for i in d if not i.get("img")), "no photo,", sum(1 for i in d if not i["pr"]), "no price,", len({i["u"] for i in d}), "addresses")
    print("TRIAL", s, dict(collections.Counter(i["g"] + "/" + "/".join(i["p"].split("/")[:2]) for i in d).most_common()))
    random.seed(4)
    for i in random.sample(d, min(28, len(d))): print("TRIAL  ", i["g"], i["p"], "|", i["n"], "|", i["pr"], i.get("old"), "|", i["u"])
