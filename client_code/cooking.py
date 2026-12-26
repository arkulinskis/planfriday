"""The kitchen's sums (New Dawn round, 2026-12-26): a cooking timeline that works back from the time on the table, and how
much of everything to buy. Pure Python, no page code: Pages/Kitchen and Pages/Kit draw what these functions return.

A plan is {serve "HH:MM", ovens 1|2, unit "C"|"F", items: [{name, prep, cook, where, temp, rest, early}]}, in minutes.
Each dish is timed backwards: ready = serve - SPARE - early, then its rest, its cooking, its prep. `early` is the host's
own nudge (minus = later). One oven can't be two temperatures: overlaps() names the pairs, untangle() moves them apart.

Food safety lines come only from the official pages in SAFETY. Amounts carry their source, or say "our rule of thumb".
"""
SPARE = 10        # minutes kept free before serving, because something always runs late
HEAT_UP = 15      # minutes for the oven to get hot
CHANGE = 10       # minutes for one oven to go from one temperature to another
NEAR = {"C": 10, "F": 20}   # dishes this close in temperature can share an oven

CANADA = "https://www.canada.ca/en/health-canada/services/general-food-safety-tips/safe-internal-cooking-temperatures.html"
FDA = "https://www.fda.gov/food/buy-store-serve-safe-food/safe-food-handling"
NETWORK = "https://www.foodnetwork.com/grilling/summer-parties/articles/barbecue-party-calculator"
KITCHEN = "https://www.americastestkitchen.com/articles/8331-how-to-buy-food-for-your-party-but-not-too-much"

# (words in a dish's name, what to do, who says so, link)
SAFETY = [
    (("chicken", "turkey", "duck", "goose"), "Poultry pieces are done at 74°C (165°F) inside, a whole bird at 82°C (180°F). Use a thermometer.", "Health Canada", CANADA),
    (("mince", "burger", "meatball", "sausage", "ragu", "bolognese", "chilli", "lasagne", "lasagna", "taco"), "Minced beef or pork is done at 71°C (160°F) inside, minced poultry at 74°C (165°F).", "Health Canada", CANADA),
    (("salmon", "fish", "cod", "trout", "tuna"), "Fish is done at 70°C (158°F) inside.", "Health Canada", CANADA),
    (("beef", "roast", "lamb", "pork", "ham", "veal", "steak"), "Whole cuts of beef, pork, veal and lamb: at least 63°C (145°F) inside, then 3 minutes of rest.", "US FDA", FDA),
    (("casserole", "leftover", "stew", "gratin", "bake", "reheat"), "Casseroles and leftovers: heat to 74°C (165°F) inside.", "US FDA", FDA),
]
SAFETY_ALWAYS = ("Back in the fridge within 2 hours of serving, or 1 hour when it's hotter than 32°C (90°F).", "US FDA", FDA)


def minutes(hm):
    try:
        return int(str(hm)[:2]) * 60 + int(str(hm)[3:5])
    except (TypeError, ValueError):
        return 19 * 60 + 30


def clock(m):
    """1170 -> '19:30'; times before midnight say so: -30 -> '23:30 the day before'."""
    day = "" if m >= 0 else " the day before"
    m = int(m) % 1440
    return "%02d:%02d%s" % (m // 60, m % 60, day)


def lasts(n):
    n = int(n)
    if n < 60:
        return "%d min" % n
    return "%d h" % (n // 60) + (" %d min" % (n % 60) if n % 60 else "")


def times(plan):
    """Every dish with its moments: {i, item, prep, start, out, ready} (minutes since midnight of the party day)."""
    serve = minutes(plan.get("serve"))
    out = []
    for i, x in enumerate(plan.get("items") or []):
        ready = serve - SPARE - int(x.get("early") or 0)
        done = ready - int(x.get("rest") or 0)
        start = done - int(x.get("cook") or 0)
        out.append({"i": i, "item": x, "prep": start - int(x.get("prep") or 0), "start": start, "out": done, "ready": ready})
    return out


def _in_oven(t):
    return t["item"].get("where") == "oven" and int(t["item"].get("cook") or 0) > 0


def _clash(a, b, near):
    far = abs(int(a["item"].get("temp") or 0) - int(b["item"].get("temp") or 0)) > near
    gap = CHANGE if far else 0
    return far and a["start"] < b["out"] + gap and b["start"] < a["out"] + gap


def overlaps(plan):
    """Pairs of dishes that need one oven at two temperatures at the same moment: [(times a, times b)]."""
    ts = [t for t in times(plan) if _in_oven(t)]
    near = NEAR.get(plan.get("unit"), 10)
    pairs = [(a, b) for n, a in enumerate(ts) for b in ts[n + 1:] if _clash(a, b, near)]
    if int(plan.get("ovens") or 1) < 2 or not pairs:
        return pairs
    # two ovens: a pair is only a problem when a third dish needs yet another temperature in the same minutes
    bad = []
    for n, a in enumerate(ts):
        for b in ts[n + 1:]:
            for c in ts:
                if c is not a and c is not b and _clash(a, b, near) and _clash(a, c, near) and _clash(b, c, near):
                    bad.append((a, b))
                    break
    return bad


def shares(plan):
    """Dishes in the oven together at (nearly) the same temperature: they fit in time, the host checks the shelves."""
    ts = [t for t in times(plan) if _in_oven(t)]
    near = NEAR.get(plan.get("unit"), 10)
    return [(a, b) for n, a in enumerate(ts) for b in ts[n + 1:]
            if not _clash(a, b, near) and a["start"] < b["out"] and b["start"] < a["out"]]


def untangle(plan):
    """Move clashing dishes earlier (never later) until one oven is enough. Longest-cooked food goes first: it keeps
    its heat while the quick dish has the oven. Changes `early` in place; returns the names that moved."""
    moved = []
    for _ in range(60):
        bad = overlaps(plan)
        if not bad:
            break
        a, b = bad[0]
        first, last = (a, b) if (a["item"].get("cook") or 0) >= (b["item"].get("cook") or 0) else (b, a)
        push = first["out"] + CHANGE - last["start"]
        first["item"]["early"] = min(720, int(first["item"].get("early") or 0) + push)
        if first["item"]["name"] not in moved:
            moved.append(first["item"]["name"])
    return moved


def timeline(plan):
    """The evening as rows in time order: [{at, clock, text, sub, kind}]. kind: prep, heat, in, out, start, off, serve."""
    ts, unit = times(plan), plan.get("unit") or "C"
    rows, serve = [], minutes(plan.get("serve"))
    for t in ts:
        x, n = t["item"], t["item"]["name"]
        prep, cook, rest = int(x.get("prep") or 0), int(x.get("cook") or 0), int(x.get("rest") or 0)
        if prep:
            rows.append((t["prep"], 1, "prep", "Prepare: " + n, lasts(prep)))
        if cook:
            if x.get("where") == "oven":
                rows.append((t["start"], 2, "in", n + " into the oven", "%s at %d°%s" % (lasts(cook), int(x.get("temp") or 0), unit) if x.get("temp") else lasts(cook)))
                rows.append((t["out"], 0, "out", n + " out of the oven", ("rest it for " + lasts(rest)) if rest else ""))
            elif x.get("where") == "cold":
                rows.append((t["start"], 2, "in", n + " into the fridge", lasts(cook)))
                rows.append((t["out"], 0, "out", n + " out of the fridge", ("stand for " + lasts(rest)) if rest else ""))
            else:
                rows.append((t["start"], 2, "start", n + " on the hob", lasts(cook)))
                rows.append((t["out"], 0, "off", n + " off the heat", ("rest it for " + lasts(rest)) if rest else ""))
    oven = sorted([t for t in ts if _in_oven(t)], key=lambda t: t["start"])
    end, last = None, None
    for t in oven:
        temp = int(t["item"].get("temp") or 0)
        if end is None or t["start"] > end + 30:
            rows.append((t["start"] - HEAT_UP, 1, "heat", "Heat the oven" + (" to %d°%s" % (temp, unit) if temp else ""), "so it's hot in time"))
        elif last and abs(temp - last) > NEAR.get(unit, 10) and t["start"] >= end:
            rows.append((t["start"] - CHANGE, 1, "heat", "Oven to %d°%s" % (temp, unit), "it needs a few minutes"))
        end, last = max(end or t["out"], t["out"]), temp
    if ts:
        rows.append((serve - SPARE, 5, "spare", "%d minutes to spare" % SPARE, "for whatever ran late, and for lighting the candles"))
    rows.append((serve, 9, "serve", "Dinner's on the table", ""))
    rows.sort(key=lambda r: (r[0], r[1]))
    return [{"at": r[0], "clock": clock(r[0]), "kind": r[2], "text": r[3], "sub": r[4]} for r in rows]


def safety(names):
    """The official lines that fit these dishes, always ending with the fridge rule: [{text, who, url}]."""
    words = " ".join(names).lower()
    out = [{"text": t, "who": w, "url": u} for keys, t, w, u in SAFETY if any(k in words for k in keys)]
    return out + [dict(zip(("text", "who", "url"), SAFETY_ALWAYS))]


# ------------------------------------------------------------------ how much of everything
RULE = "Our rule of thumb"


def _weight(g, metric):
    if metric:
        return "%d g" % (round(g / 50.0) * 50) if g < 1000 else "%s kg" % _short(g / 1000.0)
    lb = g / 453.6
    return "%d oz" % max(1, round(g / 28.35)) if lb < 1 else "%s lb" % _short(lb)


def _short(x):
    x = round(x * 2) / 2.0
    return "%d" % x if x == int(x) else "%.1f" % x


def _up(x):
    return int(x) if x == int(x) else int(x) + 1


def quantities(adults, kids, dry, metric=True):
    """[{what, amount, how, source, url}] for a dinner. Children count half for food. Alcohol is an upper limit for the
    adults who drink, never an amount per person to aim at."""
    adults, kids = max(0, int(adults)), max(0, int(kids))
    drink = max(0, adults - max(0, int(dry)))
    eat, all_ = adults + kids * 0.5, adults + kids
    n = lambda a, one, many: "%d %s" % (a, one if a == 1 else many)   # noqa: E731
    rows = [
        ("Food, everything together", _weight(adults * 450 + kids * 225, metric), "about 450 g (1 lb) an adult, half that a child", "Food Network", NETWORK),
        ("Bread", _weight(eat * 100, metric), "100 g each, more if there's soup or cheese", RULE, None),
        ("Main dish, meat or fish", _weight(eat * 180, metric), "180 g each before cooking, less when there are other mains", RULE, None),
        ("Potatoes, or", _weight(eat * 200, metric), "200 g each", RULE, None),
        ("Pasta or rice, dry", _weight(eat * 90, metric), "90 g each as a main, half as a side", RULE, None),
        ("Salad leaves", _weight(eat * 40, metric), "a good handful each", RULE, None),
        ("Dessert", n(_up(all_ * 1.15), "portion", "portions"), "one each and a few to fight over", RULE, None),
        ("Water and soft drinks", ("%d litres" % _up(all_ * 1.0)) if metric else "%d quarts" % _up(all_ * 1.05), "a litre each: more than you think", RULE, None),
        ("Ice", _weight(all_ * 900, metric), "900 g (2 lb) each, for glasses and for cooling bottles", "Food Network", NETWORK),
    ]
    if drink:
        rows.append(("Wine, if you serve it", "%s at most" % n(_up(drink / 2.0), "bottle", "bottles"),
                     "plenty for %s. A ceiling, not a target" % n(drink, "adult who drinks", "adults who drink"), RULE, None))
    rows += [
        ("Coffee and tea", n(_up(adults * 0.7), "cup", "cups"), "about two in three adults want one", RULE, None),
        ("Napkins", "%d" % (all_ * 2), "two each", RULE, None),
        ("Glasses", "%d" % _up(all_ * 1.5), "people put them down and forget them", RULE, None),
    ]
    return [{"what": a, "amount": b, "how": c, "source": s, "url": u} for a, b, c, s, u in rows]
