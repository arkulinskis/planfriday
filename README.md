# Plan Friday

Plan Friday (planfriday.com) is for last-minute weekend dinner parties. On Friday, a host makes a party page and sends one link.
Friends open it with no account, put their name down, tick which weekend slot suits them, say what they're bringing
(soup, salad, dessert...) and leave notes. The host locks in the best day. It looks hand-drawn: pencil dot paper, ink outlines, marker yellow and sage.
Built on [Anvil](https://anvil.works).

- **App repo:** github.com/arkulinskis/planfriday (branch `master`). Anvil pulls `master`.
- **Live:** https://planfriday.com

## What it does

**For everyone (no account):**
- **Landing page** (`#`): a 3D dinner table where every tap seats a friend with a dish, how it works, what the page does before,
  during and after the evening, table cards, kits, FAQ, videos, a sample party.
- **The Weekend Catalogue** (`#catalogue`): 15 ready-made party ideas (Soup Night Supper, Taco Saturday, Sunday Pancake Brunch,
  Dumpling Folding Party, Fondue & Fiasco...), each with an item number, a picture, serves / effort / style / best day and a
  suggested menu. Filters: cosy, brunch, hands-on, big crowd, outdoors. "Order this party" opens the party form filled in.
- **The party link** (`/p/<token>`, since 2026-11-20): pasted into WhatsApp, iMessage, Slack or Messenger it shows the
  party's own preview card (its catalogue drawing, "Soup Night Supper · hosted by Maya", the days or "It's on: Saturday
  7 pm", how many are coming, what's still wanted, the chip-in), then opens the party page. No guest names, place or
  emails on the card. Old `#p/<token>` links still work.
- **A party page** (`#p/<token>`), the page behind the link:
  - The party's picture, catalogue number, host, place, seats taken, the host's note, the **suggested chip-in** if the
    host set one ("$15 each, for the roast and wine", shown before anyone RSVPs), and the day once it's locked in
    ("It's on!", add to calendar as .ics or Google Calendar).
  - **Answer by:** if the host set a deadline, a stamp in the order slip and over the slots counts down ("Answer by
    Friday 6 pm · 3 h left"), then reads "Time's up: Ana is choosing the day" (late answers still count).
  - **Order slip:** put your name down ("Count me in" / "Maybe" / "Can't make it"). The browser remembers you (a secret key
    in local storage). Then change your RSVP, bring +0–6 people, and tick diets (vegetarian, vegan, gluten-free, dairy-free,
    nut allergy, halal). "Take me off the guest list" deletes everything you added.
  - **When are you free?** Each slot (Fri dinner, Sat brunch...) shows who's free (initial chips) and who's a maybe; you answer
    ✓ / ~ / ✕. The best slot gets a "Best bet" sticker.
  - **The menu:** sections with how many are wanted (filled tick boxes), a meter ("6 of 10 filled", "Still wanted: 1 × soup"),
    dishes on dotted price lines (who, serves, tags: veg, vegan, GF, dairy-free, has nuts, spicy), "I'll bring one" with a
    dice that suggests a dish. Every party also has "Something else".
  - **Weather check:** if the host gave a town, every slot shows a forecast chip (icon, temperature, chance of rain), and a
    "Weather check" sticker covers the locked-in day (or the leading one) with wind, high/low and advice in script
    ("Rain plan needed: everyone into the kitchen!", "Perfect patio weather", "Proper soup weather"). Outdoor parties
    get a "Driest" badge on the slot least likely to rain. °C/°F switch (remembered). Forecasts come from
    [Open-Meteo](https://open-meteo.com/) (free, no key) through our server and are cached for an hour; the forecast reaches
    about 16 days ahead. Also on home cards and the order sheet.
  - **The kitty** (under the menu): anyone on the guest list adds "I spent…" (what, how much). It shows the total and
    the fair split ("Total $72 ÷ 6 people = $12 each"; +1s count in their guest's share; a spender who isn't coming is
    still paid back), where everyone stands, and **Settle up**: the fewest payments ("Priya → Maya $24"), each with a
    **Paid** button for the payer, the person paid or the host. Plan Friday only does the maths: no payments, no payment
    links. Remove your own lines (the host can remove any).
  - **Letters to the host:** a guestbook.
  - **The guest list** (coming / maybe / can't, +1s, diets, seat meter) and **At the table** (diet counts, plus warnings such as a
    nut allergy next to a dish with nuts, or vegetarians without veggie dishes).
  - **Pass it on:** copy the link, share, text, WhatsApp, email.
  - It refreshes itself every 30 seconds while you're not typing.
- **Order sheet** (`#sheet/<token>`): a printable page with the day, the facts, every dish by section with tick boxes and the
  "still wanted" gaps, and the guest list.
- **Sample parties:** `#p/sample` (Soup Night, with three kitty lines), `#p/sample-brunch` (day locked in, an $8 chip-in),
  `#p/sample-dumplings` (answers by Friday 6 pm). They're look-only and
  always sit on the coming weekend.

**For hosts (free account):**
- **Your weekend** (`#home`): a Friday countdown ("2 days to Friday", "It's Friday!"), a coupon to start a party, the parties you
  host and the ones you're invited to (as cards with the leading day, seats and menu progress), links opened on this device,
  and three daily picks from the catalogue.
- **Host a party** (`#new`, `#new/<idea>`), an order blank in four numbered sections: name and picture (13 drawings), the slots
  (this weekend or next, Fri dinner/late, Sat brunch→late, Sun brunch→dinner), the menu (sections + how many, presets) and
  the particulars (potluck / host cooks / bring your own, place, seat limit, an optional **Answers by** deadline (Fri 6 pm,
  Fri 9 pm, Sat 10 am or Sat noon, only times before the first slot), an optional **suggested chip-in** ($ € £, amount,
  what it's for), note, the town for the weather check with a "Check" button, and "It's outdoors", ticked for outdoor
  catalogue ideas). The invitation text mentions the deadline and the chip-in. On creation the page opens with the link
  ready to copy, plus confetti.
- **Nudge the group** (in the host's share box): who hasn't ticked a day, who's still on maybe, what's still wanted, and a
  ready-made, editable group-chat message that follows the party ("Sam and Jo: tick a day by Friday 6 pm, please!",
  then "Time's up! Best bet is Saturday dinner", then "It's on! Soup Night is Saturday 7 pm. Still need 1 dessert."),
  always with the link, plus Copy / WhatsApp / Text / Share. Locking in the day opens it on the "It's on!" message.
  Plan Friday sends nothing itself.
- **Host tools** on the party page: lock in the day (pick a slot and a start time, confetti), change the day, close / reopen RSVPs,
  edit (`#edit/<id>`), order sheet, run it again (a copy moved to next weekend), delete, remove a guest, remove any dish or note.
  Signed-in hosts can copy a sample party into their own.
- Signed-in people who join a party are remembered by their account on any device. If they joined as a guest first, signing in
  keeps their place.

**The whole evening** (New Dawn, December 2026):
- **Allergies in one line:** a guest writes theirs for this party; the host reads it beside the menu with the dishes whose own words
  name it ("check first", never "safe"). Other guests see a nameless count unless the guest shares it. Diets work the same way.
- **Someone without a phone:** the host adds Grandma and answers for her; the list says "Added by the host".
- **Cooking times** (`#kitchen/<id>`, `cooking.py`): works back from the time on the table, warns when one oven would need two
  temperatures and moves dishes apart, every time movable, official food-safety lines with links, prints.
- **How much to buy:** same page, for adults, children and people who don't drink alcohol, each number with its source or "our rule of thumb".
- **Late and lost:** "running late" with a rough time, on the day only. Door code, parking and phone reach only people who said
  yes, only on the host's day (the server checks; people who join that day wait for the host's OK) and are wiped afterwards.
  The place itself can be hidden from anyone who hasn't said yes.
- **The kitty** also adds receipts ("18.40 + 6.25"), shares drinks among adults who drink, and lets children pay full, half or nothing.
- **Kits** (`#kit/<idea>`, `kits.py`): shopping list for your number of people, the evening's timing, music and a game for all 15 ideas.
- **Table cards** (`#cards/<id>`, `TablePack.py`, `pfnd-pack.js`): menu, place names, dish labels, allergy cards in six styles, A4 and Letter.
  Allergy cards and the Sketchbook menu are free; names, labels and five styles are the one-time unlock ($5, `lifetime_config.py`).
- **Dinner book** (`#book`, `Memory.py`): private pages with who came, what was served, what ran out; each page ends on a date.
- **Pass the ladle** (`Hosting.py`): one guest gets a one-time link (`#ladle/...`) with the plan, without anything about the old guests.

**For admins** (`#admin`; your admin email (App Secret `admin_emails`) becomes an admin on first sign-in):
- **Overview:** people, admins, new feedback, parties, names on guest lists.
- **Feedback inbox:** New / Read / Done, private notes.
- **Users:** search, make admin, disable an account.
- **Parties:** every party with its host (and email), guests, dishes and notes; open or delete it.
- **Demo data:** the three sample parties; remove or reload them.

## Setting it up in Anvil (once)

1. In the Anvil editor: **Create app → Clone from GitHub**, and paste `https://github.com/arkulinskis/planfriday`.
2. **Users** service: email + password and "Continue with Google", sign-up allowed (already set in `anvil.yaml`; check it).
3. Open the app in the editor. If it shows a **Schema Mismatch** alert, choose **"The schema of the source code is correct"** so Anvil creates the tables.
4. **Run** it and sign up with **your admin email** (App Secret `admin_emails`) straight away (that account becomes the admin).
5. **Publish** (Publish → public URL, or your own domain).

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Open-Meteo](https://open-meteo.com) | Outside web service | Free weather forecasts (and place-name search) with no API key. |
| [YouTube embeds](https://developers.google.com/youtube/player_parameters) | Outside web service | Plays a YouTube video inside the page (the privacy-friendlier youtube-nocookie address). |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Alfa Slab One, Oswald, Source Serif 4, Yellowtail |

**Built into the browser:** Web Share, localStorage, Clipboard, File downloads (Blob).

**Anvil platform:** Anvil, Anvil Data Tables, Anvil Email, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz).

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

Native Anvil Forms (branch `forms`, Nov 2026): this folder *is* the Anvil app; pushing is the deploy. Code map: `APP_MAP.md`.

```
python tools/check.py                            # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python tools/testing/test_cooking.py             # the kitchen's sums and the kits
python -I tools/ui_test.py                       # smoke test in the Anvil App Server (Docker): every page, signed out / member / admin
python -I tools/ui_test.py --stop                # stop the local App Server
```

## Project layout

```
anvil.yaml      tables (db_schema), services, head_html (fonts, SEO, Prepsto, theme assets with ?v=)
client_code/    startup.py, router.py (#addresses), state.py, auth.py, legal.py, pf.py (ideas, dates, slots, diets, weather words)
                Layouts/Shell (masthead, footer, tab bar), Pages/ (Landing, Catalogue, Kit, Home, Plan, Party, Kitchen, Cards, Book, Ladle, Sheet, Auth, Profile, Admin),
                Items/ (RepeatingPanel rows), Components/ (Art, WxChip: the SVG pictures), Dialogs/ (Bring, LockDay, Rename, Spend)
server_code/    common.py, Accounts.py, Feedback.py, Admin.py, DemoData.py, legal_server.py, seo_routes.py, SchemaCheck.py,
                Parties.py (hosts), Day.py (the party's day on the host's clock), Hosting.py, Memory.py, TablePack.py, Lifetime.py, Guests.py (the party link + the kitty), Weather.py (Open-Meteo look-up + forecast cache),
                Preview.py (/p/<token>: the party's own link-preview card, then on to #p/<token>)
theme/assets/   app.css (tokens + catalogue skin + pages + role layer), pf.js (party pictures, weather icons, clipboard, confetti),
                app-kit.js, icons.css (generated), legal-kit.js, theme.css (spinner), icon.svg + PNGs,
                covers/<cover>.png (the 15 1200x630 link-preview cards, made by tools/make_covers.py)
tools/          check.py, assets.py, build_icons.py, make_icons.py, make_covers.py, ui_test.py + ui/ (smoke.js, a11y.js, design.js), live/, testing/
```
