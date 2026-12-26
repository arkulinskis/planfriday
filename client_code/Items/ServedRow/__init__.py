from anvil import *

from ._anvil_designer import ServedRowTemplate
from ... import state


class ServedRow(ServedRowTemplate):
    """How a dish went. item = {n, s: "" | "out" | "left"} (changed in place)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["n"].textContent = self.item["n"]
        state.set_attr(self.seg, "aria-label", "How it went: " + self.item["n"])
        self._show()

    def _show(self):
        for b, k in ((self.b_ok, ""), (self.b_out, "out"), (self.b_left, "left")):
            on = self.item.get("s", "") == k
            b.role = ["seg", "on"] if on else ["seg"]
            state.set_control_attr(b, "aria-pressed", "true" if on else "false")

    def _pick(self, k):
        self.item["s"] = k
        self._show()

    @handle("b_ok", "click")
    def b_ok_click(self, **event_args):
        self._pick("")

    @handle("b_out", "click")
    def b_out_click(self, **event_args):
        self._pick("out")

    @handle("b_left", "click")
    def b_left_click(self, **event_args):
        self._pick("left")
