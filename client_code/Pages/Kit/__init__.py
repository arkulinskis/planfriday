from anvil import *
from anvil.js import window

from ._anvil_designer import KitTemplate
from ... import kits, pf, router, state


class Kit(KitTemplate):
    """#kit/<idea>: a theme kit anyone can use: shopping list for your number of people, the evening's timing, what to
    play. "Host this one" fills in the party form (#new/<idea>)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        i = pf.idea(args[0] if args else "") or pf.idea("raclette")
        self.key, self.kit = i["key"], kits.KITS[i["key"]]
        self.heads = {"adults": 6, "kids": 0, "dry": 0}
        d = self.dom_nodes
        d["name"].textContent, d["line"].textContent = i["name"], self.kit["line"]
        d["use"].setAttribute("href", router.href("new", self.key))
        d["music"].textContent, d["game"].textContent = self.kit["music"], self.kit["game"]
        self.art.cover = i["cover"]
        self.time_panel.items = [{"t": kits.when(m), "text": t, "kind": "serve" if m == 0 else "prep"} for m, t in self.kit["timing"]]
        self.weight_panel.add_event_handler("x-pick", self._metric)
        self._amounts()

    def _amounts(self):
        h = self.heads
        h["adults"] = max(1, h["adults"])
        metric = self._weights()
        self.adults_n.text, self.kids_n.text = str(h["adults"]), str(h["kids"])
        self.list_panel.items = [{"a": what, "b": kits.amount(per, unit, h["adults"], h["kids"], metric)} for what, per, unit in self.kit["list"]]

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()

    def _step(self, k, n):
        h = self.heads
        h[k] = max(0, min(60, h[k] + n))
        h["dry"] = min(h["dry"], h["adults"])
        self._amounts()

    @handle("adults_less", "click")
    def adults_less_click(self, **event_args):
        self._step("adults", -1)

    @handle("adults_more", "click")
    def adults_more_click(self, **event_args):
        self._step("adults", 1)

    @handle("kids_less", "click")
    def kids_less_click(self, **event_args):
        self._step("kids", -1)

    @handle("kids_more", "click")
    def kids_more_click(self, **event_args):
        self._step("kids", 1)

    def _metric(self, key, **e):
        pf.put("weights", key)
        self._amounts()
        state.refocus(self.weight_panel, key)

    def _weights(self):
        metric = (pf.get("weights") or ("lb" if pf.guess_currency() == "$" and pf.units() == "F" else "kg")) == "kg"
        self.weight_panel.items = [{"key": k, "text": t, "role": ["seg"], "on": (k == "kg") == metric} for k, t in (("kg", "kg and litres"), ("lb", "lb and quarts"))]
        return metric
