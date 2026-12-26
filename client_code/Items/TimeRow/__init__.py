from anvil import *

from ._anvil_designer import TimeRowTemplate


class TimeRow(TimeRowTemplate):
    """A moment on a timeline: time, what to do, a detail. item = {t, text, sub, kind}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it, d = self.item, self.dom_nodes
        d["t"].textContent, d["w"].textContent, d["s"].textContent = it["t"], it["text"], it.get("sub") or ""
        self.row.classes["k-" + (it.get("kind") or "prep")] = True
