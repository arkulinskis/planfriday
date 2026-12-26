from anvil import *
from anvil.js import window

from ._anvil_designer import LandingTemplate
from ... import pf, state

# The app's video on the Addanapp YouTube channel (APP_MAKER/youtube/manifest.json), shown in the Watch section.
YT_VIDEO = "BcuiQniLhmg"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "BqifgGkmtaI"


class Landing(LandingTemplate):
    """#landing (Persuade): the first screen is a 3D dinner table (theme/assets/pfnd-table3d.js): every tap seats a friend
    who brings a dish, and the sixth one gets the day stamped. Then parties opened on this device, how it works, what the page
    does before, during and after the evening, the printable table cards, the kits, questions, videos."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        self.guest_cta.visible = not me
        self.member_cta.visible = bool(me)
        self.kits_panel.items = [{"key": i["key"], "name": i["name"], "cover": i["cover"]} for i in pf.IDEAS]
        self.dom_nodes["band_title"].textContent = pf.band_title()
        if me:
            self.dom_nodes["band_link"].setAttribute("href", "#new")
            self.dom_nodes["band_link"].textContent = "Host a party"
        device = [v for v in pf.visited() if not str(v.get("token", "")).startswith("sample")]
        self.device_sec.visible = bool(device) and not me
        self.device_panel.items = device
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)

    def _play(self, event):
        """Swap the video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_VIDEO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Plan Friday video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')


    def _play_howto(self, event):
        """Swap the how-to video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame_howto"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_HOWTO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Plan Friday how-to video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    @handle("", "show")
    def form_show(self, **event_args):
        eng = getattr(window, "PFTable", None)
        if eng and not getattr(self, "_table", False):
            self._table = True
            eng.landing(self.dom_nodes["hero"])
        s = state.call_quiet("lifetime_status") or {}
        words = ("$%g once" % s["price"]) if s.get("gate") else "free right now"
        self.dom_nodes["price"].textContent = self.dom_nodes["price2"].textContent = words
