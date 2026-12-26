from anvil import *

from ._anvil_designer import GuestAnswersTemplate
from ... import pf, state


class GuestAnswers(GuestAnswersTemplate):
    """Two dialogs in one. full=False: a guest's own allergies ("Allergies in one line"). full=True: the host answers for
    someone without a phone. Closes with the changes for Guests.save_answers, or None."""

    def __init__(self, guest=None, full=False, host="The host", **properties):
        super().__init__(**properties)
        g = guest or {}
        a = g.get("allergy") or {}
        self.full, d = full, self.dom_nodes
        self.v: dict = {"rsvp": g.get("rsvp") or "yes", "plus": g.get("plus") or 0, "kids": g.get("kids") or 0, "dry": g.get("dry") or 0,
                  "diet": list(g.get("diet") or []), "items": list(a.get("items") or [])}
        d["title"].textContent = ("Answer for " + g["name"] if g else "Someone without a phone") if full else "Your allergies, in one line"
        d["lead"].textContent = "Add Grandma and answer for her. Everybody sees that you did." if full else \
            "%s sees this beside the menu, with the dishes worth a second look." % host
        d["alg_l"].textContent = "Allergic to"
        d["privacy"].textContent = ("Ask first if they mind you writing this down. " if full else "") + \
            "Other guests only see a number, like \"1 nut allergy\"" + ("." if full else ", unless you tick the box.") + \
            " It's for this party only and goes when the party is deleted, or when you remove it here."
        self.full_part.visible = full
        self.share_part.visible = not full
        self.clear_button.visible = not full and bool(a)
        self.name_box.text = g.get("name") or ""
        self.text_box.text = a.get("text") or ""
        self.share_box.checked = bool(a.get("share"))
        state.set_control_attr(self.name_box, "maxlength", 40)
        state.set_control_attr(self.text_box, "maxlength", 140)
        for n, w in (("plus", "extra people"), ("kids", "children"), ("dry", "people not drinking alcohol")):
            state.set_control_attr(getattr(self, n + "_less"), "aria-label", "Fewer " + w)
            state.set_control_attr(getattr(self, n + "_more"), "aria-label", "More " + w)
        self.rsvp_panel.add_event_handler("x-pick", self._rsvp)
        self.diet_panel.add_event_handler("x-pick", self._diet)
        self.alg_panel.add_event_handler("x-pick", self._item)
        self._draw()

    def _draw(self):
        v = self.v
        v["kids"] = max(0, min(v["plus"], v["kids"]))
        v["dry"] = max(0, min(1 + v["plus"] - v["kids"], v["dry"]))
        self.rsvp_panel.items = [{"key": k, "text": t, "role": ["seg"], "on": v["rsvp"] == k} for k, t in (("yes", "Coming"), ("maybe", "Maybe"), ("no", "Can't"))]
        self.plus_n.text, self.kids_n.text, self.dry_n.text = str(v["plus"]), str(v["kids"]), str(v["dry"])
        self.diet_panel.items = [{"key": k, "text": n, "role": ["pt-tog"], "on": k in v["diet"]} for k, n in pf.DIETS if k != "nutfree"]
        self.alg_panel.items = [{"key": k, "text": n, "role": ["pt-tog"], "on": k in v["items"]} for k, n in pf.ALLERGENS]

    def _rsvp(self, key, **e):
        self.v["rsvp"] = key
        self._draw()
        state.refocus(self.rsvp_panel, key)

    def _flip(self, lst, key):
        if key in lst:
            lst.remove(key)
        else:
            lst.append(key)
        self._draw()

    def _diet(self, key, **e):
        self._flip(self.v["diet"], key)
        state.refocus(self.diet_panel, key)

    def _item(self, key, **e):
        self._flip(self.v["items"], key)
        state.refocus(self.alg_panel, key)

    def _step(self, k, n):
        self.v[k] = max(0, min(6, self.v[k] + n))
        self._draw()

    @handle("plus_less", "click")
    def plus_less_click(self, **event_args):
        self._step("plus", -1)

    @handle("plus_more", "click")
    def plus_more_click(self, **event_args):
        self._step("plus", 1)

    @handle("kids_less", "click")
    def kids_less_click(self, **event_args):
        self._step("kids", -1)

    @handle("kids_more", "click")
    def kids_more_click(self, **event_args):
        self._step("kids", 1)

    @handle("dry_less", "click")
    def dry_less_click(self, **event_args):
        self._step("dry", -1)

    @handle("dry_more", "click")
    def dry_more_click(self, **event_args):
        self._step("dry", 1)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("clear_button", "click")
    def clear_button_click(self, **event_args):
        self.raise_event("x-close-alert", value={"allergy": None})

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        v = self.v
        out = {"allergy": {"items": v["items"], "text": (self.text_box.text or "").strip(), "share": bool(self.share_box.checked) and not self.full}}
        if self.full:
            name = (self.name_box.text or "").strip()
            if not name:
                self.msg.text, self.msg.visible = "Who is it? Type a name.", True
                return
            out.update(name=name, rsvp=v["rsvp"], plus=v["plus"], kids=v["kids"], dry=v["dry"], diet=v["diet"])
        self.raise_event("x-close-alert", value=out)
