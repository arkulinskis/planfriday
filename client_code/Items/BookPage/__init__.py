from anvil import *

from ._anvil_designer import BookPageTemplate
from ... import pf


class BookPage(BookPageTemplate):
    """One dinner in the host's private book (Memory.py). Raises x-edit(id) and x-tear(id)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it, d = self.item, self.dom_nodes
        day = pf.parse(it["day"])
        d["title"].textContent = it["title"]
        d["day"].textContent = "%s %d" % (pf.short_date(day), day.year)
        d["people"].textContent = "Came: " + (", ".join(it["people"]) if it["people"] else "nobody written down")
        d["served"].textContent = "Served: " + (", ".join(x["n"] for x in it["served"]) if it["served"] else "nothing written down")
        out = [x["n"] for x in it["served"] if x["s"] == "out"]
        left = [x["n"] for x in it["served"] if x["s"] == "left"]
        d["out"].textContent = ". ".join(t for t in (("Ran out: " + ", ".join(out)) if out else "", ("Plenty left: " + ", ".join(left)) if left else "") if t)
        d["out"].hidden = not (out or left)
        d["note"].textContent, d["note"].hidden = it.get("note") or "", not it.get("note")
        k = pf.parse(it["keep_until"]) if it.get("keep_until") else None
        d["until"].textContent = "Kept until %s %d" % (pf.short_date(k), k.year) if k else ""

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        if self.parent:
            self.parent.raise_event("x-edit", id=self.item["id"])

    @handle("del_button", "click")
    def del_button_click(self, **event_args):
        if self.parent:
            self.parent.raise_event("x-tear", id=self.item["id"])
