from anvil import *

from ._anvil_designer import BookTemplate
from ... import pf, state


class Book(BookTemplate):
    """#book: the host's private dinner book (Memory.py). Pages end on the date the host picked."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.pages: list = []
        self.wait_panel.add_event_handler("x-pick", self._start)
        self.pages_panel.add_event_handler("x-edit", self._edit)
        self.pages_panel.add_event_handler("x-tear", self._tear)
        self.people_panel.add_event_handler("x-pick", self._forget)
        self._load()
        if args:
            self._start(args[0])

    def _load(self):
        r: dict = state.call("book_list") or {"ready": False, "pages": [], "waiting": []}
        self.pages = r["pages"]
        self.soon.visible, self.ready.visible = not r["ready"], bool(r["ready"])
        self.wait_part.visible = bool(r["waiting"])
        self.wait_panel.items = [{"key": w["id"], "text": "%s, %s" % (w["title"], pf.short_date(pf.parse(w["day"]))), "role": ["btn", "btn-sm", "ic-plus"]} for w in r["waiting"]]
        self.empty.visible = not self.pages
        self.find_part.visible = len(self.pages) > 1
        names = sorted({n for p in self.pages for n in p["people"]})
        self.people_part.visible = bool(names)
        self.people_panel.items = [{"key": n, "text": n + " ✕", "label": "Take %s off every page" % n, "role": ["btn", "btn-sm"]} for n in names]
        self._show()

    def _show(self):
        q = (self.find_box.text or "").strip().lower()
        self.pages_panel.items = [p for p in self.pages if not q or any(q in n.lower() for n in p["people"])]

    @handle("find_box", "change")
    def find_box_change(self, **event_args):
        self._show()

    def _open(self, page):
        from ...Dialogs.BookEdit import BookEdit
        if alert(BookEdit(page=page), buttons=[], role="app-dialog", dismissible=False):
            state.toast("Written down.", "ok")
        self._load()

    def _start(self, key, **e):
        r = state.call("book_start", key)
        if r:
            self._open(r["page"])

    def _edit(self, id, **e):
        self._open([p for p in self.pages if p["id"] == id][0])

    def _tear(self, id, **e):
        if confirm("This page is deleted. It can't be undone.", title="Tear out this page?", buttons=[("Cancel", False), ("Tear it out", True)], role="app-dialog"):
            state.call("book_delete", id)
            self._load()

    def _forget(self, key, **e):
        if confirm("Their name goes from every page. The dishes stay.", title="Forget %s?" % key, buttons=[("Cancel", False), ("Forget", True)], role="app-dialog"):
            state.call("book_forget", key)
            self._load()

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        self._open(None)
