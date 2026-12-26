from anvil import *

from ._anvil_designer import QtyRowTemplate


class QtyRow(QtyRowTemplate):
    """How much of one thing to buy, and who says so. item = {what, amount, how, source, url}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it, d = self.item, self.dom_nodes
        d["what"].textContent, d["amount"].textContent = it["what"], it["amount"]
        src, url = it.get("source") or "", it.get("url")
        d["how"].textContent = (it.get("how") or "") + ("." if src and it.get("how") else "")
        d["src"].hidden = not url
        if url:
            d["src"].setAttribute("href", url)
            d["src"].textContent = src
        d["rule"].textContent = "" if url else src
