from anvil import *

from ._anvil_designer import AllergyRowTemplate
from ... import pf


class AllergyRow(AllergyRowTemplate):
    """One guest's allergy line, with the dishes whose own words name it: "check this one", never "this is safe".
    item = {name, mine, items, text, share, checks: [{dish, items}]} (Guests.allergies_view)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it, d = self.item, self.dom_nodes
        d["name"].textContent = "You:" if it.get("mine") else it["name"] + ":"
        d["words"].textContent = pf.allergy_words(it)
        ch = it.get("checks") or []
        d["checks"].textContent = "Check first: " + "; ".join(
            "%s (%s)" % (c["dish"], ", ".join(pf.allergen(k).lower() for k in c["items"])) for c in ch) if ch else ""
        d["checks"].hidden = not ch
