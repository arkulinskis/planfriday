import json

import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import CardsTemplate
from ... import lifetime, pf, router, state

PARTS = [("menu", "Menu"), ("places", "Place names"), ("labels", "Dish labels"), ("allergies", "Allergy cards")]


class Cards(CardsTemplate):
    """#cards/<party id>: the printable table pack (server TablePack.py, drawing theme/assets/pfnd-pack.js). Free: allergy
    cards, and the menu in the Sketchbook style. Lifetime: place names, dish labels, five more styles. Only hosts come here."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.styles = anvil.server.call("pack_styles")
        parties = anvil.server.call("pack_parties")
        ids = [p["id"] for p in parties]
        self.pid = args[0] if args and args[0] in ids else ids[0] if ids else None
        self.style, self.parts = "sketch", ["menu", "places", "labels", "allergies"]
        self.size = pf.get("paper") or ("letter" if str(window.navigator.language or "").endswith(("US", "CA")) else "a4")
        self.party_drop.items = [(p["title"], p["id"]) for p in parties]
        self.party_drop.selected_value = self.pid
        self.size_panel.add_event_handler("x-pick", self._size)
        self.style_panel.add_event_handler("x-pick", self._style)
        self.part_panel.add_event_handler("x-pick", self._part)
        self.D: dict = {}
        self._load()

    @handle("", "show")
    def form_show(self, **event_args):
        self._draw()   # the preview needs its width, which it only has on the page

    def _load(self):
        if self.pid:
            r = state.call("table_pack", self.pid, self.style)
            if r:
                self.D = r
        self._draw()

    def _draw(self):
        D, d = self.D, self.dom_nodes
        if not D:
            return
        lock = lifetime.gate_on() and not D["paid"]
        self.size_panel.items = [{"key": k, "text": t, "role": ["seg"], "on": self.size == k} for k, t in (("a4", "A4"), ("letter", "Letter"))]
        self.style_panel.items = [{"key": s["key"], "text": s["name"] + (" (Lifetime)" if lock and not s["free"] else ""), "role": ["btn", "btn-sm", "pfs-" + s["key"]], "on": self.style == s["key"]} for s in self.styles]
        self.part_panel.items = [{"key": k, "text": t + (" (Lifetime)" if lock and k in ("places", "labels") else ""), "role": ["pt-tog"],
                                  "on": k in self.parts and not (lock and k in ("places", "labels"))} for k, t in PARTS]
        self.offer_part.visible = lock
        if lock:
            s = lifetime.status()
            n = D["counts"]
            d["offer"].textContent = "%s and %s, plus five more styles: $%g once, for every party you host from now on." % (
                state.plural(n["places"], "place name"), state.plural(n["labels"], "dish label"), s.get("price") or 0)
        eng = getattr(window, "PFPack", None)
        n = eng.show(d["preview"], json.dumps(D), self.size, ",".join(self.parts)) if eng else 0
        self.print_button.enabled = bool(n)
        why = "Nothing to print yet: nobody wrote down an allergy." if self.parts == ["allergies"] else "Pick something to print."
        d["count"].textContent = state.plural(int(n), "sheet") + " of paper" if n else why

    @handle("party_drop", "change")
    def party_drop_change(self, **event_args):
        self.pid = self.party_drop.selected_value
        router.replace("cards", self.pid)
        self._load()

    def _size(self, key, **e):
        self.size = key
        pf.put("paper", key)
        self._draw()
        state.refocus(self.size_panel, key)

    def _style(self, key, **e):
        free = [s["free"] for s in self.styles if s["key"] == key][0]
        if not free and not lifetime.gate("This style"):
            return
        self.style = key
        self._load()
        state.refocus(self.style_panel, key)

    def _part(self, key, **e):
        if key in ("places", "labels") and not lifetime.gate(dict(PARTS)[key]):
            return
        if key in self.parts:
            self.parts.remove(key)
        else:
            self.parts.append(key)
        self._draw()
        state.refocus(self.part_panel, key)

    @handle("offer_button", "click")
    def offer_button_click(self, **event_args):
        lifetime.offer()

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        eng = getattr(window, "PFPack", None)
        if eng:
            getattr(eng, "print")()
