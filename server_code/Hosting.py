"""What a host does beyond the party form (New Dawn round, 2026-12-26): the door code for the day, guests without a phone,
the cooking plan, how children count in the kitty, and "Your turn to host" (the ladle).

The ladle: the host picks one guest; the reply holds a one-time link (#ladle/<token>/<code>), of which only a hash is
kept. Whoever opens it sees the plan without anything about the old guests: name, picture, kit, menu sections and the
host's own cooking times. "Make it mine" copies that into a new party of their own. Passing it again cancels the old link.
"""
import datetime as dt
import re
import secrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Day, Guests, Parties

MAX_STEPS = 24


def _view(p):
    return C.ok(view=Guests.view(p, Parties._host_row(p)))


@anvil.server.callable(require_user=True)
def host_clock(party_id, off):
    """The host's clock (minutes east of UTC), so "on the day" means the host's day."""
    p, err = Parties._own(party_id)
    if err:
        return err
    if not isinstance(off, (int, float)) or not -840 <= off <= 840:
        return C.fail("That clock looks wrong.")
    Day.set_more(p, off=int(off))
    return _view(p)


@anvil.server.callable(require_user=True)
def host_arrival(party_id, data, off):
    """Parking, door code and phone for people who said yes, shown on the day only. Empty fields clear them."""
    p, err = Parties._own(party_id)
    if err:
        return err
    data = data if isinstance(data, dict) else {}
    a = {"parking": C.text(data.get("parking"), 200), "door": C.text(data.get("door"), 80), "phone": C.text(data.get("phone"), 30)}
    if a["phone"] and not re.match(r"^\+?[0-9 ().\-]{5,30}$", a["phone"]):
        return C.fail("That phone number has letters in it.")
    if not isinstance(off, (int, float)) or not -840 <= off <= 840:
        return C.fail("Your device's clock looks wrong, so we can't tell when the day starts.")
    if Day.clock_known(p) and Day.phase(p) == "after" and any(a.values()):
        return C.fail("This party is over, so nobody would see it.")
    if not Day.set_more(p, arrival=a if any(a.values()) else None, off=int(off)):
        return C.fail(Guests.NOT_YET)
    return _view(p)


@anvil.server.callable(require_user=True)
def host_let_in(party_id, guest_id):
    """Someone put their name down on the day itself: the host lets them see the door code."""
    p, err = Parties._own(party_id)
    if err:
        return err
    g = C.row_by_id(app_tables.guests, guest_id)
    if g is None or g["party"] != p:
        return C.fail("That guest is gone.")
    if not Day.set_more(g, door_ok=True):
        return C.fail(Guests.NOT_YET)
    return _view(p)


@anvil.server.callable(require_user=True)
def host_kid_share(party_id, share):
    p, err = Parties._own(party_id)
    if err:
        return err
    if share not in (0, 0.5, 1):
        return C.fail("Children count full, half or not at all.")
    if not Day.set_more(p, kid_share=None if share == 1 else share):
        return C.fail(Guests.NOT_YET)
    return _view(p)


# ----------------------------------------------------------------------------------------------- guests without a phone
@anvil.server.callable(require_user=True)
@tables.in_transaction
def host_save_guest(party_id, guest_id, data):
    """Add Grandma (guest_id None) and answer for her, or change those answers later. Only guests the host added
    themself can be changed this way; everyone else answers for themself."""
    p, err = Parties._own(party_id)
    if err:
        return err
    data = data if isinstance(data, dict) else {}
    name = C.text(data.get("name"), 40)
    if not name:
        return C.fail("Who is it? Type a name.")
    if guest_id is None:
        guests = list(app_tables.guests.search(party=p))
        if len(guests) >= Guests.MAX_GUESTS:
            return C.fail("This guest list is full (%d names)." % Guests.MAX_GUESTS)
        rsvp = data.get("rsvp") if data.get("rsvp") in Guests.RSVPS else "yes"
        full = Guests._full(p, None, rsvp, Guests._plus(data.get("plus")))
        if full:
            return full
        g = app_tables.guests.add_row(party=p, user=None, secret_hash=None, name=name, rsvp=rsvp, plus=0, diet=[], avail={},
                                      created=C.now(), updated=C.now(), is_demo=False)
        if not Day.set_more(g, by_host=True):
            g.delete()
            return C.fail(Guests.NOT_YET)
    else:
        g = C.row_by_id(app_tables.guests, guest_id)
        if g is None or g["party"] != p:
            return C.fail("That guest is gone.")
        if not Day.more(g).get("by_host"):
            return C.fail("%s answers for themself." % g["name"])
    keep = {k: data[k] for k in ("name", "rsvp", "plus", "kids", "dry", "diet", "allergy", "avail") if k in data}
    err = Guests.save_answers(p, g, keep, True)
    if err:
        if guest_id is None:
            g.delete()
        return err
    return _view(p)


# ----------------------------------------------------------------------------------------------- the cooking plan
def _num(v, low, high, default=0):
    try:
        return max(low, min(high, int(v)))
    except (TypeError, ValueError):
        return default


def clean_plan(d):
    """{serve "HH:MM", ovens, unit, items} for the cooking timeline. All numbers in minutes; temp in the plan's own unit."""
    d = d if isinstance(d, dict) else {}
    serve = d.get("serve") if isinstance(d.get("serve"), str) and re.match(r"^([01]\d|2[0-3]):[0-5]\d$", d["serve"]) else "19:30"
    items = []
    for x in (d.get("items") or [])[:MAX_STEPS]:
        if not isinstance(x, dict):
            continue
        n = C.text(x.get("name"), 60)
        if n:
            items.append({"name": n, "prep": _num(x.get("prep"), 0, 600), "cook": _num(x.get("cook"), 0, 1440),
                          "where": x.get("where") if x.get("where") in ("oven", "hob", "cold") else "oven",
                          "temp": _num(x.get("temp"), 0, 600), "rest": _num(x.get("rest"), 0, 720),
                          "early": _num(x.get("early"), -120, 720)})
    return {"serve": serve, "ovens": _num(d.get("ovens"), 1, 2, 1), "unit": "F" if d.get("unit") == "F" else "C", "items": items}


@anvil.server.callable(require_user=True)
def get_plan(party_id):
    """The host's kitchen page: the cooking plan, the dishes on the menu and who is coming, in numbers."""
    p, err = Parties._own(party_id)
    if err:
        return err
    me = C.require_user()
    guests = [g for g in app_tables.guests.search(party=p) if g["rsvp"] == "yes"]
    plus = sum(int(g["plus"] or 0) for g in guests)
    kids, dry = sum(Guests.kids_of(g) for g in guests), sum(Guests.dry_of(g) for g in guests)
    plan = Day.more(p).get("plan")
    dishes = [{"name": d["name"], "mine": d["guest"] is not None and d["guest"]["user"] == me}
              for d in Guests._by_created(app_tables.dishes.search(party=p))]
    return C.ok(party=Guests.party_dict(p), plan=clean_plan(plan) if plan else None, dishes=dishes,
                heads={"adults": len(guests) + plus - kids, "kids": kids, "dry": dry})


@anvil.server.callable(require_user=True)
def save_plan(party_id, plan):
    p, err = Parties._own(party_id)
    if err:
        return err
    if not Day.set_more(p, plan=clean_plan(plan)):
        return C.fail(Guests.NOT_YET)
    return C.ok()


# ----------------------------------------------------------------------------------------------- your turn to host
@anvil.server.callable(require_user=True)
def ladle_pass(party_id, guest_id):
    """Pick who hosts next. Returns the one-time code for their link; an earlier code stops working."""
    p, err = Parties._own(party_id)
    if err:
        return err
    if not (Day.ended(p) or Day.phase(p) == "day"):
        return C.fail("The ladle is passed on the day of the dinner or after it.")
    g = C.row_by_id(app_tables.guests, guest_id)
    if g is None or g["party"] != p or (g["user"] is not None and g["user"] == p["host"]):
        return C.fail("Pick one of your guests.")
    code = secrets.token_urlsafe(12)
    if not Day.set_more(p, ladle={"to": g.get_id(), "name": g["name"], "hash": Guests._hash(code)}):
        return C.fail(Guests.NOT_YET)
    r = _view(p)
    r["code"] = code
    return r


def _ladle(token, code, secret):
    """(party, ladle, error) when this caller holds the ladle: by the link's code or as the picked guest."""
    p = Guests.find_party(token)
    l = Day.more(p).get("ladle") if p is not None else None
    gone = C.fail("This link doesn't work any more. The host may have passed the ladle to someone else.")
    if not isinstance(l, dict):
        return None, None, gone
    g = Guests.identity(p, secret)
    by_code = isinstance(code, str) and len(code) >= 12 and secrets.compare_digest(Guests._hash(code), l.get("hash") or "")
    if not by_code and not (g is not None and g.get_id() == l.get("to")):
        return None, None, gone
    if l.get("used"):
        return None, None, C.fail("The ladle was already taken: the next party exists.")
    return p, l, None


@anvil.server.callable
def ladle_open(token, code=None, secret=None):
    """What gets copied, before anyone signs in. No guests, no dishes of guests, no place, no note from the host."""
    p, l, err = _ladle(token, code, secret)
    if err:
        return err
    plan = Day.more(p).get("plan") or {}
    return C.ok(plan={"title": p["title"], "cover": p["cover"] or "classic", "style": p["style"] or "potluck",
                      "from": C.public_name(p["host"], "Your friend"), "theme": Day.more(p).get("theme"),
                      "menu": [{"name": c, "wanted": int((p["wanted"] or {}).get(c, 1) or 0)} for c in (p["categories"] or [])],
                      "steps": [x["name"] for x in plan.get("items") or []]})


@anvil.server.callable(require_user=True)
@tables.in_transaction
def ladle_take(token, code, secret, tell, off):
    """"Make it mine": a new party of the caller's own on the coming weekend, from the plan alone."""
    me = C.require_user()
    p, l, err = _ladle(token, code, secret)
    if err:
        return err
    if p["host"] == me:
        return C.fail("You hosted this one. Pass the ladle to a guest, or use Run it again.")
    if len(app_tables.parties.search(host=me)) >= Parties.MAX_PARTIES:
        return C.fail("You have %d parties already. Delete a few old ones first." % Parties.MAX_PARTIES)
    slots = [k for k in (p["slots"] or [])]
    today = (C.now() + dt.timedelta(days=1)).date()
    first = min(dt.date.fromisoformat(k.split("|")[0]) for k in slots) if slots else today
    weeks = 1
    while first + dt.timedelta(weeks=weeks) < today:
        weeks += 1
    moved = Parties.clean_slots(["%s|%s" % ((dt.date.fromisoformat(k.split("|")[0]) + dt.timedelta(weeks=weeks)).isoformat(),
                                           k.split("|")[1]) for k in slots])
    q = app_tables.parties.add_row(host=me, token=Parties._new_token(), catalog_no=Parties._catalog_no(), status="open",
                                   title=p["title"], blurb="", location="", style=p["style"], cover=p["cover"], cap=None, slots=moved,
                                   chosen=None, chosen_time=None, categories=list(p["categories"] or []),
                                   wanted=dict(p["wanted"] or {}), wx_place=None, wx_lat=None, wx_lon=None, outdoors=p["outdoors"],
                                   created=C.now(), updated=C.now(), is_demo=False)
    m = Day.more(p)
    Day.set_more(q, off=int(off) if isinstance(off, (int, float)) and -840 <= off <= 840 else None,
                 **{k: m[k] for k in ("theme", "plan") if k in m})
    Parties._host_row(q)
    Day.set_more(p, ladle=dict(l, used=True, next=q.get_id(), tell=bool(tell)))
    return C.ok(id=q.get_id(), token=q["token"])
