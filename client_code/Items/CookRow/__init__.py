from anvil import *

from ._anvil_designer import CookRowTemplate
from ... import state

WHERE = [("Oven", "oven"), ("Hob or counter", "hob"), ("Fridge", "cold")]


class CookRow(CookRowTemplate):
    """A dish in the cooking plan, all of it editable. item = the plan's own dict (changed in place) + {i, unit}.
    Raises x-cook(redraw) on the panel after a change, x-cookdel(i) for Remove."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.where_drop.items = WHERE
        self.where_drop.selected_value = it.get("where") or "oven"
        self.name_box.text = it["name"]
        for box, k in ((self.prep_box, "prep"), (self.cook_box, "cook"), (self.temp_box, "temp"), (self.rest_box, "rest")):
            box.text = str(it.get(k) or 0)
            state.set_control_attr(box, "min", 0)
            state.set_control_attr(box, "inputmode", "numeric")
        state.set_control_attr(self.name_box, "maxlength", 60)
        self.dom_nodes["temp_l"].textContent = "Oven °" + (it.get("unit") or "C")
        state.set_attr(self.move_part, "aria-label", "Move " + it["name"])
        state.set_control_attr(self.x_button, "aria-label", "Take %s out of the plan" % it["name"])
        self._shift()

    def _shift(self):
        e = int(self.item.get("early") or 0)
        self.temp_part.visible = self.item.get("where") == "oven"
        self.dom_nodes["shift"].textContent = "" if not e else "moved %d min %s" % (abs(e), "earlier" if e > 0 else "later")

    def _read(self):
        it = self.item
        it["name"] = (self.name_box.text or "").strip() or it["name"]
        it["where"] = self.where_drop.selected_value
        for box, k, top in ((self.prep_box, "prep", 600), (self.cook_box, "cook", 1440), (self.temp_box, "temp", 600), (self.rest_box, "rest", 720)):
            try:
                it[k] = max(0, min(top, int(float(str(box.text or 0)))))
            except (TypeError, ValueError):
                it[k] = 0
        self._shift()
        if self.parent:
            self.parent.raise_event("x-cook")

    @handle("name_box", "lost_focus")
    @handle("prep_box", "change")
    @handle("cook_box", "change")
    @handle("temp_box", "change")
    @handle("rest_box", "change")
    @handle("where_drop", "change")
    def any_change(self, **event_args):
        self._read()

    def _move(self, n):
        self.item["early"] = max(-120, min(720, int(self.item.get("early") or 0) + n))
        self._read()

    @handle("earlier_button", "click")
    def earlier_button_click(self, **event_args):
        self._move(5)

    @handle("later_button", "click")
    def later_button_click(self, **event_args):
        self._move(-5)

    @handle("x_button", "click")
    def x_button_click(self, **event_args):
        if self.parent:
            self.parent.raise_event("x-cookdel", i=self.item["i"])
