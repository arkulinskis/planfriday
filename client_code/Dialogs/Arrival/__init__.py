from anvil import *

from ._anvil_designer import ArrivalTemplate
from ... import state


class Arrival(ArrivalTemplate):
    """The host's day-of details (Hosting.host_arrival). Closes with {door, parking, phone} or None."""

    def __init__(self, arrival=None, **properties):
        super().__init__(**properties)
        a = arrival or {}
        self.door_box.text, self.park_box.text, self.phone_box.text = a.get("door") or "", a.get("parking") or "", a.get("phone") or ""
        for b, n in ((self.door_box, 80), (self.park_box, 200), (self.phone_box, 30)):
            state.set_control_attr(b, "maxlength", n)
            state.set_control_attr(b, "autocomplete", "off")
        state.set_control_attr(self.phone_box, "inputmode", "tel")

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.raise_event("x-close-alert", value={"door": self.door_box.text or "", "parking": self.park_box.text or "", "phone": self.phone_box.text or ""})
