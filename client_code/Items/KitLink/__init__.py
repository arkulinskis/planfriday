from anvil import *

from ._anvil_designer import KitLinkTemplate
from ... import router


class KitLink(KitLinkTemplate):
    """A theme kit as a picture with its name (the landing page). item = {key, name, cover}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.art.cover = self.item["cover"]
        self.dom_nodes["name"].textContent = self.item["name"]
        self.dom_nodes["link"].setAttribute("href", router.href("kit", self.item["key"]))
