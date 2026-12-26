from anvil import *
from anvil.js import window

from ._anvil_designer import PassLadleTemplate
from ... import pf, state


class PassLadle(PassLadleTemplate):
    """"Your turn to host": the host picks a guest and sends them the one-time link (Hosting.ladle_pass)."""

    def __init__(self, view=None, **properties):
        super().__init__(**properties)
        self.V = view or {}
        keen = self.V["ladle"].get("volunteers") or []
        self.guests = [g for g in self.V["guests"] if not g.get("is_host") and g["rsvp"] != "no"]
        self.guests.sort(key=lambda g: g["name"] not in keen)
        self.who_panel.items = [{"key": g["id"], "text": g["name"] + (" (offered)" if g["name"] in keen else ""), "role": ["btn", "btn-sm"]} for g in self.guests]
        self.who_panel.add_event_handler("x-pick", self._pick)
        self.link_part.visible = False
        state.set_control_attr(self.link_box, "readonly", "")
        state.set_control_attr(self.link_box, "aria-label", "The link for the next host")

    def _pick(self, key, **e):
        p = self.V["party"]
        r = state.call("ladle_pass", p["id"], key)
        if not r:
            return
        name = [g["name"] for g in self.guests if g["id"] == key][0]
        self.url = pf.site() + "/#ladle/%s/%s" % (p["token"], r["code"])
        self.text = "Your turn to host, %s! Here's the whole plan from %s, ready to use:" % (name, p["title"])
        self.link_box.text = self.url
        self.dom_nodes["done"].textContent = "The ladle goes to %s. Send them this link:" % name
        self.dom_nodes["wa"].setAttribute("href", "https://wa.me/?text=" + str(window.encodeURIComponent(self.text + " " + self.url)))
        self.share_button.visible = pf.can_share()
        self.pick_part.visible, self.link_part.visible = False, True

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        ok = pf.copy(self.text + " " + self.url)
        state.toast("Copied. Send it to them!" if ok else "Select the link and copy it by hand.", "ok" if ok else "error")

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        pf.share("Your turn to host", self.text, self.url)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
