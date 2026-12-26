import json

import anvil.js
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import PartyTemplate
from ... import pf, router, state

ANS = [("yes", "✓", "Free"), ("maybe", "~", "Maybe"), ("no", "✕", "Can't")]
GROUPS = [("yes", "Coming"), ("maybe", "Maybe"), ("no", "Can't make it")]


class Party(PartyTemplate):
    """#p/<token>: the page behind the link the host sends. Anyone with the link; no account needed.
    Guests add their name (guest_join; this browser keeps the secret it gets back, pf.secret), then RSVP, tick the
    days they're free, say what they're bringing and write in the guestbook. The host also gets the share box and the
    host tools (lock in the day, close RSVPs, edit, run it again, delete). Every guest action and host tool returns
    the whole view (Guests.view), so the page redraws from one reply. It refreshes itself quietly every 30 seconds
    while nobody is typing and no dialog is open."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.token = args[0] if args else ""
        self.secret = pf.secret(self.token)
        self.V: dict = {}
        self._last, self._timer = "", None
        self.slots_panel.add_event_handler("x-ans", self._answer)
        self.slots_panel.add_event_handler("x-lock", self._lock_key)
        self.cats_panel.add_event_handler("x-bring", self._bring)
        self.cats_panel.add_event_handler("x-deldish", self._deldish)
        self.notes_panel.add_event_handler("x-delnote", self._delnote)
        self.groups_panel.add_event_handler("x-kick", self._kick)
        self.diets_panel.add_event_handler("x-pick", self._diet)
        self.kitty_panel.add_event_handler("x-delkitty", self._delkitty)
        self.transfers_panel.add_event_handler("x-paid", self._paid)
        self.groups_panel.add_event_handler("x-editguest", self._edit_guest)
        self.late_panel.add_event_handler("x-pick", self._late)
        self.asks_panel.add_event_handler("x-pick", self._let_in)
        self.kid_panel.add_event_handler("x-pick", self._kid_share)
        self._table_json = ""
        self._pick_fn = anvil.js.report_exceptions(self._seat_tapped)
        self._nudge_auto, self._nudge_mode, self._nudge_open = "", "", False
        state.set_control_attr(self.nudge_box, "aria-label", "Your message to the group")
        state.set_control_attr(self.link_box, "readonly", "")
        state.set_control_attr(self.link_box, "aria-label", "Party link")
        state.set_control_attr(self.join_name, "autocomplete", "given-name")
        state.set_control_attr(self.join_name, "maxlength", 40)
        state.set_control_attr(self.note_box, "maxlength", 600)
        self._tick_fn = anvil.js.report_exceptions(self._tick)
        self._load(False)
        if self.V.get("is_host") and self.V.get("clock") is False and not self.V["party"].get("demo"):
            day = pf.slot(self.V["party"]["slots"][0])[0] if self.V["party"].get("slots") else None
            state.call_quiet("host_clock", self.V["party"]["id"], pf.clock_off(day))   # "on the day" means the host's day
        if self.V and self.V.get("is_host") and pf.get("justMade") == self.token:
            pf.put("justMade", None)
            pf.confetti()
            self._just_made = True

    # ---------------------------------------------------------------- loading
    def _load(self, quiet):
        try:
            r = (anvil.server.call_s if quiet else anvil.server.call)("party_view", self.token, self.secret)
        except Exception:
            if quiet:
                return
            raise
        if r.get("missing"):
            pf.forget(self.token)
            self.missing_part.visible, self.page_part.visible = True, False
            return
        s = json.dumps(r["view"], sort_keys=True)
        if s == self._last:
            return
        self.V, self._last = r["view"], s
        pf.remember(self.V["party"])
        window.document.title = self.V["party"]["title"] + " · Plan Friday"
        self._draw()

    def _took(self, r):
        if not r:
            return r
        if r.get("secret"):
            self.secret = r["secret"]
            pf.set_secret(self.token, self.secret)
        if r.get("view"):
            self.V = r["view"]
            self._last = json.dumps(self.V, sort_keys=True)
            self._draw()
        return r

    def _call(self, fn, *args):
        """A guest action: the link and this browser's secret go first."""
        return self._took(state.call(fn, self.token, self.secret, *args))

    def _host(self, fn, *args):
        """A host tool: works on the party id and needs the account."""
        return self._took(state.call(fn, self.V["party"]["id"], *args))

    @handle("", "show")
    def form_show(self, **event_args):
        if self._timer is None:
            self._timer = window.setInterval(self._tick_fn, 30000)
        self._table3d(fresh=True)
        if getattr(self, "_just_made", False):
            self._just_made = False
            node = state.control(self.link_box)
            node.scrollIntoView({"block": "center"})
            getattr(node, "select")()

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._timer is not None:
            window.clearInterval(self._timer)
            self._timer = None

    def _tick(self):
        if window.document.hidden or window.PF.dialogOpen() or window.PF.typingIn(anvil.js.get_dom_node(self)):
            return
        self._load(True)

    # ---------------------------------------------------------------- drawing
    def _draw(self):
        V = self.V
        p, st, me = V["party"], V["stats"], V.get("me")
        past = pf.all_past(p)
        self.missing_part.visible, self.page_part.visible = False, True
        signed_in = bool(state.me())
        self.sample_bar.visible = bool(p.get("demo"))
        self.copy_sample_button.visible = signed_in
        self.sample_signup.visible = not signed_in
        self._hero(p, st, past)
        self._answers(p, st, me)
        self._today(p, me)
        self._ladle_bar()
        self._share(p)
        self._nudge()
        self._slip(p, me)
        self._when(p, st, me)
        self._menu(p, st)
        self._kitty(p, me)
        self._book(me)
        self._guests(p, st)
        self._table(st)
        self._allergies(st)
        self._table3d()

    def _hero(self, p, st, past):
        d = self.dom_nodes
        self.hero_art.cover = p["cover"]
        stamp = "RSVPs closed" if p["status"] == "closed" else "Been & gone" if past else ""
        self.hero_stamp.visible = bool(stamp)
        self.hero_stamp.classes["navy"] = p["status"] != "closed"
        d["stamp_text"].textContent = stamp
        d["hero_no"].textContent = pf.STYLE_NAMES.get(p["style"], "Potluck") + (", outdoors" if p.get("outdoors") else "")
        d["hero_title"].textContent = p["title"]
        d["meta_host"].textContent = "Hosted by " + (p.get("host_name") or "")
        self.blurb.text, self.blurb.visible = p.get("blurb") or "", bool(p.get("blurb"))
        money = p.get("money")
        self.chip_part.visible = bool(money)
        if money:  # on the invitation itself, before anyone RSVPs (money talk belongs here, never after dinner)
            d["chip_amt"].textContent = pf.cash(money["amount"], money.get("currency"))
            d["chip_for"].textContent = (", " + money["note"]) if money.get("note") else ""
        host = self.V.get("is_host")
        self._weather(p, st)
        self.again_note.visible = bool(host and past and not p.get("demo"))

    def _answers(self, p, st, me):
        """The four questions a guest opens the link with: when, where, who, what do I bring."""
        V, d = self.V, self.dom_nodes
        host, demo = V.get("is_host"), p.get("demo")
        self.when_on.visible = bool(p.get("chosen"))
        if p.get("chosen"):
            day, part = pf.slot(p["chosen"])
            d["a_when"].textContent = "%s, %s" % (pf.day_name(day), pf.time_label(p.get("chosen_time") or pf.part_time(part)))
            d["a_when2"].textContent = "%s, %s. It's on!" % (pf.short_date(day), pf.part_label(part).lower())
            d["gcal_link"].setAttribute("href", pf.google_cal(p))
        else:
            best = st.get("best")
            d["a_when"].textContent = "Not decided yet"
            d["a_when2"].textContent = state.plural(len(p["slots"]), "option") + (". Best so far: %s, %s" % (pf.slot_words(best), pf.short_date(pf.slot(best)[0])) if best else ". Waiting for answers")
        self.lock_best_button.visible = bool(host and st.get("best") and not demo)
        self.tick_button.visible = not demo and not p.get("chosen") and not host
        self.when_tbd.visible = not p.get("chosen") and (self.lock_best_button.visible or self.tick_button.visible)
        a = V.get("arrival")
        if p.get("place_hidden"):
            d["a_where"].textContent, d["a_where2"].textContent = "Shown when you say yes", ""
        else:
            d["a_where"].textContent = p.get("location") or "Ask " + pf.host_first(p)
            d["a_where2"].textContent = ("Only people who said yes see this" if p.get("hide_addr") else "") if host else \
                "Door code and parking show here on the day" if a and not a.get("open") and a.get("why") == "day" else ""
        yes, maybe = [g["name"] for g in V["guests"] if g["rsvp"] == "yes"], [g["name"] for g in V["guests"] if g["rsvp"] == "maybe"]
        d["a_who"].textContent = "%d coming" % st["heads"] + (" of %d seats" % p["cap"] if p.get("cap") else "")
        d["a_who2"].textContent = pf.names_text(yes) + (". Maybe: " + pf.names_text(maybe) if maybe else "")
        mine = [x["name"] for x in V["dishes"] if me and x.get("guest_id") == me["id"]]
        wanted = pf.nudge_lists(V)["wanted"]
        d["a_bring"].textContent = pf.names_text(mine) if mine else "Nothing yet" if me else "Your choice"
        d["a_bring2"].textContent = "On the menu. Thank you!" if mine else ("Still wanted: " + pf.names_text(wanted)) if wanted else "The menu is covered, so just bring yourself"
        self.dish_part.visible = not demo and not mine and not (me and me["rsvp"] == "no")

    def _today(self, p, me):
        """The day itself: door code and parking for people who said yes (the server decides), one tap for "running late"
        and, for the host, who joined today and still waits for the code."""
        V, d = self.V, self.dom_nodes
        host, a, day = V.get("is_host"), V.get("arrival") or {}, V.get("phase") == "day" and not p.get("demo")
        on_list = bool(me) and me["rsvp"] == "yes"
        self.today_part.visible = bool(day and (on_list or host))
        if not self.today_part.visible:
            return
        d["today_h"].textContent = "It's today"
        got = {k: (a.get(k) or "") if a.get("open") else "" for k in ("door", "parking", "phone")}
        self.door_part.visible = any(got.values())
        for k, row in (("door", "door"), ("parking", "park"), ("phone", "phone")):
            d[row + "_row"].hidden = not got[k]
            d[row].textContent = got[k]
        d["phone"].setAttribute("href", "tel:" + "".join(c for c in got["phone"] if c in "+0123456789"))
        late = [g for g in V["guests"] if g.get("late")]
        notes = ["Running late: " + ", ".join("%s, about %d min" % (g["name"], g["late"]) for g in late) + "."] if late else []
        if a.get("why") == "ask":
            notes.append("You joined today, so ask %s to show you the door code." % pf.host_first(p))
        if host and any(got.values()):
            notes.append("Everyone who said yes sees this today. It's deleted tomorrow.")
        d["today_note"].textContent = " ".join(notes)
        d["today_note"].hidden = not notes
        self.late_part.visible = on_list and not host
        mine = (me or {}).get("late")
        d["late_q"].textContent = "They know: about %d minutes late." % mine if mine else "Running late? One tap tells everyone."
        self.late_panel.items = [{"key": n, "text": "%d min" % n, "label": "I'm about %d minutes late" % n, "role": ["pt-tog"], "on": mine == n} for n in (10, 20, 30, 45, 60)] + \
            ([{"key": 0, "text": "On time after all", "role": ["pt-tog"]}] if mine else [])
        asks = [g for g in V["guests"] if g.get("ask_door")] if any(got.values()) else []
        self.asks_part.visible = bool(asks)
        self.asks_panel.items = [{"key": g["id"], "text": "Show it to " + g["name"], "role": ["btn", "btn-sm", "ic-check"]} for g in asks]

    def _ladle_bar(self):
        l, d, p = self.V.get("ladle") or {}, self.dom_nodes, self.V["party"]
        self.ladle_part.visible = bool(l.get("mine") or l.get("next"))
        if l.get("mine"):
            d["ladle_t"].textContent = "%s passed you the ladle: your turn to host. The plan is ready, without the old guest list." % pf.host_first(p)
            d["ladle_a"].textContent = "See the plan"
            d["ladle_a"].setAttribute("href", router.href("ladle", p["token"]))
        elif l.get("next"):
            d["ladle_t"].textContent = "%s has the ladle now. The next one: %s." % (l["next"]["host_name"], l["next"]["title"])
            d["ladle_a"].textContent = "Open the next party"
            d["ladle_a"].setAttribute("href", router.href("p", l["next"]["token"]))

    def _allergies(self, st):
        """Beside the menu: every line for the host, your own, and the ones people chose to share. Others: a count."""
        rows, d, V = self.V.get("allergies") or [], self.dom_nodes, self.V
        n = st.get("allergies") or {}
        self.alg_part.visible = bool(rows or n)
        self.alg_panel.items = rows
        names = ["%d %s %s" % (c, pf.allergen_one(k), "allergy" if c == 1 else "allergies") for k, c in n.items()]
        d["alg_h"].textContent = "Allergies at this table" + (": " + ", ".join(names) if names and not V.get("is_host") else "")
        d["alg_src"].setAttribute("href", pf.ALLERGEN_SOURCE)

    # ---------------------------------------------------------------- the table in 3D (theme/assets/pfnd-table3d.js)
    def _table3d(self, fresh=False):
        """The real guests around the table with their dishes. The same facts are in words on the page, so without WebGL
        nothing is missing: the party's picture stays."""
        if not self.V:
            return
        V, p = self.V, self.V["party"]
        alg = {a["id"]: a for a in V.get("allergies") or []}
        seats: list = []
        for g in [g for g in V["guests"] if g["rsvp"] != "no"]:
            a = alg.get(g["id"])
            dish = [x for x in V["dishes"] if x.get("guest_id") == g["id"]]
            seats.append({"id": g["id"], "name": g["name"].split(" ")[0][:12], "dish": dish[0]["name"] if dish else "", "cat": dish[0]["category"] if dish else "",
                          "me": bool(g.get("mine")), "maybe": g["rsvp"] == "maybe", "late": g.get("late") or 0,
                          "allergy": ("no " + pf.allergen(a["items"][0]).lower() if a["items"] else "allergy") if a else ""})
        self._seats: list = seats
        left = max(0, p["cap"] - V["stats"]["heads"]) if p.get("cap") else 1
        if p.get("chosen"):
            sday, part = pf.slot(p["chosen"])
            words = "%s %s" % (pf.day_name(sday, True), pf.clock(p.get("chosen_time") or pf.part_time(part)))
        else:
            words = ("Maybe " + pf.day_name(pf.slot(V["stats"]["best"])[0])) if V["stats"].get("best") else "Which day?"
        first = {}
        for x in V["dishes"]:
            first.setdefault(x.get("guest_id"), x["id"])
        shown = [g["id"] for g in V["guests"] if g["rsvp"] != "no"]
        extras = [{"dish": x["name"], "cat": x["category"]} for x in V["dishes"] if x.get("guest_id") not in shown or first[x.get("guest_id")] != x["id"]]
        js = json.dumps({"seats": seats, "extras": extras[:10], "day": words, "on": bool(p.get("chosen")), "empty": 0 if V.get("me") or p["status"] == "closed" or p.get("chosen") else min(1, left)})
        eng, node = getattr(window, "PFTable", None), self.dom_nodes["table3d"]
        self.dom_nodes["table_cap"].textContent = self.dom_nodes["table_cap"].textContent or "The table so far. Tap someone to see what they bring."
        if eng and fresh:
            eng.mount(node, js, self._pick_fn)
        elif eng and js != self._table_json:
            eng.update(node, js)
        self._table_json = js

    def _seat_tapped(self, i):
        i = int(i)
        if i < 0:
            self._need_name()
            return
        s = self._seats[i]
        self.dom_nodes["table_cap"].textContent = "%s%s %s" % (s["name"], " (maybe)" if s["maybe"] else "", ("brings %s" % s["dish"]) if s["dish"] else "hasn't picked a dish yet")

    def _weather(self, p, st):
        """The weather check: for the locked-in day, else the leading one, else the first slot with a forecast."""
        w, d = self.V.get("weather"), self.dom_nodes
        host = self.V.get("is_host")
        self.wx_hint.visible = not w and bool(host) and not p.get("demo")
        d["wx_edit_link"].setAttribute("href", router.href("edit", p["id"]))
        self.wx_box.visible = self.wx_credit.visible = bool(w)
        if not w:
            return
        key = p.get("chosen") or st.get("best")
        f = w["slots"].get(key) if key else None
        if not f:
            ahead = [k for k in p["slots"] if w["slots"].get(k) and not pf.is_past(k)]
            key = ahead[0] if ahead else None
            f = w["slots"].get(key) if key else None
        town = (w.get("place") or "").split(",")[0]
        d["wx_updated"].textContent = ((" · updated " + state.ago(w["updated"])) if w.get("updated") else "") + \
            ("" if w.get("ok") else " · the weather service is slow to answer, so this may be a little old")
        self.wx_ic.visible = self.units_seg.visible = bool(f)
        if not f:
            d["wx_label"].textContent = "Weather check · " + town
            d["wx_big"].textContent = ""
            d["wx_small"].textContent = "This weekend has been and gone." if all(pf.is_past(k) for k in p["slots"]) else \
                "The forecast opens about two weeks ahead. Check back closer to the day."
            d["wx_advice"].textContent = ""
            return
        kind = pf.wx_kind(f.get("code"), f.get("hour"))
        self.wx_art.wx = f
        d["wx_label"].textContent = "Weather check · %s · %s" % (pf.slot_label(key), town)
        d["wx_big"].textContent = "%s, %s" % (kind[1], pf.temp(f.get("temp")))
        d["wx_small"].textContent = "%d%% chance of rain · wind %s" % (f.get("rain") or 0, pf.wind(f.get("wind"))) + \
            (" · high %s, low %s" % (pf.temp(f["tmax"]), pf.temp(f.get("tmin"))) if f.get("tmax") is not None else "")
        d["wx_advice"].textContent = pf.advice(f, w.get("outdoors"))
        u = pf.units()
        self.u_c.classes["on"], self.u_f.classes["on"] = u == "C", u == "F"

    def _share(self, p):
        host = bool(self.V.get("is_host"))
        demo = bool(p.get("demo"))
        url, text = pf.party_url(p["token"]), pf.invite_text(p)
        enc = window.encodeURIComponent
        self.share_box.visible = host
        self.pass_card.visible = not host and not demo
        d = self.dom_nodes
        for sms, wa, mail in (("sms_link", "wa_link", "mail_link"), ("sms2_link", "wa2_link", "mail2_link")):
            d[sms].setAttribute("href", "sms:?&body=" + str(enc(text)))
            d[wa].setAttribute("href", "https://wa.me/?text=" + str(enc(text)))
            d[mail].setAttribute("href", "mailto:?subject=" + str(enc("Invitation: " + p["title"])) + "&body=" + str(enc(text)))
        d["kitchen_link"].setAttribute("href", router.href("kitchen", p["id"]))
        d["cards_link"].setAttribute("href", router.href("cards", p["id"]))
        d["kit_link"].setAttribute("href", router.href("kit", p.get("theme") or ""))
        d["kit_link"].hidden = not p.get("theme")
        for k in ("sheet_link", "sheet2_link"):
            d[k].setAttribute("href", router.href("sheet", p["token"]))
        self.share_button.visible = self.share2_button.visible = pf.can_share()
        if not host:
            return
        self.link_box.text = url
        closed = p["status"] == "closed"
        self.status_badge.visible = not demo
        self.status_badge.text = "RSVPs closed" if closed else "Taking RSVPs"
        self.status_badge.role = ["badge", "badge-bad" if closed else "badge-good"]
        self.edit_link.visible = self.addguest_button.visible = not demo
        over = self.V.get("phase") in ("day", "after")
        self.arrival_button.visible = not demo and self.V.get("phase") != "after"
        a = self.V.get("arrival") or {}
        self.arrival_button.text = "Change door code and parking" if a.get("door") or a.get("parking") or a.get("phone") else "Door code and parking"
        l = self.V.get("ladle") or {}
        self.ladle_button.visible = not demo and over
        self.ladle_button.text = "%s has the ladle" % l["name"] + ("" if l.get("used") else ". Pass it on?") if l.get("name") else "Pass the ladle: who hosts next?"
        self.ladle_button.enabled = not l.get("used")
        d["book_link"].hidden = demo or not over
        d["book_link"].setAttribute("href", router.href("book", p["id"]))
        state.set_attr(self.edit_link, "href", router.href("edit", p["id"]))
        self.lock_button.visible = not demo and not p.get("chosen")
        self.unlock_button.visible = not demo and bool(p.get("chosen"))
        self.status_button.visible = not demo
        self.status_button.text = "Reopen RSVPs" if closed else "Close RSVPs"
        self.status_button.role = ["btn", "btn-sm", "ic-check" if closed else "ic-x"]
        self.delete_button.visible = not demo

    def _due(self, p):
        """The "answer by" stamp in the join slip and over the slots: 'Answer by Friday 6 pm · 3 h left', then
        'Time's up: Ana is choosing the day' (answers still count). Nothing without a deadline or once the day is set."""
        text, over = pf.deadline_text(p), bool((pf.deadline(p) or {}).get("over"))
        for box, node in ((self.due_slip, "due_slip_t"), (self.due_when, "due_when_t")):
            box.visible = bool(text)
            box.classes["over"] = over
            self.dom_nodes[node].textContent = text

    def _slip(self, p, me):
        self.join_slip.visible = not me
        self.mine_slip.visible = bool(me)
        self._due(p)
        if not me:
            blocked = "This is a sample party, so the guest list is just for show." if p.get("demo") else \
                "The host has closed RSVPs for this party." if p["status"] == "closed" else ""
            self.blocked_note.text, self.blocked_note.visible = blocked, bool(blocked)
            self.join_form.visible = not blocked
            if not self.join_name.text:
                self.join_name.text = self.V.get("suggest_name") or pf.get("name", "") or ""
            self.signin_hint.visible = not state.me() and not p.get("demo")
            return
        closed = p["status"] == "closed" and not self.V.get("is_host")
        head = {"yes": "You're coming, ", "maybe": "Maybe coming, "}.get(me["rsvp"], "Not this time, ")
        self.dom_nodes["mine_title"].textContent = head + me["name"] + ("" if me["rsvp"] == "no" else "!")
        for b, k in ((self.r_yes, "yes"), (self.r_maybe, "maybe"), (self.r_no, "no")):
            b.role = ["seg", "rsvp-" + k] + (["on"] if me["rsvp"] == k else [])
            b.enabled = not closed
            state.set_control_attr(b, "aria-pressed", "true" if me["rsvp"] == k else "false")
        self.plus_n.text = "+%d" % me["plus"]
        self.plus_less.enabled = self.plus_more.enabled = not closed
        state.set_control_attr(self.plus_less, "aria-label", "Fewer extra people")
        state.set_control_attr(self.plus_more, "aria-label", "More extra people")
        for part, k, top in ((self.kids_part, "kids", me["plus"]), (self.dry_part, "dry", 1 + me["plus"] - (me.get("kids") or 0))):
            n = me.get(k) or 0
            part.visible = k != "kids" or me["plus"] > 0
            less, lab, more = getattr(self, k + "_less"), getattr(self, k + "_n"), getattr(self, k + "_more")
            lab.text, less.enabled, more.enabled = str(n), n > 0, n < top
            state.set_control_attr(less, "aria-label", "Fewer " + ("children" if k == "kids" else "people not drinking alcohol"))
            state.set_control_attr(more, "aria-label", "More " + ("children" if k == "kids" else "people not drinking alcohol"))
        self.diets_panel.items = [{"key": k, "text": n, "role": ["pt-tog"], "on": k in me["diet"]} for k, n in pf.DIETS]
        alg = me.get("allergy")
        self.dom_nodes["my_alg"].textContent = ("Your allergies: " + pf.allergy_words(alg) + (" (shown with your name)" if alg["share"] else " (only the host sees your name)")) if alg else \
            "Allergic to something? One line, and the host sees it beside the menu."
        self.allergy_button.text = "Change it" if alg else "Add an allergy"
        self.next_button.text = "You offered to host next. Take it back" if me.get("wants_next") else "I could host the next one"
        self.next_button.visible = not me.get("is_host")
        self.dom_nodes["book_note"].textContent = "" if me.get("is_host") else \
            "%s may keep a private dinner book: first names and dishes, never allergies. Taking yourself off this list takes you out of the book too." % pf.host_first(p)
        self.closed_note.visible = closed
        self.forget_part.visible = not me.get("is_host")

    def _when(self, p, st, me):
        V = self.V
        host = V.get("is_host")
        can = bool(me) and me["rsvp"] != "no" and not p.get("chosen") and not (p["status"] == "closed" and not host)
        W = (V.get("weather") or {}).get("slots") or {}
        driest = None
        if V.get("weather") and V["weather"].get("outdoors"):
            for k in p["slots"]:
                if W.get(k) and not pf.is_past(k) and (driest is None or (W[k].get("rain") or 0) < (W[driest].get("rain") or 0)):
                    driest = k
            if driest and len([k for k in p["slots"] if W.get(k)]) < 2:
                driest = None
        names = {g["id"]: g["name"] for g in V["guests"]}
        my_id = me["id"] if me else None
        rows = []
        for k in p["slots"]:
            day, part = pf.slot(k)
            t = st["slots"].get(k) or {"yes": [], "maybe": [], "no": []}
            past, chosen = pf.is_past(k), p.get("chosen") == k
            time = pf.time_label(p["chosen_time"]) if chosen and p.get("chosen_time") else pf.time_label(pf.part_time(part))
            sub = "· %s · %d free" % (time, len(t["yes"])) + (", %d maybe" % len(t["maybe"]) if t["maybe"] else "") + (" · past" if past else "")
            chips = [{"name": names.get(i, "?"), "kind": "", "me": i == my_id} for i in t["yes"]] + \
                    [{"name": names.get(i, "?"), "kind": "maybe", "me": i == my_id} for i in t["maybe"]]
            rows.append({"key": k, "day": pf.day_name(day, True), "date": pf.short_date(day), "part": pf.part_label(part), "sub": sub,
                         "wx": W.get(k), "driest": driest == k, "chips": chips, "mine": (me["avail"].get(k) if me else None) or "",
                         "can": can and not past, "chosen": chosen, "best": not p.get("chosen") and st.get("best") == k,
                         "dim": bool(p.get("chosen")) and not chosen, "past": past and not chosen,
                         "lock": bool(host) and not p.get("chosen") and not p.get("demo"), "label": pf.slot_label(k)})
        self.slots_panel.items = rows
        hint = "The host locked in the day. See you there!" if p.get("chosen") else "Put your name down above to answer." if not me else \
            "You said you can't come. Change your RSVP to answer." if me["rsvp"] == "no" else "Tap ✓ free, ~ maybe or ✕ can't for each one."
        self.dom_nodes["when_hint"].textContent = hint

    def _menu(self, p, st):
        V, d = self.V, self.dom_nodes
        menu = st["menu"]
        still = ["%d × %s" % (menu[c]["wanted"] - menu[c]["have"], c.lower()) for c in menu if menu[c]["have"] < menu[c]["wanted"]]
        pct = int(round(100.0 * st["filled"] / st["wanted_total"])) if st["wanted_total"] else 0
        d["dish_count"].textContent = state.plural(st["dishes"], "dish", "dishes") + " promised"
        self.meter_row.visible = bool(st["wanted_total"])
        d["filled"].textContent = "%d of %d filled" % (st["filled"], st["wanted_total"])
        d["still"].textContent = ("Still wanted: " + ", ".join(still[:4]) + ("…" if len(still) > 4 else "")) if still else "Every section is covered. Bravo!"
        d["meter"].setAttribute("aria-valuenow", str(pct))
        d["meter_bar"].style.width = "%d%%" % pct
        open_ = not p.get("demo")
        cats = [c for c in p["categories"] if menu.get(c) and (menu[c]["wanted"] or menu[c]["have"] or c != "Something else")]
        if "Something else" not in cats:
            cats.append("Something else")
        items = []
        for c in cats:
            m = menu.get(c) or {"wanted": 0, "have": 0}
            dishes = []
            for x in V["dishes"]:
                if x["category"] != c:
                    continue
                dishes.append({"id": x["id"], "name": x["name"], "by": x["by"] + (" · serves %d" % x["serves"] if x.get("serves") else ""),
                               "tags": [{"text": pf.tag_label(t), "role": ["badge", "badge-bad" if t == "nuts" else "badge-warn" if t == "spicy" else "badge-good"]} for t in x["tags"]],
                               "note": x.get("note") or "", "can_remove": bool(x.get("can_remove")) and open_})
            need = ("Covered" if m["have"] >= m["wanted"] else "%d wanted" % (m["wanted"] - m["have"])) if m["wanted"] else ""
            items.append({"cat": c, "need": need, "have": m["have"], "wanted": m["wanted"], "dishes": dishes,
                          "empty": "Nobody yet. Could it be you?" if m["wanted"] else "Anything else you'd like to bring.",
                          "open": open_, "bring": "I'll bring " + ("something" if c == "Something else" else "one")})
        self.cats_panel.items = items

    # ---------------------------------------------------------------- the kitty
    def _kitty(self, p, me):
        """The kitty under the menu: what people spent, the fair split by heads, where everyone stands and the
        fewest payments to settle up (Guests.kitty_math). Hidden while the live database has no kitty table."""
        K, d = self.V.get("kitty"), self.dom_nodes
        self.kitty_sec.visible = K is not None
        if K is None:
            return
        cur, demo, host = pf.currency(p), bool(p.get("demo")), bool(self.V.get("is_host"))
        rows = [r for r in K["rows"]]
        spent = [r for r in rows if r["kind"] == "spent"]
        chip = pf.chip_in_text(p)
        self.kitty_chip.visible = bool(chip)
        d["kitty_chip_t"].textContent = (chip + ". Use the kitty for what people actually spent.") if chip else ""
        d["kitty_count"].textContent = (pf.cents_cash(K["total"], cur) + " spent") if spent else "Split it fairly"
        self.kitty_empty.visible = not rows
        self.kitty_sum.visible = bool(spent)
        if spent:
            if not K["heads"]:
                d["kitty_big"].textContent = "Total " + pf.cents_cash(K["total"], cur)
                d["kitty_small"].textContent = "Nobody has said yes yet, so there's nobody to split it with."
            elif K.get("uneven"):
                d["kitty_big"].textContent = "Total %s for %s" % (pf.cents_cash(K["total"], cur), state.plural(K["heads"], "person", "people"))
                d["kitty_small"].textContent = "Shared by who eats and who drinks: drinks lines go to adults who drink alcohol" + (
                    {0.5: ", children count half.", 0: ", children pay nothing."}.get(K.get("kid_share"), ".") if K.get("kids") else ".")
            else:
                d["kitty_big"].textContent = "Total %s ÷ %s = %s each" % (
                    pf.cents_cash(K["total"], cur), state.plural(K["heads"], "person", "people"), pf.cash(K["total"] / 100.0 / K["heads"], cur))
                d["kitty_small"].textContent = "Everyone who said yes pays a share. Extra people count in their guest's share."
        pay = [t for t in K["transfers"] if me and t["from_id"] == me["id"]]
        get = [t for t in K["transfers"] if me and t["to_id"] == me["id"]]
        d["kitty_me"].textContent = " and ".join("You pay %s %s" % (t["to"], pf.cents_cash(t["cents"], cur)) for t in pay) or \
            ("You get back " + pf.cents_cash(sum(t["cents"] for t in get), cur) if get else "")
        self.kid_part.visible = bool(host and not demo and K.get("kids") and spent)
        self.kid_panel.items = [{"key": k, "text": t, "role": ["seg"], "on": K.get("kid_share") == k} for k, t in ((1, "Full share"), (0.5, "Half"), (0, "Nothing"))]
        self.kitty_copy.visible = bool(spent and K["heads"])
        self.kitty_panel.items = [{"id": r["id"], "kind": r["kind"], "what": r["what"], "by": r["by"], "to": r["to"], "who": r.get("who"),
                                   "amount": pf.cents_cash(r["cents"], cur), "can_remove": bool(r.get("can_remove")) and not demo}
                                  for r in rows]
        self.kitty_panel.visible = bool(rows)
        self.spend_part.visible = not demo  # a click before joining scrolls to the order slip (spend_button_click)
        d["spend_hint"].textContent = "" if me else "Put your name on the guest list first."
        self.kitty_more.visible = bool(spent)
        bals = []
        for b in K["balances"]:
            if not b["spent"] and not b["share"] and not b["balance"]:
                continue
            who = b["name"] + (" (+%d)" % (b["heads"] - 1) if b.get("heads", 0) > 1 else "")
            bal = b["balance"]
            words = ("is owed " + pf.cents_cash(bal, cur)) if bal > 0 else ("owes " + pf.cents_cash(bal, cur)) if bal < 0 else "square"
            bals.append({"a": who, "b": words})
        self.kitty_bal_panel.items = bals
        my_id = me["id"] if me else None
        self.transfers_panel.items = [{"from_id": tr["from_id"], "from": tr["from"], "to_id": tr["to_id"], "to": tr["to"],
                                       "cents": tr["cents"], "amount": pf.cents_cash(tr["cents"], cur),
                                       "can_mark": not demo and (host or (my_id is not None and my_id in (tr["from_id"], tr["to_id"])))}
                                      for tr in K["transfers"]]
        self.transfers_panel.visible = bool(K["transfers"])
        self.kitty_square.visible = not K["transfers"]

    @handle("spend_button", "click")
    def spend_button_click(self, **event_args):
        if not self.V.get("me"):
            self._need_name()
            return
        from ...Dialogs.Spend import Spend
        got = alert(Spend(party=self.V["party"]), buttons=[], role="app-dialog", dismissible=True)
        if got and self._call("kitty_add", got["what"], got["amount"], got["who"]):
            state.toast("In the kitty. The split is updated.", "ok")

    def _kid_share(self, key, **e):
        self._host("host_kid_share", key)
        state.refocus(self.kid_panel, key)

    @handle("kitty_copy", "click")
    def kitty_copy_click(self, **event_args):
        """The settle-up as a message for the group chat: amounts and names already on this page, nothing else."""
        K, p = self.V["kitty"], self.V["party"]
        cur = pf.currency(p)
        lines = ["%s: %s in the kitty." % (p["title"], pf.cents_cash(K["total"], cur))]
        lines += ["%s pays %s %s" % (t["from"], t["to"], pf.cents_cash(t["cents"], cur)) for t in K["transfers"]] or ["Everyone's square."]
        ok = pf.copy("\n".join(lines + [pf.party_url(p["token"])]))
        state.toast("Copied. Paste it into your group chat!" if ok else "Your browser didn't let us copy.", "ok" if ok else "error")

    def _delkitty(self, id, paid=False, **e):
        title = "Undo this payment?" if paid else "Take it out of the kitty?"
        if confirm("", title=title, buttons=[("Cancel", False), ("Undo" if paid else "Remove", True)], role="app-dialog"):
            self._call("kitty_remove", id)

    def _paid(self, from_id, to_id, cents, words="", **e):
        if confirm("It moves to the kitty as paid back, and the settle-up list updates. Plan Friday doesn't move any money.",
                   title="Mark %s as paid?" % words, buttons=[("Cancel", False), ("Mark as paid", True)], role="app-dialog"):
            if self._call("kitty_paid", from_id, to_id, cents / 100.0):
                state.toast("Marked as paid. Thanks for settling up!", "ok")
            else:
                self._load(True)

    # ---------------------------------------------------------------- the nudge kit (host only)
    def _nudge(self, open_=False):
        """The "Nudge the group" coupon in the share box: who hasn't ticked a day, who's still on maybe, what's still
        wanted, and a ready-made group-chat message that follows the party (ask / time's up / it's on). The host's own
        edits to the message stay until the party moves on to the next stage. Plan Friday sends nothing itself."""
        V = self.V
        p = V["party"]
        show = bool(V.get("is_host")) and not p.get("demo")
        self.nudge_bar.visible = show
        if not show:
            self.nudge_part.visible = False
            return
        lists, mode = pf.nudge_lists(V), pf.nudge_mode(V)
        rows = []
        if not p.get("chosen"):
            rows.append({"a": "Haven't ticked a day", "b": pf.names_text(lists["unticked"]) or "Nobody. Nice!"})
        rows.append({"a": "Still on maybe", "b": pf.names_text(lists["maybe"]) or "Nobody"})
        rows.append({"a": "Still wanted", "b": pf.names_text(lists["wanted"]) or "Nothing. The menu is covered"})
        self.nudge_panel.items = rows
        self.dom_nodes["nudge_mode"].textContent = {"on": "It's on", "late": "Time's up"}.get(mode, "Before the day")
        hint = []
        if not p.get("chosen") and lists["unticked"]:
            hint.append("%d haven't ticked a day" % len(lists["unticked"]))
        if lists["maybe"]:
            hint.append("%d on maybe" % len(lists["maybe"]))
        if lists["wanted"]:
            hint.append(state.plural(len(lists["wanted"]), "gap") + " on the menu")
        self.dom_nodes["nudge_hint"].textContent = ("Tell everyone it's on." if mode == "on" else
                                                    " · ".join(hint) if hint else "Everyone's answered.")
        text = pf.nudge_text(V, mode)
        if (self.nudge_box.text or "") in ("", self._nudge_auto) or mode != self._nudge_mode:
            self.nudge_box.text = text
        self._nudge_auto, self._nudge_mode = text, mode
        self.nudge_share.visible = pf.can_share()
        self._nudge_links()
        if open_:
            self._nudge_open = True
        self.nudge_part.visible = self._nudge_open
        state.set_control_attr(self.nudge_button, "aria-expanded", "true" if self._nudge_open else "false")
        if open_:
            anvil.js.get_dom_node(self.nudge_part).scrollIntoView({"behavior": "smooth", "block": "center"})

    def _nudge_links(self):
        enc, msg = window.encodeURIComponent, self.nudge_box.text or ""
        self.dom_nodes["nudge_wa"].setAttribute("href", "https://wa.me/?text=" + str(enc(msg)))
        self.dom_nodes["nudge_sms"].setAttribute("href", "sms:?&body=" + str(enc(msg)))

    @handle("nudge_button", "click")
    def nudge_button_click(self, **event_args):
        self._nudge_open = not self._nudge_open
        self._nudge(open_=self._nudge_open)

    @handle("nudge_box", "change")
    def nudge_box_change(self, **event_args):
        self._nudge_links()

    @handle("nudge_reset", "click")
    def nudge_reset_click(self, **event_args):
        self.nudge_box.text = self._nudge_auto = pf.nudge_text(self.V)
        self._nudge_links()

    @handle("nudge_copy", "click")
    def nudge_copy_click(self, **event_args):
        ok = pf.copy(self.nudge_box.text or "")
        state.toast("Copied. Paste it into your group chat!" if ok else "Select the message and copy it by hand.", "ok" if ok else "error")

    @handle("nudge_share", "click")
    def nudge_share_click(self, **event_args):
        p = self.V["party"]
        url = pf.party_url(p["token"])
        pf.share(p["title"], (self.nudge_box.text or "").replace(url, "").strip(), url)

    def _book(self, me):
        V = self.V
        demo = V["party"].get("demo")
        self.dom_nodes["note_count"].textContent = state.plural(len(V["comments"]), "note")
        self.note_form.visible = bool(me) and not demo
        self.note_hint.visible = not me and not demo
        notes = list(reversed(V["comments"]))
        for c in notes:
            c["removable"] = bool(c.get("can_remove")) and not demo
        self.notes_panel.items = notes
        self.no_notes.visible = not notes

    def _guests(self, p, st):
        V = self.V
        host, demo = V.get("is_host"), p.get("demo")
        self.seats_part.visible = bool(p.get("cap"))
        if p.get("cap"):
            pct = min(100, int(round(100.0 * st["heads"] / p["cap"])))
            self.dom_nodes["seats_b"].textContent = "%d of %d" % (st["heads"], p["cap"])
            self.dom_nodes["seat_bar"].style.width = "%d%%" % pct
            self.dom_nodes["seat_meter"].setAttribute("aria-valuenow", str(pct))
        groups = []
        for k, label in GROUPS:
            lst = [g for g in V["guests"] if g["rsvp"] == k]
            if not lst:
                continue
            groups.append({"label": "%s · %d" % (label, st["heads"] if k == "yes" else len(lst)),
                           "guests": [{"id": g["id"], "name": g["name"], "kind": "" if k == "yes" else "maybe", "mine": g.get("mine"),
                                       "plus": g.get("plus") or 0, "is_host": g.get("is_host"),
                                       "late": g.get("late"), "by_host": g.get("by_host"), "edit": bool(host) and bool(g.get("by_host")),
                                       "diet": ", ".join(pf.diet_label(x) for x in g["diet"]),
                                       "kick": bool(host) and not g.get("is_host") and not demo} for g in lst]})
        self.groups_panel.items = groups
        self.no_guests.visible = not V["guests"]

    def _table(self, st):
        V = self.V
        diets, dishes = st["diets"], V["dishes"]
        self.diet_sum_panel.items = [{"a": pf.diet_label(k), "b": str(n)} for k, n in diets.items()]
        self.no_diets.visible = not diets
        warn = []
        nuts = [x for x in dishes if "nuts" in x["tags"]]
        if diets.get("nutfree") and nuts:
            warn.append("%s a nut allergy, and %s %s nuts." % (state.plural(diets["nutfree"], "guest has", "guests have"),
                                                              ", ".join(x["name"] for x in nuts), "has" if len(nuts) == 1 else "have"))
        veg = (diets.get("veg") or 0) + (diets.get("vegan") or 0)
        veg_dishes = len([x for x in dishes if "veg" in x["tags"] or "vegan" in x["tags"]])
        if veg and len(dishes) >= 3 and veg_dishes < 2:
            warn.append("Nothing is tagged vegetarian yet, for %s." % state.plural(veg, "veggie guest") if not veg_dishes else "Only %s tagged vegetarian for %s." % (state.plural(veg_dishes, "dish is", "dishes are"), state.plural(veg, "veggie guest")))
        if diets.get("vegan") and dishes and not any("vegan" in x["tags"] for x in dishes):
            warn.append("Nothing on the menu is tagged vegan yet.")
        if diets.get("gf") and len(dishes) >= 3 and not any("gf" in x["tags"] for x in dishes):
            warn.append("Nothing is tagged gluten-free yet.")
        self.warn_panel.items = [{"text": "ⓘ " + w, "role": ["pt-warn"]} for w in warn]

    # ---------------------------------------------------------------- guest actions
    def _need_name(self):
        node = anvil.js.get_dom_node(self.join_slip)
        node.scrollIntoView({"behavior": "smooth", "block": "center"})
        if self.join_form.visible:
            self.join_name.focus()
        state.toast("Put your name down first, then you're in.")

    def _join(self, rsvp):
        name = (self.join_name.text or "").strip()
        if not name:
            self.join_name.focus()
            state.toast("Please tell the host your name.", "error")
            return
        pf.put("name", name)
        if self._call("guest_join", name, rsvp, 0):
            if rsvp == "yes":
                pf.confetti()
            state.toast("Thanks for letting them know." if rsvp == "no" else "You're on the list! Now tick the days you're free.", "ok")

    @handle("join_yes", "click")
    def join_yes_click(self, **event_args):
        self._join("yes")

    @handle("join_maybe", "click")
    def join_maybe_click(self, **event_args):
        self._join("maybe")

    @handle("join_no", "click")
    def join_no_click(self, **event_args):
        self._join("no")

    @handle("join_name", "pressed_enter")
    def join_name_pressed_enter(self, **event_args):
        self._join("yes")

    def _rsvp(self, k):
        me = self.V.get("me")
        if me and me["rsvp"] != k and self._call("guest_save", {"rsvp": k}):
            state.toast("RSVP saved", "ok")

    @handle("r_yes", "click")
    def r_yes_click(self, **event_args):
        self._rsvp("yes")

    @handle("r_maybe", "click")
    def r_maybe_click(self, **event_args):
        self._rsvp("maybe")

    @handle("r_no", "click")
    def r_no_click(self, **event_args):
        self._rsvp("no")

    def _plus(self, n):
        me = self.V.get("me")
        if me:
            self._call("guest_save", {"plus": max(0, min(6, me["plus"] + n))})

    @handle("plus_less", "click")
    def plus_less_click(self, **event_args):
        self._plus(-1)

    @handle("plus_more", "click")
    def plus_more_click(self, **event_args):
        self._plus(1)

    def _more(self, k, n):
        me = self.V.get("me")
        if me:
            self._call("guest_save", {k: max(0, (me.get(k) or 0) + n)})

    @handle("kids_less", "click")
    def kids_less_click(self, **event_args):
        self._more("kids", -1)

    @handle("kids_more", "click")
    def kids_more_click(self, **event_args):
        self._more("kids", 1)

    @handle("dry_less", "click")
    def dry_less_click(self, **event_args):
        self._more("dry", -1)

    @handle("dry_more", "click")
    def dry_more_click(self, **event_args):
        self._more("dry", 1)

    @handle("allergy_button", "click")
    def allergy_button_click(self, **event_args):
        from ...Dialogs.GuestAnswers import GuestAnswers
        got = alert(GuestAnswers(guest=self.V["me"], host=pf.host_first(self.V["party"])), buttons=[], role="app-dialog", dismissible=True)
        if got and self._call("guest_save", got):
            state.toast("Written down. Thank you for telling us." if got["allergy"] else "Removed.", "ok")

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        on = not self.V["me"].get("wants_next")
        if self._call("guest_next", on):
            state.toast("Lovely. The host sees that you offered." if on else "Taken back.", "ok")

    def _late(self, key, **e):
        if self._call("guest_late", key):
            state.toast("Everyone on the list knows. Travel safely." if key else "On time after all. See you there!", "ok")

    @handle("tick_button", "click")
    def tick_button_click(self, **event_args):
        if not self.V.get("me"):
            self._need_name()
        else:
            self.dom_nodes["when_sec"].scrollIntoView({"behavior": "smooth", "block": "start"})

    @handle("dish_button", "click")
    def dish_button_click(self, **event_args):
        menu = self.V["stats"]["menu"]
        gaps = [c for c in self.V["party"]["categories"] if menu.get(c) and menu[c]["have"] < menu[c]["wanted"]]
        self._bring(gaps[0] if gaps else "Something else")

    def _diet(self, key, **e):
        me = self.V.get("me")
        if not me:
            return
        diet = list(me["diet"])
        if key in diet:
            diet.remove(key)
        else:
            diet.append(key)
        self._call("guest_save", {"diet": diet})
        state.refocus(self.diets_panel, key)

    def _answer(self, key, ans, **e):
        me = self.V.get("me")
        if not me:
            return
        self._call("guest_save", {"avail": {key: "" if me["avail"].get(key) == ans else ans}})
        state.refocus(self.slots_panel, key + ":" + ans)

    def _bring(self, cat, **e):
        if not self.V.get("me"):
            self._need_name()
            return
        from ...Dialogs.Bring import Bring
        dish = alert(Bring(party=self.V["party"], category=cat), buttons=[], role="app-dialog", dismissible=True)
        if dish and self._call("dish_add", dish):
            state.toast("On the menu. Thank you!", "ok")

    def _deldish(self, id, **e):
        if confirm("", title="Take it off the menu?", buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            self._call("dish_remove", id)

    def _delnote(self, id, **e):
        if confirm("", title="Delete this note?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            self._call("comment_remove", id)

    @handle("post_button", "click")
    def post_button_click(self, **event_args):
        body = (self.note_box.text or "").strip()
        if not body:
            return
        if self._call("comment_add", body):
            self.note_box.text = ""
            state.toast("Posted", "ok")

    @handle("rename_button", "click")
    def rename_button_click(self, **event_args):
        from ...Dialogs.Rename import Rename
        name = alert(Rename(name=self.V["me"]["name"]), buttons=[], role="app-dialog", dismissible=True)
        if name and self._call("guest_save", {"name": name}):
            pf.put("name", name)
            state.toast("Saved", "ok")

    @handle("forget_button", "click")
    def forget_button_click(self, **event_args):
        if confirm("Your RSVP, your days, your dishes and your notes are deleted.", title="Take yourself off the list?",
                   buttons=[("Cancel", False), ("Take me off", True)], role="app-dialog"):
            if self._call("guest_forget"):
                pf.set_secret(self.token, None)
                self.secret = None
                state.toast("You're off the list. Maybe next time!")

    # ---------------------------------------------------------------- sharing
    def _copy(self):
        ok = pf.copy(pf.party_url(self.V["party"]["token"]))
        state.toast("Link copied. Paste it anywhere!" if ok else "Select the link and copy it by hand.", "ok" if ok else "error")

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        self._copy()
        getattr(state.control(self.link_box), "select")()

    @handle("copy2_button", "click")
    def copy2_button_click(self, **event_args):
        self._copy()

    def _share_sheet(self):
        p = self.V["party"]
        url = pf.party_url(p["token"])
        pf.share(p["title"], pf.invite_text(p).replace(url, "").strip(), url)

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        self._share_sheet()

    @handle("share2_button", "click")
    def share2_button_click(self, **event_args):
        self._share_sheet()

    @handle("ics_button", "click")
    def ics_button_click(self, **event_args):
        pf.download_ics(self.V["party"])

    def units_click(self, event):
        pf.set_units(str(event.currentTarget.getAttribute("data-u")))
        self._draw()

    # ---------------------------------------------------------------- host tools
    @handle("addguest_button", "click")
    def addguest_button_click(self, **event_args):
        self._guest_dialog(None)

    def _edit_guest(self, id, **e):
        self._guest_dialog([g for g in self.V["guests"] if g["id"] == id][0])

    def _guest_dialog(self, guest):
        from ...Dialogs.GuestAnswers import GuestAnswers
        got = alert(GuestAnswers(guest=guest, full=True), buttons=[], role="app-dialog", dismissible=True)
        if got and self._host("host_save_guest", guest["id"] if guest else None, got):
            state.toast("%s is on the list, marked as added by you." % got["name"] if not guest else "Saved", "ok")

    @handle("arrival_button", "click")
    def arrival_button_click(self, **event_args):
        from ...Dialogs.Arrival import Arrival
        got = alert(Arrival(arrival=self.V.get("arrival")), buttons=[], role="app-dialog", dismissible=True)
        if got is not None:
            p = self.V["party"]
            day = pf.slot(p.get("chosen") or p["slots"][0])[0] if p.get("chosen") or p["slots"] else None
            if self._host("host_arrival", got, pf.clock_off(day)):
                state.toast("Saved. Guests see it on the day." if any(got.values()) else "Cleared.", "ok")

    def _let_in(self, key, **e):
        if self._host("host_let_in", key):
            state.toast("They can see the door code now.", "ok")

    @handle("ladle_button", "click")
    def ladle_button_click(self, **event_args):
        from ...Dialogs.PassLadle import PassLadle
        alert(PassLadle(view=self.V), buttons=[], role="app-dialog", dismissible=True)
        self._load(True)

    def _lock(self, key):
        from ...Dialogs.LockDay import LockDay
        V = self.V
        pick = alert(LockDay(party=V["party"], stats=V["stats"], pick=key), buttons=[], role="app-dialog", dismissible=True)
        if pick and self._host("lock_slot", pick[0], pick[1]):
            pf.confetti()
            state.toast("It's on! Now tell the group: your message is ready.", "ok")
            self._nudge(open_=True)  # the coupon opens on the "It's on!" message

    def _lock_key(self, key, **e):
        self._lock(key)

    @handle("lock_best_button", "click")
    def lock_best_button_click(self, **event_args):
        self._lock(self.V["stats"].get("best"))

    @handle("lock_button", "click")
    def lock_button_click(self, **event_args):
        self._lock(None)

    @handle("unlock_button", "click")
    def unlock_button_click(self, **event_args):
        if confirm("The day is unlocked and guests can answer again.", title="Change the day?",
                   buttons=[("Cancel", False), ("Unlock", True)], role="app-dialog"):
            self._host("lock_slot", None, None)

    @handle("status_button", "click")
    def status_button_click(self, **event_args):
        to = "open" if self.V["party"]["status"] == "closed" else "closed"
        if self._host("set_party_status", to):
            state.toast("RSVPs closed. The guest list is final." if to == "closed" else "RSVPs are open again.", "ok")

    def _kick(self, id, name, **e):
        if confirm("Their RSVP, dishes and notes are deleted. They can join again with the link.", title="Remove %s?" % name,
                   buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            self._host("host_remove_guest", id)

    def _dup(self):
        r = state.call("duplicate_party", self.V["party"]["id"])
        if r:
            state.toast("A fresh copy is ready. Check the days and send it!", "ok")
            router.go("edit", r["id"])

    @handle("dup_button", "click")
    def dup_button_click(self, **event_args):
        self._dup()

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self._dup()

    @handle("copy_sample_button", "click")
    def copy_sample_button_click(self, **event_args):
        self._dup()

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The guest list, menu and notes are deleted, and the link stops working. This can't be undone.",
                   title="Delete this party?", buttons=[("Cancel", False), ("Delete the party", True)], role="app-dialog"):
            if state.call("remove_party", self.V["party"]["id"]):
                pf.forget(self.token)
                state.toast("Party deleted.")
                router.go("home")
