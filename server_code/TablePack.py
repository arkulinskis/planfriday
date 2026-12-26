"""The printable table pack (New Dawn round, 2026-12-26): menu, place names, dish labels and allergy cards in one style.

Free: allergy cards in every party (they are about safety, so never sold) and the menu in the Sketchbook style.
Lifetime ($5 once): place names, dish labels, and the other five styles. The server decides: a style's fonts, colours and
drawings, and the names and labels, only leave here when the caller may have them. Drawing: theme/assets/pfnd-pack.js.
"""
import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Day, Guests, Lifetime, Preview

# head/body: fonts the page already loads. orn: an SVG drawn in the corners and dividers, in the ink colour ("INK" and
# "SPOT" are replaced by the style's colours). frame: the card's edge.
STYLES = {
    "sketch": {"name": "Sketchbook", "ink": "#2B2A27", "spot": "#6B8E72", "tint": "#FBEFC4", "head": "Caveat Brush", "body": "Nunito",
               "frame": "rough", "upper": False,
               "orn": '<path d="M6 28 C 16 12 26 44 38 26 S 58 14 70 28 S 90 40 104 24" fill="none" stroke="SPOT" stroke-width="3" stroke-linecap="round"/>'},
    "mail": {"name": "Mail order 1962", "ink": "#1F1A14", "spot": "#C62A1F", "tint": "#F2E8D3", "head": "Alfa Slab One", "body": "Source Serif 4",
             "frame": "double", "upper": False,
             "orn": '<path d="M2 25H40M70 25H108" stroke="INK" stroke-width="2.5"/><path d="M55 8l4.500 10.500 11.400 .900-8.700 7.400 2.700 11.100-9.900-6-9.900 6 2.700-11.100-8.700-7.400 11.400-.900z" fill="SPOT"/>'},
    "bistro": {"name": "Bistro", "ink": "#23211E", "spot": "#8C2F39", "tint": "#F6EEE6", "head": "Oswald", "body": "Source Serif 4",
               "frame": "check", "upper": True,
               "orn": '<path d="M10 25H100M10 31H100" stroke="INK" stroke-width="1.400"/><circle cx="55" cy="28" r="7" fill="#fff" stroke="SPOT" stroke-width="2.500"/><circle cx="55" cy="28" r="2.500" fill="SPOT"/>'},
    "candle": {"name": "Candlelight", "ink": "#2A2540", "spot": "#A8741A", "tint": "#F5EFE2", "head": "Yellowtail", "body": "Source Serif 4",
               "frame": "thin", "upper": False,
               "orn": '<path d="M8 40H46M64 40H102" stroke="SPOT" stroke-width="1.600"/><rect x="51" y="22" width="8" height="20" fill="#fff" stroke="INK" stroke-width="1.800"/><path d="M55 20c-5-4-2-9 0-13 2 4 5 9 0 13z" fill="SPOT" stroke="INK" stroke-width="1.400"/>'},
    "garden": {"name": "Garden", "ink": "#2C3B2E", "spot": "#5E7F4F", "tint": "#EAF0E2", "head": "Source Serif 4", "body": "Nunito",
               "frame": "round", "upper": False,
               "orn": '<path d="M6 30C30 22 80 38 104 26" fill="none" stroke="INK" stroke-width="1.800"/><path d="M28 27c-4-10 4-15 10-17 1 8-2 14-10 17zM52 30c-1 10 6 14 13 15 0-8-4-13-13-15zM74 31c-2-10 5-15 12-16 0 8-3 14-12 16z" fill="SPOT" stroke="INK" stroke-width="1.200"/>'},
    "winter": {"name": "Winter evening", "ink": "#1E2F45", "spot": "#9C3B2E", "tint": "#E8EEF3", "head": "Alfa Slab One", "body": "Nunito",
               "frame": "dots", "upper": False,
               "orn": '<path d="M30 8l9 13h-5l8 11H18l8-11h-5zM80 8l9 13h-5l8 11H68l8-11h-5z" fill="#fff" stroke="INK" stroke-width="2"/><path d="M55 12v20M46 17l18 10M64 17L46 27" stroke="SPOT" stroke-width="2.200" stroke-linecap="round"/>'},
}
FREE_STYLE = "sketch"


@anvil.server.callable
def pack_styles():
    """Names and three colours for the style picker (a taste, not the style itself)."""
    return [{"key": k, "name": s["name"], "ink": s["ink"], "spot": s["spot"], "tint": s["tint"], "free": k == FREE_STYLE}
            for k, s in STYLES.items()]


def _party(party_id):
    """The host's own party, or a sample party to try the page with."""
    me = C.require_user()
    p = C.row_by_id(app_tables.parties, party_id)
    if p is None:
        return None, C.fail("That party no longer exists.")
    if p["host"] != me and not p["is_demo"]:
        return None, C.fail("Only the host can print this party's cards.")
    return p, None


@anvil.server.callable(require_user=True)
def table_pack(party_id, style):
    """Everything the printed pack shows. {style, menu, places | None, labels | None, allergies, locked: [...]}"""
    p, err = _party(party_id)
    if err:
        return err
    if style not in STYLES:
        return C.fail("Pick one of the styles.")
    paid = Lifetime.unlocked(C.require_user())
    if style != FREE_STYLE and not paid:
        return C.fail(Lifetime.LOCKED_MESSAGE)
    guests = [g for g in Guests._by_created(app_tables.guests.search(party=p)) if g["rsvp"] == "yes"]
    names = {g.get_id(): g["name"] for g in guests}
    dishes = Guests._by_created(app_tables.dishes.search(party=p))
    menu = []
    for c in Guests.categories(p):
        rows = [{"name": d["name"], "tags": Guests.dish_tags(d["name"], d["note"], d["tags"])} for d in dishes if d["category"] == c]
        if rows:
            menu.append({"cat": c, "dishes": rows})
    s = Day.start_of(p)
    when = "" if s is None else "%s %d %s" % (Preview.DAYS[s.weekday()], s.day, s.strftime("%B"))
    places = []
    for g in guests:
        places.append({"name": g["name"], "small": ""})
        grown = int(g["plus"] or 0) - Guests.kids_of(g)
        places += [{"name": "", "small": "guest of " + g["name"]} for _ in range(grown)]
        places += [{"name": "", "small": "with " + g["name"]} for _ in range(Guests.kids_of(g))]
    allergies = []
    if not p["is_demo"]:
        for g in guests:
            a = Guests.allergy_of(g)
            if a:
                allergies.append({"name": g["name"], "items": a["items"], "text": a["text"], "checks": Guests.allergy_checks(a, dishes)})
            elif "nutfree" in (g["diet"] or []):
                a = {"items": ["nuts"], "text": ""}
                allergies.append({"name": g["name"], "items": ["nuts"], "text": "", "checks": Guests.allergy_checks(a, dishes)})
    labels = [{"name": d["name"], "by": names.get(d["guest"].get_id(), "") if d["guest"] else "",
               "tags": Guests.dish_tags(d["name"], d["note"], d["tags"])} for d in dishes]
    return C.ok(style=dict(STYLES[style], key=style), title=p["title"], host=C.public_name(p["host"], ""), when=when, menu=menu,
                places=places if paid else None, labels=labels if paid else None, allergies=allergies, paid=paid,
                counts={"places": len(places), "labels": len(labels), "allergies": len(allergies)})


@anvil.server.callable(require_user=True)
def pack_parties():
    """The host's parties for the pack page's list, newest first, and the sample."""
    me = C.require_user()
    rows = sorted(app_tables.parties.search(host=me), key=lambda p: C.iso(p["updated"]) or "", reverse=True)
    out = [{"id": p.get_id(), "title": p["title"]} for p in rows[:60]]
    s = app_tables.parties.get(token="sample")
    if s is not None:
        out.append({"id": s.get_id(), "title": s["title"] + " (sample party)"})
    return out

