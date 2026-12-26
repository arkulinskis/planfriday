import anvil.js
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import KitchenTemplate
from ... import cooking, kits, pf, router, state


class Kitchen(KitchenTemplate):
    """#kitchen/<party id>: the host's cooking timeline (works back from the time on the table, sees when one oven would
    need two temperatures, every time can be moved) and how much to buy. The sums are in cooking.py; the plan is saved
    in the party after every change (Hosting.save_plan) and travels with "Run it again" and the ladle."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.pid, d = args[0] if args else None, self.dom_nodes
        r = state.call("get_plan", self.pid)
        if not r:
            router.go("home")
            return
        p = self.p = r["party"]
        self.dishes, self.heads = r["dishes"], r["heads"]
        self.heads["adults"] = max(1, self.heads["adults"])
        d["back"].setAttribute("href", router.href("p", p["token"]))
        d["party"].textContent = "For %s%s." % (p["title"], ", " + pf.when_text(p) if p.get("chosen") else "")
        self.kit = kits.KITS.get(p.get("theme") or "")
        start = p.get("chosen_time") or (pf.part_time(pf.slot(p["chosen"])[1]) if p.get("chosen") else "19:00")
        m = cooking.minutes(start) + 30
        self.plan: dict = r["plan"] or {"serve": "%02d:%02d" % ((m // 60) % 24, m % 60), "ovens": 1, "unit": pf.units(), "items": []}
        self.serve_box.text = self.plan["serve"]
        self.kit_button.visible = bool(self.kit)
        self.menu_button.visible = any(x["mine"] for x in self.dishes)
        for panel, fn in ((self.oven_panel, self._ovens), (self.unit_panel, self._unit), (self.weight_panel, self._metric)):
            panel.add_event_handler("x-pick", fn)
        self.items_panel.add_event_handler("x-cook", self._changed)
        self.items_panel.add_event_handler("x-cookdel", self._drop)
        self._items()
        self._amounts()

    # ---------------------------------------------------------------- the plan
    def _items(self):
        for i, x in enumerate(self.plan["items"]):
            x["i"], x["unit"] = i, self.plan["unit"]
        self.items_panel.items = self.plan["items"]
        self._draw()

    def _draw(self):
        plan, d = self.plan, self.dom_nodes
        self.no_items.visible = not plan["items"]
        self.oven_panel.items = [{"key": n, "text": t, "role": ["seg"], "on": plan["ovens"] == n} for n, t in ((1, "One"), (2, "Two"))]
        self.unit_panel.items = [{"key": u, "text": "°" + u, "role": ["seg"], "on": plan["unit"] == u} for u in ("C", "F")]
        self.time_panel.items = [{"t": pf.time_label(cooking.clock(r["at"])[:5]) + (" (day before)" if r["at"] < 0 else ""), "text": r["text"], "sub": r["sub"], "kind": r["kind"]}
                                 for r in cooking.timeline(plan)]
        bad = cooking.overlaps(plan)
        self.clash_part.visible = bool(bad)
        if bad:
            a, b = bad[0][0]["item"], bad[0][1]["item"]
            d["clash"].textContent = "One oven, two temperatures: %s wants %d° while %s wants %d°.%s" % (
                a["name"], a["temp"], b["name"], b["temp"], " And %d more like that." % (len(bad) - 1) if len(bad) > 1 else "")
        both = cooking.shares(plan)
        d["share"].textContent = "In the oven together: %s. The temperature fits, so check that the dishes do." % "; ".join(
            "%s and %s" % (a["item"]["name"], b["item"]["name"]) for a, b in both[:3]) if both else ""
        self.safe_panel.items = [{"what": s["text"], "amount": "", "how": "", "source": s["who"], "url": s["url"]}
                                 for s in cooking.safety([x["name"] for x in plan["items"]] + [x["name"] for x in self.dishes])]

    def _changed(self, **e):
        self._draw()
        r = anvil.server.call_s("save_plan", self.pid, self.plan)
        self.dom_nodes["saved"].textContent = "Saved" if r.get("ok") else r.get("error") or "Not saved"

    def _drop(self, i, **e):
        self.plan["items"].pop(i)
        self._items()
        self._changed()

    def _add(self, items):
        room = 24 - len(self.plan["items"])
        self.plan["items"] = self.plan["items"] + [dict(x) for x in items[:room]]
        self._items()
        self._changed()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self._add([kits._s("New dish", 15, 45, "oven", 180 if self.plan["unit"] == "C" else 350)])
        box = anvil.js.get_dom_node(self.items_panel).querySelector(".cook-host:last-child .nm input")
        if box:
            getattr(box, "focus")()
            getattr(box, "select")()

    @handle("menu_button", "click")
    def menu_button_click(self, **event_args):
        have = [x["name"].lower() for x in self.plan["items"]]
        new = [kits._s(x["name"][:60], 15, 45, "oven", 180 if self.plan["unit"] == "C" else 350) for x in self.dishes if x["mine"] and x["name"][:60].lower() not in have]
        if new:
            self._add(new)
        else:
            state.toast("They're all in the plan already.")

    @handle("kit_button", "click")
    def kit_button_click(self, **event_args):
        steps = [dict(x) for x in (self.kit or {}).get("steps", [])]
        if self.plan["unit"] == "F":
            for x in steps:
                x["temp"] = int(round((x["temp"] * 9 / 5 + 32) / 25.0) * 25) if x["temp"] else 0
        self._add(steps)

    @handle("fix_button", "click")
    def fix_button_click(self, **event_args):
        moved = cooking.untangle(self.plan)
        self._items()
        self._changed()
        state.toast("Moved earlier: %s. Keep it warm under foil." % ", ".join(moved), "ok")

    def _ovens(self, key, **e):
        self.plan["ovens"] = key
        self._changed()
        state.refocus(self.oven_panel, key)

    def _unit(self, key, **e):
        if key != self.plan["unit"]:
            for x in self.plan["items"]:
                t = x.get("temp") or 0
                x["temp"] = 0 if not t else int(round((t * 9 / 5 + 32) / 5.0) * 5) if key == "F" else int(round(((t - 32) * 5 / 9) / 5.0) * 5)
            self.plan["unit"] = key
            self._items()
            self._changed()
        state.refocus(self.unit_panel, key)

    @handle("serve_box", "change")
    def serve_box_change(self, **event_args):
        t = str(self.serve_box.text or "")
        if len(t) >= 5:
            self.plan["serve"] = t[:5]
            self._changed()

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()

    # ---------------------------------------------------------------- how much
    def _amounts(self):
        h = self.heads
        metric = self._weights()
        self.adults_n.text, self.kids_n.text, self.dry_n.text = str(h["adults"]), str(h["kids"]), str(h["dry"])
        self.dom_nodes["for_whom"].textContent = "For %s%s." % (state.plural(h["adults"], "adult"), " and " + state.plural(h["kids"], "child", "children") if h["kids"] else "")
        self.qty_panel.items = cooking.quantities(h["adults"], h["kids"], h["dry"], metric)

    def _step(self, k, n):
        h = self.heads
        h[k] = max(0, min(60, h[k] + n))
        h["dry"] = min(h["dry"], h["adults"])
        self._amounts()

    @handle("adults_less", "click")
    def adults_less_click(self, **event_args):
        self._step("adults", -1)

    @handle("adults_more", "click")
    def adults_more_click(self, **event_args):
        self._step("adults", 1)

    @handle("kids_less", "click")
    def kids_less_click(self, **event_args):
        self._step("kids", -1)

    @handle("kids_more", "click")
    def kids_more_click(self, **event_args):
        self._step("kids", 1)

    def _metric(self, key, **e):
        pf.put("weights", key)
        self._amounts()
        state.refocus(self.weight_panel, key)

    def _weights(self):
        metric = (pf.get("weights") or ("lb" if pf.guess_currency() == "$" and pf.units() == "F" else "kg")) == "kg"
        self.weight_panel.items = [{"key": k, "text": t, "role": ["seg"], "on": (k == "kg") == metric} for k, t in (("kg", "kg and litres"), ("lb", "lb and quarts"))]
        return metric

    @handle("dry_less", "click")
    def dry_less_click(self, **event_args):
        self._step("dry", -1)

    @handle("dry_more", "click")
    def dry_more_click(self, **event_args):
        self._step("dry", 1)
