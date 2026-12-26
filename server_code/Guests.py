"""Guests: everything the party link (#p/<token>) can do, with or without an account.

Anyone with the link can see the party page. To RSVP, say when they're free, bring a dish or leave a comment,
a visitor first joins with a name. Visitors without an account get a random secret back (their browser keeps
it; we store only its SHA-256), and every later call sends it. Signed-in people are linked by their account,
so the party follows them to any device. The host has a guest row too (created with the party).

Sample parties (is_demo) can be looked at but not changed.
Every reply that changes something returns the whole page again (view), so the page is one call per action.

The kitty (2026-11-20): anyone on the guest list adds what they spent ("Wine 30"); kitty_math splits the total
fairly by heads (a guest's +1s count in their share) and works out the fewest payments to settle up. Plan Friday only
does the maths: it never handles money or payment links. The kitty table is new, so view() returns kitty None (the
section stays hidden) until the live database has it.
"""
import datetime as dt
import hashlib
import re
import secrets
from fractions import Fraction

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Day, DemoData, Memory, Weather

PARTS = ("brunch", "lunch", "afternoon", "dinner", "late")
RSVPS = ("yes", "maybe", "no")
DIETS = ("veg", "vegan", "gf", "df", "nutfree", "halal")
TAGS = ("veg", "vegan", "gf", "df", "nuts", "spicy")

# Allergy safety: what a dish's own words say beats the tags someone ticked. "Has nuts" is added whenever a nut word
# appears; a gluten-free / dairy-free / vegan / veg claim the words contradict is dropped (unless the words say
# "gluten-free", "vegan cheese" and so on). Keep NUT_WORDS in step with PF.NUT_WORDS in web/pages/_shared.html.
NUT_WORDS = (r"almond|walnut|pecan|cashew|hazelnut|pistachio|peanut|pine ?nut|macadamia|brazil nut|pesto|praline|marzipan|"
             r"frangipane|nutella|satay|baklava|nougat|gianduja|amaretti|romesco|dukkah|\bnuts?\b|\bnutty\b")
_NUT_FREE = r"\bnut[- ]free\b|\bno nuts\b|\bwithout nuts\b"
_GLUTEN = (r"bread|focaccia|sourdough|bagel|baguette|croissant|pastry|\bpies?\b|\btarts?\b|cake|brownie|cookie|biscuit|"
           r"scone|cracker|pizza|pasta|lasagne|lasagna|spaghetti|macaroni|mac & cheese|mac and cheese|couscous|bulgur|"
           r"tabbouleh|wheat|flour|barley|\brye\b|seitan|\bbeer\b|dumpling|crouton|cheese straw|crumble|pancake|waffle|"
           r"tiramisu")
_GLUTEN_OK = r"gluten[- ]free|\bgf\b|\bcorn tortilla"
_DAIRY = (r"cheese|cheddar|\bbrie\b|feta|halloumi|mozzarella|parmesan|ricotta|mascarpone|(?<!peanut )(?<!nut )butter|"
          r"\bcream\b|creamy|\bmilk\b|yoghurt|yogurt|\bghee\b|custard|tiramisu|scone|cheesecake|\bmousse\b")
_DAIRY_OK = r"vegan|dairy[- ]free|plant[- ]based|\boat\b|\bsoy\b|coconut"
_MEAT = (r"pork|beef|chicken|turkey|\blamb\b|\bham\b|bacon|sausage|chorizo|salami|prosciutto|pepperoni|\bmince\b|steak|"
         r"meatball|chilli con carne|chili con carne|\bfish\b|salmon|tuna|prawn|shrimp|anchov|\bcrab\b|lobster|gelatin|"
         r"\blard\b|\bduck\b|\bveal\b")
_MEAT_OK = r"vegan|vegetarian|veggie|plant[- ]based|meat[- ]free|meatless|\btofu\b|seitan|quorn|\bvege?\b"
_NOT_VEGAN = r"\beggs?\b|mayo|aioli|meringue|pavlova|devilled|\bhoney\b"


def dish_tags(name, note, tags):
    """The tags a dish should carry, given its name and note (see the comment above NUT_WORDS)."""
    words = ("%s %s" % (name or "", note or "")).lower().replace("\u2019", "'")
    has = lambda pat: re.search(pat, words) is not None
    out = [t for t in TAGS if t in (tags or [])]
    if has(NUT_WORDS) and not has(_NUT_FREE) and "nuts" not in out:
        out.append("nuts")
    drop = set()
    if has(_GLUTEN) and not has(_GLUTEN_OK):
        drop.add("gf")
    if has(_DAIRY) and not has(_DAIRY_OK):
        drop.update(("df", "vegan"))
    if has(_MEAT) and not has(_MEAT_OK):
        drop.update(("veg", "vegan"))
    if has(_NOT_VEGAN) and not has(r"vegan"):
        drop.add("vegan")
    return [t for t in TAGS if t in out and t not in drop]


# ---- allergies in one line. The 14 allergens the UK Food Standards Agency lists (they include the FDA's nine).
# For each: the words in a dish's name or note that name it. A match means "check this one"; no match means nothing.
ALLERGENS = {
    "milk": _DAIRY, "eggs": r"\beggs?\b|mayo|aioli|meringue|pavlova|quiche|custard|frittata|omelette|carbonara",
    "gluten": _GLUTEN, "peanuts": r"peanut|satay", "nuts": NUT_WORDS, "sesame": r"sesame|tahini|hummus|houmous|halva|dukkah",
    "soy": r"\bsoy|\btofu\b|miso|edamame|tempeh|teriyaki", "fish": r"\bfish\b|salmon|tuna|anchov|\bcod\b|trout|sardine|worcester|caesar",
    "shellfish": r"prawn|shrimp|\bcrab|lobster|langoustine|crayfish", "molluscs": r"mussel|oyster|clam|squid|calamari|octopus|scallop|snail",
    "mustard": r"mustard|piccalilli", "celery": r"celery|celeriac", "lupin": r"lupin",
    "sulphites": r"\bwine\b|cider|dried fruit|raisin|apricot|vinegar"}


def clean_allergy(a):
    """{items, text, share} from a guest's form, or None when there is nothing in it."""
    if not isinstance(a, dict):
        return None
    wanted = a.get("items") if isinstance(a.get("items"), (list, tuple)) else []
    items = [k for k in ALLERGENS if k in wanted]
    text = C.text(a.get("text"), 140)
    if not items and not text:
        return None
    return {"items": items, "text": text, "share": bool(a.get("share"))}


def allergy_of(g):
    return clean_allergy(Day.more(g).get("allergy"))


def allergy_checks(a, dishes):
    """Dishes whose own words name one of the guest's allergens. Never a list of what is safe."""
    out = []
    for d in dishes:
        words = ("%s %s" % (d["name"] or "", d["note"] or "")).lower()
        hit = [k for k in a["items"] if re.search(ALLERGENS[k], words)]
        if hit:
            out.append({"dish": d["name"], "items": hit})
    return out


EXTRA = "Something else"          # a menu section every party has, for whatever doesn't fit
MAX_GUESTS, MAX_DISHES, MAX_COMMENTS = 60, 150, 400
MAX_KITTY, KITTY_MAX_AMOUNT = 100, 5000  # rows per party; one "I spent" line at most 5000 (dollars, euros, pounds)
CURRENCIES = ("$", "€", "£")
NOT_YET = "This part switches on after the next app update. Everything else is saved."
SAMPLE = "This is a sample party, so it can't be changed. Start your own party to try it out!"
CLOSED = "The host has closed RSVPs for this party."


def _hash(secret):
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def find_party(token):
    if not isinstance(token, str) or not re.match(r"^[A-Za-z0-9_-]{3,40}$", token):
        return None
    return app_tables.parties.get(token=token)


def identity(p, secret):
    """The caller's guest row in this party, or None (signed-in account first, then the browser's secret)."""
    me = C.me()
    if me is not None:
        g = app_tables.guests.get(party=p, user=me)
        if g is not None:
            return g
    if isinstance(secret, str) and 16 <= len(secret) <= 80:
        g = app_tables.guests.get(party=p, secret_hash=_hash(secret))
        if g is not None:
            if me is not None and g["user"] is None:
                g["user"] = me  # someone who joined as a guest and then signed in keeps their place
            return g
    return None


def categories(p):
    cats = list(p["categories"] or [])
    if EXTRA not in cats:
        cats.append(EXTRA)
    return cats


def _by_created(rows):
    return sorted(rows, key=lambda r: (r["created"] or C.now()))


def heads(guests, skip=None):
    return sum(1 + int(g["plus"] or 0) for g in guests if g["rsvp"] == "yes" and g != skip)


def stats(p, guests, dishes):
    slots = list(p["slots"] or [])
    tally = {}
    for k in slots:
        tally[k] = {"yes": [], "maybe": [], "no": []}
    for g in guests:
        if g["rsvp"] == "no":
            continue
        for k, v in (g["avail"] or {}).items():
            if k in tally and v in RSVPS:
                tally[k][v].append(g.get_id())
    best, best_score = None, 0
    for k in slots:
        score = 2 * len(tally[k]["yes"]) + len(tally[k]["maybe"])
        if score > best_score:
            best, best_score = k, score
    menu = {}
    wanted = p["wanted"] or {}
    for c in categories(p):
        menu[c] = {"wanted": int(wanted.get(c, 0) or 0), "have": 0}
    for d in dishes:
        if d["category"] in menu:
            menu[d["category"]]["have"] += 1
    diets = {}
    for g in guests:
        if g["rsvp"] in ("yes", "maybe"):
            for k in g["diet"] or []:
                diets[k] = diets.get(k, 0) + 1
    allergies = {}
    for g in guests:
        a = allergy_of(g) if g["rsvp"] in ("yes", "maybe") else None
        for k in (a["items"] or ["other"]) if a else []:
            allergies[k] = allergies.get(k, 0) + 1
    filled = sum(min(m["have"], m["wanted"]) for m in menu.values())
    return {"yes": len([g for g in guests if g["rsvp"] == "yes"]),
            "maybe": len([g for g in guests if g["rsvp"] == "maybe"]),
            "no": len([g for g in guests if g["rsvp"] == "no"]),
            "heads": heads(guests), "slots": tally, "best": best, "menu": menu, "diets": diets, "allergies": allergies,
            "kids": sum(kids_of(g) for g in guests if g["rsvp"] == "yes"),
            "filled": filled, "wanted_total": sum(m["wanted"] for m in menu.values()), "dishes": len(dishes)}


def kids_of(g):
    """How many of a guest's extra people are children (never more than the extra people)."""
    try:
        n = int(Day.more(g).get("kids") or 0)
    except (TypeError, ValueError):
        n = 0
    return max(0, min(int(g["plus"] or 0), n))


def dry_of(g):
    """How many adults in this guest's group don't drink alcohol."""
    try:
        n = int(Day.more(g).get("dry") or 0)
    except (TypeError, ValueError):
        n = 0
    return max(0, min(1 + int(g["plus"] or 0) - kids_of(g), n))


def may_see_place(p, g, is_host):
    return is_host or not Day.more(p).get("hide_addr") or (g is not None and g["rsvp"] == "yes")


def money_of(p):
    """The party's suggested chip-in {amount, currency, note}, or None (also while the column is missing)."""
    m = C.col(p, "money")
    if not isinstance(m, dict):
        return None
    try:
        amount = round(float(m.get("amount")), 2)
    except (TypeError, ValueError):
        return None
    if amount <= 0:
        return None
    return {"amount": amount, "currency": m.get("currency") if m.get("currency") in CURRENCIES else "$",
            "note": str(m.get("note") or "")[:60]}


def party_dict(p):
    return {"id": p.get_id(), "token": p["token"], "catalog_no": p["catalog_no"], "title": p["title"],
            "blurb": p["blurb"] or "", "location": p["location"] or "", "style": p["style"] or "potluck",
            "cover": p["cover"] or "classic", "cap": p["cap"], "slots": list(p["slots"] or []), "chosen": p["chosen"],
            "chosen_time": p["chosen_time"], "categories": categories(p), "wanted": dict(p["wanted"] or {}),
            "status": p["status"] or "open", "host_name": C.public_name(p["host"]), "demo": bool(p["is_demo"]),
            "outdoors": bool(p["outdoors"]), "wx_place": p["wx_place"],
            "answer_by": C.col(p, "answer_by"), "money": money_of(p), "theme": Day.more(p).get("theme"),
            "hide_addr": bool(Day.more(p).get("hide_addr")),
            "created": C.iso(p["created"]), "updated": C.iso(p["updated"])}


def _is_host_row(g, p):
    return g["user"] is not None and g["user"] == p["host"]


def _late_of(g, p):
    late = Day.more(g).get("late")
    if isinstance(late, dict) and late.get("day") == str(p["chosen"] or "").split("|")[0] and Day.phase(p) == "day":
        return late.get("min")
    return None


def guest_dict(g, p, mine, host=False, listed=False):
    """One guest as this viewer may see them. Diets and allergies are health (or faith) matters: with a name they go to
    the guest and the host only; everyone else gets the nameless counts in stats. `listed`: the viewer is on the list."""
    slots = set(p["slots"] or [])
    m = Day.more(g)
    own = {"kids": kids_of(g), "dry": dry_of(g)} if mine or host else {}
    if mine or (host and m.get("by_host")):
        own["allergy"] = allergy_of(g)
    if mine:
        own["wants_next"] = bool(m.get("wants_next"))
    if host and Day.phase(p) == "day" and g["rsvp"] == "yes" and not _is_host_row(g, p) and not m.get("by_host") and joined_on_day(p, g):
        own["ask_door"] = not m.get("door_ok")
    return {**own, "late": _late_of(g, p) if host or listed else None, "by_host": bool(m.get("by_host")),
            "id": g.get_id(), "name": g["name"], "rsvp": g["rsvp"], "plus": int(g["plus"] or 0),
            "diet": list(g["diet"] or []) if mine or host else [], "avail": {k: v for k, v in (g["avail"] or {}).items() if k in slots},
            "is_host": _is_host_row(g, p), "mine": mine, "member": g["user"] is not None, "created": C.iso(g["created"])}


def view(p, g):
    """Everything the party page shows. Never includes anyone's email."""
    me = C.me()
    is_host = me is not None and p["host"] == me
    admin = C.is_admin(me)
    guests = _by_created(app_tables.guests.search(party=p))
    dishes = _by_created(app_tables.dishes.search(party=p))
    comments = _by_created(app_tables.comments.search(party=p))
    names = {x.get_id(): x["name"] for x in guests}
    pd = party_dict(p)
    pd["place_hidden"] = False
    if not may_see_place(p, g, is_host):
        pd.update(location="", place_hidden=bool(p["location"]))
    listed = g is not None
    return {
        "party": pd, "phase": Day.phase(p), "ended": Day.ended(p), "clock": Day.clock_known(p) if is_host else None,
        "arrival": arrival_view(p, g, is_host), "allergies": allergies_view(p, g, guests, dishes, is_host),
        "ladle": ladle_view_of(p, g, guests, is_host), "is_host": is_host, "is_admin": admin, "signed_in": me is not None,
        "suggest_name": C.public_name(me, None) if me is not None else None,
        "me": guest_dict(g, p, True, is_host, True) if g is not None else None,
        "guests": [guest_dict(x, p, g is not None and x == g, is_host, listed) for x in guests],
        "dishes": [{"id": d.get_id(), "guest_id": d["guest"].get_id() if d["guest"] else None,
                    "by": names.get(d["guest"].get_id(), "A guest") if d["guest"] else "A guest",
                    "category": d["category"], "name": d["name"], "serves": d["serves"], "tags": dish_tags(d["name"], d["note"], d["tags"]),
                    "note": d["note"] or "", "mine": g is not None and d["guest"] == g,
                    "can_remove": (g is not None and d["guest"] == g) or is_host or admin} for d in dishes],
        "comments": [{"id": c.get_id(), "by": names.get(c["guest"].get_id(), "A guest") if c["guest"] else "A guest",
                      "by_host": c["guest"] is not None and _is_host_row(c["guest"], p), "body": c["body"],
                      "created": C.iso(c["created"]), "mine": g is not None and c["guest"] == g,
                      "can_remove": (g is not None and c["guest"] == g) or is_host or admin} for c in comments],
        "stats": stats(p, guests, dishes),
        "weather": Weather.for_party(p),
        "kitty": kitty_view(p, g, guests, is_host, admin),
    }


def allergies_view(p, g, guests, dishes, is_host):
    """The allergy lines this viewer may read with a name: all for the host, your own, and those shared by choice."""
    out = []
    for x in guests:
        a = allergy_of(x) if x["rsvp"] != "no" else None
        mine = g is not None and x == g
        if a and (is_host or mine or a["share"]):
            out.append({"id": x.get_id(), "name": x["name"], "mine": mine, "items": a["items"], "text": a["text"],
                        "share": a["share"], "checks": allergy_checks(a, dishes)})
    return out


def arrival_view(p, g, is_host):
    """Parking, door code and the host's phone. The host always sees what they typed. A guest gets it only when they said
    yes, only on the day (host's clock), and if they joined before that day or the host let them in."""
    a = Day.more(p).get("arrival")
    a = a if isinstance(a, dict) else {}
    if a and Day.clock_known(p) and Day.phase(p) == "after":
        Day.set_more(p, arrival=None)   # over: the code is wiped, not just hidden
        a = {}
    if is_host:
        return {"parking": a.get("parking") or "", "door": a.get("door") or "", "phone": a.get("phone") or "", "open": True}
    if g is None or g["rsvp"] != "yes" or not a:
        return None
    if not Day.clock_known(p) or Day.phase(p) != "day":
        return {"open": False, "why": "day"}
    if joined_on_day(p, g) and not Day.more(g).get("door_ok"):
        return {"open": False, "why": "ask"}
    return {"parking": a.get("parking") or "", "door": a.get("door") or "", "phone": a.get("phone") or "", "open": True}


def joined_on_day(p, g):
    """Did this name appear on the list only on the day itself? Then the host decides about the door code."""
    w, made = Day.window(p), g["created"]
    if w is None or made is None:
        return True
    off = Day.more(p).get("off") or 0
    made = made.astimezone(dt.timezone.utc).replace(tzinfo=None) if made.tzinfo else made
    return made + dt.timedelta(minutes=int(off)) >= w[0]


def ladle_view_of(p, g, guests, is_host):
    """Who hosts next. The host sees who has the ladle; that guest sees that it's theirs; the next party's link shows to
    everybody only when its host said so."""
    l = Day.more(p).get("ladle")
    l = l if isinstance(l, dict) else {}
    out = {"volunteers": [x["name"] for x in guests if Day.more(x).get("wants_next")] if is_host else [],
           "mine": bool(g is not None and l.get("to") == g.get_id() and not l.get("used")), "next": None}
    if is_host and l:
        out.update(name=l.get("name"), used=bool(l.get("used")))
    if l.get("used") and l.get("tell") and l.get("next"):
        q = C.row_by_id(app_tables.parties, l["next"])
        if q is not None:
            out["next"] = {"token": q["token"], "title": q["title"], "host_name": C.public_name(q["host"])}
    return out


def delete_guest(g):
    Memory.forget_guest(g)   # the host's private dinner book forgets them too
    l = Day.more(g["party"]).get("ladle") if g["party"] is not None else None
    if isinstance(l, dict) and l.get("to") == g.get_id():
        Day.set_more(g["party"], ladle=None)
    kitty = C.table("kitty")
    if kitty is not None:  # C.table is None while the live database has no kitty table; other errors must stop the delete
        for r in list(kitty.search(guest=g)) + list(kitty.search(to_guest=g)):
            r.delete()
    for d in app_tables.dishes.search(guest=g):
        d.delete()
    for c in app_tables.comments.search(guest=g):
        c.delete()
    g.delete()


# ----------------------------------------------------------------------------------------------- the kitty
def _cents(amount):
    try:
        return int(round(float(amount or 0) * 100))
    except (TypeError, ValueError):
        return 0


def kitty_math(people, rows, kid_share=1):
    """A fair split and the fewest payments to settle it, all in whole cents.

    people: [{id, name, rsvp, plus, kids, dry}]. Everyone who said yes pays a share: 1 + their extra people. A child
    counts as kid_share of an adult (1, 0.5 or 0). A row with who "drinks" is shared by adults who drink only.
    rows: [{kind: "spent" | "paid", by: guest id, to: guest id (paid only), cents}]. A spender who isn't coming is
    still paid back. A "paid" row is money that already went from `by` to `to`.
    Each share is rounded to whole cents so the shares add up to the total exactly (largest remainder), so the
    balances always add up to zero and the transfers settle everyone to the cent.
    Returns {total, heads, balances: [{id, name, spent, share, balance}], transfers: [{from_id, from, to_id, to, cents}]}
    (balance > 0: is owed money; < 0: owes money)."""
    names = {x["id"]: x["name"] for x in people}
    shares = {x["id"]: 1 + int(x.get("plus") or 0) for x in people if x.get("rsvp") == "yes"}
    heads = sum(shares.values())
    kid = Fraction(str(kid_share))
    food = {x["id"]: 1 + int(x.get("plus") or 0) - int(x.get("kids") or 0) + kid * int(x.get("kids") or 0)
            for x in people if x["id"] in shares}
    drinks = {x["id"]: Fraction(1 + int(x.get("plus") or 0) - int(x.get("kids") or 0) - int(x.get("dry") or 0))
              for x in people if x["id"] in shares}
    if not sum(drinks.values()):
        drinks = food   # nobody drinks: a drinks line is shared like everything else
    total = sum(r["cents"] for r in rows if r["kind"] == "spent" and r.get("by"))
    bal, spent, share = {}, {}, {}
    for r in rows:
        by = r.get("by")
        if not by:
            continue
        if r["kind"] == "spent":
            spent[by] = spent.get(by, 0) + r["cents"]
            bal[by] = bal.get(by, 0) + r["cents"]
        elif r["kind"] == "paid" and r.get("to"):
            bal[by] = bal.get(by, 0) + r["cents"]
            bal[r["to"]] = bal.get(r["to"], 0) - r["cents"]
    if heads and total:
        exact = {i: Fraction(0) for i in shares}   # exact shares, rounded only once at the end
        for r in rows:
            if r["kind"] == "spent" and r.get("by"):
                w = drinks if r.get("who") == "drinks" else food
                for i in exact:
                    exact[i] += Fraction(r["cents"]) * w[i] / sum(w.values())
        share = {i: int(e) for i, e in exact.items()}
        left = total - sum(share.values())
        for i in sorted(shares, key=lambda i: (-(exact[i] - int(exact[i])), str(names.get(i, "")), str(i)))[:left]:
            share[i] += 1
        for i, c in share.items():
            bal[i] = bal.get(i, 0) - c
    cred = {i: c for i, c in bal.items() if c > 0}
    debt = {i: -c for i, c in bal.items() if c < 0}
    transfers = []
    while cred and debt:  # the biggest debtor pays the biggest creditor, again and again
        ci = max(cred, key=lambda i: (cred[i], str(i)))
        di = max(debt, key=lambda i: (debt[i], str(i)))
        amt = min(cred[ci], debt[di])
        transfers.append({"from_id": di, "from": names.get(di, "A guest"), "to_id": ci, "to": names.get(ci, "A guest"),
                          "cents": amt})
        cred[ci] -= amt
        debt[di] -= amt
        if not cred[ci]:
            del cred[ci]
        if not debt[di]:
            del debt[di]
    ids = [x["id"] for x in people if x["id"] in bal or x["id"] in shares]
    balances = [{"id": i, "name": names.get(i, "A guest"), "spent": spent.get(i, 0), "share": share.get(i, 0),
                 "balance": bal.get(i, 0), "heads": shares.get(i, 0)} for i in ids]
    return {"total": total, "heads": heads, "balances": balances, "transfers": transfers}


def kitty_view(p, g, guests, is_host, admin):
    """The kitty section of the party page, or None while the live database has no kitty table."""
    kitty = C.table("kitty")
    if kitty is None:
        return None
    try:
        rows = _by_created(kitty.search(party=p))
    except C.TransactionConflict:
        raise   # two people saved at once: Anvil runs the whole call again
    except Exception as e:
        print("kitty_view: kitty search failed: %r" % (e,))
        return None
    names = {x.get_id(): x["name"] for x in guests}
    my_id = g.get_id() if g is not None else None
    math_rows, out = [], []
    for r in rows:
        by = r["guest"].get_id() if r["guest"] else None
        to = r["to_guest"].get_id() if r["to_guest"] else None
        cents = _cents(r["amount"])
        who = "drinks" if C.col(r, "who") == "drinks" else "all"
        math_rows.append({"kind": r["kind"], "by": by, "to": to, "cents": cents, "who": who})
        mine = my_id is not None and (by == my_id or (r["kind"] == "paid" and to == my_id))
        out.append({"id": r.get_id(), "kind": r["kind"], "by_id": by, "by": names.get(by, "A guest"), "to_id": to,
                    "to": names.get(to, "") if to else "", "what": r["what"] or "", "cents": cents, "who": who,
                    "created": C.iso(r["created"]), "can_remove": mine or is_host or admin})
    people = [{"id": x.get_id(), "name": x["name"], "rsvp": x["rsvp"], "plus": int(x["plus"] or 0),
               "kids": kids_of(x), "dry": dry_of(x)} for x in guests]
    kid_share = Day.more(p).get("kid_share")
    kid_share = kid_share if kid_share in (0, 0.5) else 1
    m = kitty_math(people, math_rows, kid_share)
    m["kid_share"], m["kids"] = kid_share, sum(kids_of(x) for x in guests if x["rsvp"] == "yes")
    m["uneven"] = any(r["who"] == "drinks" for r in math_rows) or (m["kids"] > 0 and kid_share != 1)
    m["rows"] = out
    return m


def _kitty_table():
    """(kitty table, error reply)."""
    kitty = C.table("kitty")
    if kitty is None:
        return None, C.fail("The kitty switches on after the next app update. Try again later!")
    return kitty, None


def _load(token, secret, need_guest=True):
    """(party, guest, error reply). Checks the link, sample parties and that the caller has joined."""
    p = find_party(token)
    if p is None:
        return None, None, C.fail("We couldn't find that party. The host may have deleted it.")
    if p["is_demo"]:
        return p, None, C.fail(SAMPLE)
    g = identity(p, secret)
    if need_guest and g is None:
        return p, None, C.fail("Add your name to the guest list first.")
    return p, g, None


def _plus(v):
    try:
        return max(0, min(6, int(v or 0)))
    except (TypeError, ValueError):
        return 0


def _full(p, g, rsvp, plus):
    """A reply if saying yes with `plus` extra people would go over the party's cap."""
    cap = p["cap"]
    if not cap or rsvp != "yes":
        return None
    others = heads(app_tables.guests.search(party=p), skip=g)
    if others + 1 + plus > cap:
        left = max(0, int(cap) - others)
        return C.fail("The table is full (%d seats). You can still say maybe." % cap if left == 0
                      else "Only %d seat%s left at the table. Bring fewer people, or say maybe." % (left, "" if left == 1 else "s"))
    return None


def _touch(p):
    p["updated"] = C.now()


# ----------------------------------------------------------------------------------------------- callables
@anvil.server.callable
def party_view(token, secret=None):
    """The party page. Anyone with the link."""
    DemoData.ensure_loaded()
    p = find_party(token)
    if p is None:
        return C.ok(missing=True)
    return C.ok(view=view(p, identity(p, secret)))


@anvil.server.callable
def guest_join(token, secret=None, name="", rsvp="yes", plus=0):
    """Put a name on the guest list. Returns the browser's secret for a new guest."""
    p, g, err = _load(token, secret, need_guest=False)
    if err:
        return err
    name = C.text(name, 40)
    if not name:
        return C.fail("Please tell the host your name.")
    rsvp = rsvp if rsvp in RSVPS else "yes"
    plus = _plus(plus)
    is_host = C.me() is not None and C.me() == p["host"]
    if p["status"] == "closed" and not is_host and g is None:
        return C.fail(CLOSED)
    full = _full(p, g, rsvp, plus)
    if full:
        return full
    if g is not None:
        g.update(name=name, rsvp=rsvp, plus=plus, updated=C.now())
        _touch(p)
        return C.ok(view=view(p, g), secret=None)
    if C.rate_limited("guest_join", 20, 3600):
        return C.fail("That's a lot of RSVPs from one browser. Please try again later.")
    if len(app_tables.guests.search(party=p)) >= MAX_GUESTS:
        return C.fail("This guest list is full (%d names)." % MAX_GUESTS)
    new_secret = secrets.token_urlsafe(24)
    g = app_tables.guests.add_row(party=p, user=C.me(), secret_hash=_hash(new_secret), name=name, rsvp=rsvp, plus=plus,
                                  diet=[], avail={}, created=C.now(), updated=C.now(), is_demo=False)
    _touch(p)
    return C.ok(view=view(p, g), secret=new_secret)


def tidy_more(g, changes):
    """The newer answers (kids, dry, allergy) from a form -> True when saved, False while the column is missing."""
    upd = {}
    for k in ("kids", "dry"):
        if k in changes:
            upd[k] = _plus(changes[k]) or None
    if "allergy" in changes:
        upd["allergy"] = clean_allergy(changes["allergy"])
    return Day.set_more(g, **upd) if upd else True


@anvil.server.callable
@tables.in_transaction
def guest_save(token, secret, changes):
    """Change your own answers: name, rsvp, plus, kids, dry, diet, allergy, avail ({slot: yes|maybe|no|""})."""
    p, g, err = _load(token, secret)
    if err:
        return err
    err = save_answers(p, g, changes, _is_host_row(g, p))
    return err or C.ok(view=view(p, g))


def save_answers(p, g, changes, host):
    """Write one guest's answers: their own, or the host's for someone without a phone (Hosting). An error reply or None."""
    if not isinstance(changes, dict):
        return C.fail("Nothing to save.")
    upd = {}
    if "name" in changes:
        name = C.text(changes["name"], 40)
        if not name:
            return C.fail("Your name can't be empty.")
        upd["name"] = name
    rsvp, plus = g["rsvp"], int(g["plus"] or 0)
    if "rsvp" in changes:
        if changes["rsvp"] not in RSVPS:
            return C.fail("Choose yes, maybe or no.")
        rsvp = changes["rsvp"]
    if "plus" in changes:
        plus = _plus(changes["plus"])
    if (rsvp != g["rsvp"] or plus != int(g["plus"] or 0)):
        if p["status"] == "closed" and not host:
            return C.fail(CLOSED)
        full = _full(p, g, rsvp, plus)
        if full:
            return full
        upd["rsvp"], upd["plus"] = rsvp, plus
    if "diet" in changes:
        upd["diet"] = [k for k in DIETS if k in (changes["diet"] or [])]
    if "avail" in changes:
        if not isinstance(changes["avail"], dict):
            return C.fail("Those days didn't make sense.")
        avail = dict(g["avail"] or {})
        slots = set(p["slots"] or [])
        for k, v in changes["avail"].items():
            if k not in slots:
                continue
            if v in RSVPS:
                avail[k] = v
            else:
                avail.pop(k, None)
        upd["avail"] = avail
    if upd:
        upd["updated"] = C.now()
        g.update(**upd)
    if not tidy_more(g, changes):
        return C.fail(NOT_YET)
    _touch(p)
    return None


@anvil.server.callable
def guest_late(token, secret, minutes):
    """One tap on the day: "running late, about 20 minutes" (0 = on time after all). A rough time, never a location."""
    p, g, err = _load(token, secret)
    if err:
        return err
    if g["rsvp"] != "yes" or Day.phase(p) != "day":
        return C.fail("Running late works on the day itself, for people who said yes.")
    if minutes not in (0, 10, 20, 30, 45, 60):
        return C.fail("Pick one of the times.")
    if not Day.set_more(g, late={"min": minutes, "day": p["chosen"].split("|")[0]} if minutes else None):
        return C.fail(NOT_YET)
    return C.ok(view=view(p, g))


@anvil.server.callable
def guest_next(token, secret, on):
    """"I could host the next one": the host sees it and can pass the ladle."""
    p, g, err = _load(token, secret)
    if err:
        return err
    if not Day.set_more(g, wants_next=bool(on) or None):
        return C.fail(NOT_YET)
    return C.ok(view=view(p, g))


@anvil.server.callable
def guest_forget(token, secret):
    """Take yourself off the guest list, with your dishes and comments."""
    p, g, err = _load(token, secret)
    if err:
        return err
    if _is_host_row(g, p):
        return C.fail("You're the host. To cancel, delete the party instead.")
    delete_guest(g)
    _touch(p)
    return C.ok(view=view(p, None))


@anvil.server.callable
def dish_add(token, secret, dish):
    """Say what you're bringing: {category, name, serves, tags, note}."""
    p, g, err = _load(token, secret)
    if err:
        return err
    dish = dish if isinstance(dish, dict) else {}
    cat = C.text(dish.get("category"), 30)
    if cat not in categories(p):
        return C.fail("Pick one of the menu sections.")
    name = C.text(dish.get("name"), 80)
    if len(name) < 2:
        return C.fail("What are you bringing? Give it a name.")
    serves = dish.get("serves")
    try:
        serves = max(1, min(50, int(serves))) if serves not in (None, "") else None
    except (TypeError, ValueError):
        serves = None
    if C.rate_limited("dish_add", 30, 3600):
        return C.fail("That's a lot of dishes in one hour. Please try again later.")
    if len(app_tables.dishes.search(party=p)) >= MAX_DISHES:
        return C.fail("This menu is full (%d dishes). That's quite the feast." % MAX_DISHES)
    app_tables.dishes.add_row(party=p, guest=g, category=cat, name=name, serves=serves,
                              tags=dish_tags(name, dish.get("note"), dish.get("tags")),
                              note=C.text(dish.get("note"), 140), created=C.now(), is_demo=False)
    _touch(p)
    return C.ok(view=view(p, g))


@anvil.server.callable
def dish_remove(token, secret, dish_id):
    p, g, err = _load(token, secret, need_guest=False)
    if err:
        return err
    d = C.row_by_id(app_tables.dishes, dish_id)
    if d is None or d["party"] != p:
        return C.ok(view=view(p, g))
    me = C.me()
    if not ((g is not None and d["guest"] == g) or (me is not None and me == p["host"]) or C.is_admin(me)):
        return C.fail("Only the person bringing it (or the host) can take it off the menu.")
    d.delete()
    _touch(p)
    return C.ok(view=view(p, g))


@anvil.server.callable
def comment_add(token, secret, body):
    p, g, err = _load(token, secret)
    if err:
        return err
    body = C.text(body, 600, multiline=True)
    if not body:
        return C.fail("Write something first.")
    if C.rate_limited("comment_add", 20, 3600):
        return C.fail("That's a lot of comments in one hour. Please try again later.")
    if len(app_tables.comments.search(party=p)) >= MAX_COMMENTS:
        return C.fail("This guestbook is full.")
    app_tables.comments.add_row(party=p, guest=g, body=body, created=C.now(), is_demo=False)
    _touch(p)
    return C.ok(view=view(p, g))


@anvil.server.callable
def comment_remove(token, secret, comment_id):
    p, g, err = _load(token, secret, need_guest=False)
    if err:
        return err
    c = C.row_by_id(app_tables.comments, comment_id)
    if c is None or c["party"] != p:
        return C.ok(view=view(p, g))
    me = C.me()
    if not ((g is not None and c["guest"] == g) or (me is not None and me == p["host"]) or C.is_admin(me)):
        return C.fail("You can only delete your own comments.")
    c.delete()
    return C.ok(view=view(p, g))


@anvil.server.callable
def kitty_add(token, secret, what, amount, who="all"):
    """"I spent ...": something you paid for the party (the wine, the roast), to be shared out fairly."""
    p, g, err = _load(token, secret)
    if err:
        return err
    kitty, err = _kitty_table()
    if err:
        return err
    what = C.text(what, 60)
    if not what:
        return C.fail("What was it for? The wine, the roast...")
    try:
        amount = round(float(amount), 2)
    except (TypeError, ValueError):
        return C.fail("How much was it? Type a number, like 24.50.")
    if not 0.01 <= amount <= KITTY_MAX_AMOUNT:
        return C.fail("An amount from 0.01 to %d, please." % KITTY_MAX_AMOUNT)
    if C.rate_limited("kitty_add", 30, 3600):
        return C.fail("That's a lot of shopping in one hour. Please try again later.")
    if len(kitty.search(party=p)) >= MAX_KITTY:
        return C.fail("This kitty is full (%d lines). Time to settle up!" % MAX_KITTY)
    row = kitty.add_row(party=p, guest=g, kind="spent", what=what, amount=amount, to_guest=None, created=C.now(), is_demo=False)
    if who == "drinks" and not C.set_col(row, "who", "drinks"):
        row.delete()
        return C.fail(NOT_YET)
    _touch(p)
    return C.ok(view=view(p, g))


@anvil.server.callable
def kitty_remove(token, secret, row_id):
    """Take a line out of the kitty: your own (a payment you made or got), or any line for the host or an admin."""
    p, g, err = _load(token, secret, need_guest=False)
    if err:
        return err
    kitty, err = _kitty_table()
    if err:
        return err
    r = C.row_by_id(kitty, row_id)
    if r is None or r["party"] != p:
        return C.ok(view=view(p, g))
    me = C.me()
    mine = g is not None and (r["guest"] == g or (r["kind"] == "paid" and r["to_guest"] == g))
    if not (mine or (me is not None and me == p["host"]) or C.is_admin(me)):
        return C.fail("Only the person who added it (or the host) can take it out.")
    r.delete()
    _touch(p)
    return C.ok(view=view(p, g))


@anvil.server.callable
def kitty_paid(token, secret, from_id, to_id, amount):
    """Mark a settle-up payment as done ("Jo -> Ana $16"). The payer, the person paid or the host may do it, and it has
    to be one of the payments the page shows right now (so a stale page can't mark the wrong amount)."""
    p, g, err = _load(token, secret)
    if err:
        return err
    kitty, err = _kitty_table()
    if err:
        return err
    me = C.me()
    if g.get_id() not in (from_id, to_id) and not (me is not None and me == p["host"]):
        return C.fail("Only the two people in this payment (or the host) can mark it as paid.")
    guests = list(app_tables.guests.search(party=p))
    k = kitty_view(p, g, guests, False, False) or {"transfers": []}
    cents = _cents(amount)
    if not any(t["from_id"] == from_id and t["to_id"] == to_id and t["cents"] == cents for t in k["transfers"]):
        return C.fail("That payment has changed since the page loaded. Have another look.")
    payer, payee = C.row_by_id(app_tables.guests, from_id), C.row_by_id(app_tables.guests, to_id)
    if payer is None or payee is None:
        return C.fail("That payment has changed since the page loaded. Have another look.")
    kitty.add_row(party=p, guest=payer, kind="paid", what="Paid back", amount=cents / 100.0, to_guest=payee,
                  created=C.now(), is_demo=False)
    _touch(p)
    return C.ok(view=view(p, g))
