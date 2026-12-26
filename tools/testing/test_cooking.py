"""The cooking timeline, quantities and kits (client_code/cooking.py, kits.py): pure Python, no Anvil."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client_code"))
import cooking as K  # noqa: E402
import kits  # noqa: E402


def item(n, cook, temp, where="oven", prep=0, rest=0):
    return {"name": n, "prep": prep, "cook": cook, "where": where, "temp": temp, "rest": rest, "early": 0}


plan = {"serve": "19:30", "ovens": 1, "unit": "C", "items": [item("Roast", 90, 180, prep=15, rest=20), item("Potatoes", 50, 220), item("Peas", 5, 0, "hob")]}
rows = {r["text"]: r["clock"] for r in K.timeline(plan)}
assert rows["Roast into the oven"] == "17:30" and rows["Roast out of the oven"] == "19:00" and rows["Dinner's on the table"] == "19:30", rows
assert len(K.overlaps(plan)) == 1
assert K.untangle(plan) == ["Roast"] and not K.overlaps(plan)
t = {x["item"]["name"]: x for x in K.times(plan)}
assert t["Roast"]["out"] + K.CHANGE <= t["Potatoes"]["start"], "time to change the temperature"
two = dict(plan, ovens=2, items=[item("A", 60, 180), item("B", 60, 220)])
assert not K.overlaps(two)
two["items"].append(item("C", 60, 120)); assert K.overlaps(two)
same = dict(plan, items=[item("A", 60, 180), item("B", 30, 185)])
assert not K.overlaps(same) and len(K.shares(same)) == 1
assert K.clock(-30) == "23:30 the day before" and K.timeline({"serve": "19:00", "items": []})[-1]["kind"] == "serve"
seen = [r["at"] for r in K.timeline(plan)]; assert seen == sorted(seen)
for x in range(40):   # many clashing dishes still end untangled
    big = dict(plan, items=[item(str(n), 20 + (n * 17 + x) % 70, 150 + 30 * ((n + x) % 4)) for n in range(5)])
    K.untangle(big); assert not K.overlaps(big), big
q = {r["what"]: r for r in K.quantities(6, 2, 1)}
assert q["Wine, if you serve it"]["amount"] == "3 bottles at most" and all(r["source"] for r in q.values())
assert not any("Wine" in r["what"] for r in K.quantities(4, 0, 4))
assert K.quantities(0, 0, 0) and all("nan" not in r["amount"] for r in K.quantities(1, 0, 0, False))
assert "FDA" in K.safety(["Soup"])[-1]["who"] and len(K.safety(["Roast chicken"])) == 3
ideas = re.findall(r'\{"key": "(\w+)"', (ROOT / "client_code/pf.py").read_text(encoding="utf-8"))
assert sorted(ideas) == sorted(kits.KITS) and len(ideas) == 15
for k, v in kits.KITS.items():
    assert not re.search("[—–]", repr(v)), k
    p = {"serve": "19:00", "ovens": 1, "unit": "C", "items": v["steps"]}
    assert not K.overlaps(p) or K.untangle({"serve": "19:00", "items": [dict(s) for s in v["steps"]]}), k
assert kits.amount(8, "pack", 9, 0) == "2 packs" and kits.amount(200, "g", 6, 0) == "1.2 kg" and kits.when(-60) == "1 h in"
print("ALL OK (cooking and kits)")
