import anvil.server
from anvil import *

from ._anvil_designer import BookEditTemplate
from ... import pf, state


class BookEdit(BookEditTemplate):
    """One page of the dinner book. Saves itself (Memory.book_save) and closes with True, or None."""

    def __init__(self, page=None, **properties):
        super().__init__(**properties)
        p = page or {}
        self.page_id = p.get("id")
        self.title_box.text, self.day_box.text = p.get("title") or "", p.get("day") or pf.iso(pf.today())
        self.people_box.text, self.note_box.text = ", ".join(p.get("people") or []), p.get("note") or ""
        self.served = [dict(x) for x in p.get("served") or []]
        self.served_panel.items = self.served
        until = pf.parse(p["keep_until"]).year - pf.parse(p["day"]).year if p.get("keep_until") else 1
        self.keep_drop.items = [("1 year", 1), ("2 years", 2), ("3 years", 3)]
        self.keep_drop.selected_value = until if until in (1, 2, 3) else 1
        for b, n in ((self.title_box, 80), (self.dish_box, 80), (self.note_box, 600)):
            state.set_control_attr(b, "maxlength", n)
        state.set_control_attr(self.dish_box, "aria-label", "Add a dish")

    @handle("add_button", "click")
    @handle("dish_box", "pressed_enter")
    def add_button_click(self, **event_args):
        n = (self.dish_box.text or "").strip()
        if n:
            self.served = self.served + [{"n": n, "s": ""}]
            self.served_panel.items = self.served
            self.dish_box.text = ""
            self.dish_box.focus()

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        extra = (self.dish_box.text or "").strip()   # typed but not added yet: don't lose it
        served = self.served + ([{"n": extra, "s": ""}] if extra else [])
        r = anvil.server.call("book_save", self.page_id, {
            "title": self.title_box.text or "", "day": str(self.day_box.text or ""), "people": (self.people_box.text or "").split(","),
            "served": served, "note": self.note_box.text or "", "years": self.keep_drop.selected_value})
        if r.get("ok"):
            self.raise_event("x-close-alert", value=True)
        else:
            self.msg.text, self.msg.visible = r.get("error") or "That didn't work.", True
