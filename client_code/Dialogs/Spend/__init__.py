from anvil import *

from ._anvil_designer import SpendTemplate
from ... import pf, state


class Spend(SpendTemplate):
    """"I spent ...": what for and how much (0.01 to 5000). Closes with {"what", "amount", "who"} or None.
    The server checks everything again (Guests.kitty_add)."""

    def __init__(self, party=None, **properties):
        super().__init__(**properties)
        p = party or {}
        self.dom_nodes["party"].textContent = p.get("title") or ""
        self.dom_nodes["cur"].textContent = pf.currency(p)
        state.set_control_attr(self.what_box, "maxlength", 60)
        state.set_control_attr(self.amount_box, "aria-label", "How much, in " + pf.currency(p))
        state.set_control_attr(self.amount_box, "maxlength", 80)
        self._who("all")
        state.set_control_attr(self.amount_box, "inputmode", "decimal")

    def _who(self, who):
        self.who = who
        for b, k in ((self.all_button, "all"), (self.drinks_button, "drinks")):
            b.role = ["seg", "on"] if who == k else ["seg"]
        self.dom_nodes["who_hint"].textContent = "Guests who said they don't drink alcohol, and children, pay nothing of this." if who == "drinks" else ""

    @handle("all_button", "click")
    def all_button_click(self, **event_args):
        self._who("all")

    @handle("drinks_button", "click")
    def drinks_button_click(self, **event_args):
        self._who("drinks")

    @handle("what_box", "pressed_enter")
    def what_box_pressed_enter(self, **event_args):
        state.focus(self.amount_box)

    @handle("amount_box", "pressed_enter")
    def amount_box_pressed_enter(self, **event_args):
        self.save_button_click()

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    def _say(self, text):
        self.msg.text, self.msg.visible = text, True

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        what = (self.what_box.text or "").strip()
        raw = str(self.amount_box.text if self.amount_box.text is not None else "").strip().replace(",", ".")
        parts = [x for x in raw.replace("+", " ").split() if x]   # "18.40 + 6.25": two receipts, one line
        if not what:
            self._say("What was it for? The wine, the roast...")
            return
        try:
            amount = round(sum(float(x) for x in parts), 2)
        except (TypeError, ValueError):
            self._say("How much was it? Type a number, like 24.50, or a sum, like 18.40 + 6.25.")
            return
        if not 0.01 <= amount <= 5000:
            self._say("An amount from 0.01 to 5000, please.")
            return
        self.raise_event("x-close-alert", value={"what": what, "amount": amount, "who": self.who})
