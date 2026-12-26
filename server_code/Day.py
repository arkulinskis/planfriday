"""What time it is at the party, and the small `more` column (New Dawn round, 2026-12-26).

`more` is one simpleObject column on parties and on guests. It holds everything newer than the November version, so the
live database needs a single new column per table and the app keeps working before the schema is accepted (C.col).
  parties.more: off (host's clock, minutes east of UTC), theme (catalogue idea), hide_addr, kid_share (1 | 0.5 | 0),
                arrival {parking, door, phone}, plan (cooking timeline), ladle (who hosts next)
  guests.more:  allergy {items, text, share}, kids, dry, late {min, day}, by_host, door_ok, wants_next
None of it may leave the server except through Guests.view, which decides per viewer.

phase(p): None (no day locked in), "before", "day" or "after", on the host's clock. The day runs from midnight to the
next midnight, or six hours after the start for a late supper.
"""
import datetime as dt

from . import common as C

# When each part of the day starts (same as PARTS in client_code/pf.py).
PART_START = {"brunch": "10:30", "lunch": "12:30", "afternoon": "15:00", "dinner": "19:00", "late": "21:30"}


def plain(v):
    """A simpleObject value as ordinary dicts and lists."""
    if isinstance(v, dict):
        return {str(k): plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    return v


def more(row):
    v = C.col(row, "more")
    return plain(v) if isinstance(v, dict) else {}


def set_more(row, **changes):
    """Change some keys of `more` (None removes a key). False while the live database has no such column."""
    m = more(row)
    for k, v in changes.items():
        if v is None:
            m.pop(k, None)
        else:
            m[k] = v
    return C.set_col(row, "more", m)


def clock_known(p):
    return isinstance(more(p).get("off"), (int, float))


def local_now(p):
    off = more(p).get("off")
    off = int(off) if isinstance(off, (int, float)) else 0
    return C.now().replace(tzinfo=None) + dt.timedelta(minutes=off)


def start_of(p):
    """The locked-in start as a naive datetime on the host's clock, or None."""
    key = p["chosen"]
    if not key or "|" not in key:
        return None
    day, part = key.split("|", 1)
    hm = p["chosen_time"] or PART_START.get(part, "19:00")
    try:
        return dt.datetime.strptime(day + " " + hm[:5], "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def window(p):
    s = start_of(p)
    if s is None:
        return None
    day = dt.datetime(s.year, s.month, s.day)
    return day, max(day + dt.timedelta(days=1), s + dt.timedelta(hours=6))


def phase(p):
    w = window(p)
    if w is None:
        return None
    now = local_now(p)
    return "before" if now < w[0] else "day" if now < w[1] else "after"


def ended(p):
    """The party is over: its day has passed, or (no day locked in) every slot has."""
    if p["chosen"]:
        return phase(p) == "after"
    days = [str(k).split("|")[0] for k in (p["slots"] or [])]
    return bool(days) and max(days) < local_now(p).date().isoformat()
