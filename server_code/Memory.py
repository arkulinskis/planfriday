"""The dinner book: a host's private memory of past dinners (New Dawn round, 2026-12-26). Who came, what was served, what
ran out, so nobody gets the same lasagne twice.

Only the host reads it. What it holds about guests is their first name and their guest id, nothing about allergies,
diets, money or answers. A guest who takes themself off the party's list disappears from the book too (forget_guest,
called by Guests.delete_guest); the host can remove one person from every page at once. Every page has an end date the
host picks (1 to 3 years) and is deleted then: purge() runs when the host opens the book or the home page.

The table `memories` is new: C.table returns None until the live database has it, and the page says so.
"""
import datetime as dt
import re

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Day

KEEP_YEARS = (1, 2, 3)
MAX_PAGES = 300
NOT_YET = "The dinner book switches on after the next app update."


def _table():
    return C.table("memories")


def _day(v):
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _until(day, years):
    try:
        return day.replace(year=day.year + years)
    except ValueError:   # 29 February
        return day.replace(year=day.year + years, day=28)


def _dict(r):
    return {"id": r.get_id(), "title": r["title"] or "", "day": r["day"], "served": Day.plain(r["served"] or []),
            "people": [x["n"] for x in Day.plain(r["people"] or [])], "note": r["note"] or "", "keep_until": r["keep_until"],
            "party": r["party_id"]}


def purge(user):
    """Delete this host's pages whose end date has passed."""
    t = _table()
    if t is None:
        return
    today = C.now().date().isoformat()
    for r in t.search(host=user):
        if r["keep_until"] and r["keep_until"] < today:
            r.delete()


def forget_guest(g):
    """A guest leaves the list: their name leaves the host's book."""
    t = _table()
    p = g["party"]
    if t is None or p is None or p["host"] is None:
        return
    gid = g.get_id()
    for r in t.search(host=p["host"]):
        people = Day.plain(r["people"] or [])
        left = [x for x in people if x.get("g") != gid]
        if len(left) != len(people):
            r["people"] = left


def _mine(page_id):
    t = _table()
    me = C.require_user()
    r = C.row_by_id(t, page_id) if t is not None else None
    return r if r is not None and r["host"] == me else None


@anvil.server.callable(require_user=True)
def book_list():
    """The host's own pages, newest first, and their past parties that have no page yet."""
    me = C.require_user()
    t = _table()
    if t is None:
        return C.ok(ready=False, pages=[], waiting=[])
    purge(me)
    pages = sorted([_dict(r) for r in t.search(host=me)], key=lambda d: d["day"] or "", reverse=True)
    done = {d["party"] for d in pages}
    waiting = [{"id": p.get_id(), "title": p["title"], "day": (p["chosen"] or "").split("|")[0]}
               for p in app_tables.parties.search(host=me)
               if p["chosen"] and p.get_id() not in done and Day.phase(p) in ("day", "after")]
    waiting.sort(key=lambda w: w["day"], reverse=True)
    return C.ok(ready=True, pages=pages, waiting=waiting)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def book_start(party_id):
    """A new page filled in from one of the host's own parties: who said yes and the dishes on the menu."""
    me = C.require_user()
    t = _table()
    if t is None:
        return C.fail(NOT_YET)
    p = C.row_by_id(app_tables.parties, party_id)
    if p is None or p["host"] != me:
        return C.fail("Only the host can write this page.")
    old = t.get(host=me, party_id=party_id)
    if old is not None:
        return C.ok(page=_dict(old))
    day = _day((p["chosen"] or "").split("|")[0])
    if day is None:
        return C.fail("Lock in the day first, then there is a dinner to remember.")
    people = [{"n": g["name"], "g": g.get_id()} for g in app_tables.guests.search(party=p)
              if g["rsvp"] == "yes" and g["user"] != me]
    served, seen = [], set()
    for d in app_tables.dishes.search(party=p):
        if d["name"].lower() not in seen:
            seen.add(d["name"].lower())
            served.append({"n": d["name"], "s": ""})
    r = t.add_row(host=me, party_id=party_id, title=p["title"], day=day.isoformat(), served=served, people=people, note="",
                  keep_until=_until(day, 1).isoformat(), created=C.now(), updated=C.now())
    return C.ok(page=_dict(r))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def book_save(page_id, data):
    """Change a page: {title, day, served: [{n, s: "" | "out" | "left"}], people: [names], note, years}. page_id None makes
    a page for a dinner that never had a party here."""
    me = C.require_user()
    t = _table()
    if t is None:
        return C.fail(NOT_YET)
    data = data if isinstance(data, dict) else {}
    title = C.text(data.get("title"), 80)
    day = _day(data.get("day"))
    if len(title) < 2:
        return C.fail("Give this dinner a name.")
    if day is None or not dt.date(2000, 1, 1) <= day <= C.now().date() + dt.timedelta(days=1):
        return C.fail("Pick the day it happened.")
    served, seen = [], set()
    for x in (data.get("served") or [])[:40]:
        n = C.text(x.get("n") if isinstance(x, dict) else x, 80)
        if n and n.lower() not in seen:
            seen.add(n.lower())
            s = x.get("s") if isinstance(x, dict) else ""
            served.append({"n": n, "s": s if s in ("out", "left") else ""})
    r = None
    if page_id is not None:
        r = _mine(page_id)
        if r is None:
            return C.fail("That page is gone.")
    known = {x["n"]: x.get("g") for x in Day.plain(r["people"] or [])} if r is not None else {}
    people = []
    for n in (data.get("people") or [])[:60]:
        n = C.text(n, 40)
        if n and n not in [x["n"] for x in people]:
            people.append({"n": n, "g": known.get(n)})
    years = data.get("years") if data.get("years") in KEEP_YEARS else None
    fields = {"title": title, "day": day.isoformat(), "served": served, "people": people,
              "note": C.text(data.get("note"), 600, multiline=True), "updated": C.now()}
    if years or r is None:
        until = _until(day, years or 1)
        if until <= C.now().date():
            return C.fail("That dinner is too long ago for this end date. Keep it longer.")
        fields["keep_until"] = until.isoformat()
    if r is not None:
        r.update(**fields)
    else:
        if len(t.search(host=me)) >= MAX_PAGES:
            return C.fail("Your book is full (%d pages). Delete an old one first." % MAX_PAGES)
        r = t.add_row(host=me, party_id=None, created=C.now(), **fields)
    return C.ok(page=_dict(r))


@anvil.server.callable(require_user=True)
def book_delete(page_id):
    r = _mine(page_id)
    if r is not None:
        r.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def book_forget(name):
    """Take one person off every page."""
    me = C.require_user()
    t = _table()
    n = 0
    for r in t.search(host=me) if t is not None else []:
        people = Day.plain(r["people"] or [])
        left = [x for x in people if x["n"] != name]
        if len(left) != len(people):
            r["people"] = left
            n += 1
    return C.ok(pages=n)


@anvil.server.callable(require_user=True)
def book_hints(party_id):
    """For the kitchen page: dishes the people coming now have already had at this host's table (matched by first name)."""
    me = C.require_user()
    p = C.row_by_id(app_tables.parties, party_id)
    t = _table()
    if p is None or p["host"] != me or t is None:
        return C.ok(hints=[])
    coming = {re.sub(r"\s.*", "", g["name"]).lower() for g in app_tables.guests.search(party=p)
              if g["rsvp"] == "yes" and g["user"] != me}
    out = []
    for r in sorted(t.search(host=me), key=lambda r: r["day"] or "", reverse=True):
        if r["party_id"] == party_id:
            continue
        both = [x["n"] for x in Day.plain(r["people"] or []) if re.sub(r"\s.*", "", x["n"]).lower() in coming]
        if both:
            out.append({"day": r["day"], "title": r["title"], "people": both,
                        "served": [x["n"] for x in Day.plain(r["served"] or [])][:8],
                        "out": [x["n"] for x in Day.plain(r["served"] or []) if x.get("s") == "out"][:6]})
    return C.ok(hints=out[:4])
