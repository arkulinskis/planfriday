import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import LadleTemplate
from ... import pf, router, state


class Ladle(LadleTemplate):
    """#ladle/<token>/<code>: "Your turn to host" (Hosting.ladle_open, ladle_take). The picked guest can also open
    #ladle/<token> from the party page: this browser's guest secret stands in for the code."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.token, self.code = (list(args) + ["", None])[:2] if args else ("", None)
        self.secret = pf.secret(self.token)
        r = anvil.server.call("ladle_open", self.token, self.code, self.secret)
        self.gone_part.visible, self.plan_part.visible = not r.get("ok"), bool(r.get("ok"))
        if not r.get("ok"):
            self.dom_nodes["why"].textContent = r.get("error") or ""
            return
        p = r["plan"]
        self.art.cover = p["cover"]
        self.dom_nodes["from"].textContent = p["from"]
        menu = ", ".join("%d %s" % (m["wanted"], m["name"].lower()) if m["wanted"] else m["name"].lower() for m in p["menu"] if m["name"] != "Something else")
        rows = [{"a": "The party", "b": p["title"]}, {"a": "Kind", "b": pf.STYLE_NAMES.get(p["style"], "")}, {"a": "Menu", "b": menu or "open"}]
        if p["steps"]:
            rows.append({"a": "Cooking times", "b": ", ".join(p["steps"])})
        self.facts_panel.items = rows
        me = bool(state.me())
        self.take_button.visible = self.tell_box.visible = me
        self.signin.visible = self.signin_note.visible = not me
        if not me:
            router.remember_after(window.location.hash)   # back here after signing in

    @handle("take_button", "click")
    def take_button_click(self, **event_args):
        r = state.call("ladle_take", self.token, self.code, self.secret, bool(self.tell_box.checked), pf.clock_off())
        if r:
            state.toast("It's yours. Check the days, then send your link.", "ok")
            router.go("edit", r["id"])
