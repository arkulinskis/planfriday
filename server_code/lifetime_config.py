"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what $34 unlocks (shown on the offer); keep each line short
    CAPS       fair-use limits for lifetime buyers per month, e.g. {"scans": 20} (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users, e.g. {"scans": 3}
Written by tools/lifetime_rollout.py from APP_MAKER/money/lifetime/plan.json; edit freely afterwards.
"""
APP_NAME = "Plan Friday"
FREE = [
    "Hosting parties: the order form, the party page and the link",
    "Guests never pay and never need an account",
    "The order sheet, the kitty and Nudge the group",
    "Copying a sample party into your own",
]
PAID = [
    "Run it again: copy one of your parties to the next weekend in one click",
]
CAPS = {}
FREE_CAPS = {}
