"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what the one-time price unlocks (shown on the offer); keep each line short
    PRICE      the one-time price in US dollars
    CAPS       fair-use limits for lifetime buyers per month, e.g. {"scans": 20} (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users, e.g. {"scans": 3}
Written by tools/lifetime_rollout.py from APP_MAKER/money/lifetime/plan.json; edit freely afterwards.
"""
APP_NAME = "Plan Friday"
FREE = [
    "Every party page, for hosts and guests",
    "Allergy cards, always",
    "The menu card in the Sketchbook style",
    "Cooking times, quantities, the kitty, your dinner book",
]
PAID = [
    "Place names for everyone at the table",
    "Dish labels for the buffet",
    "Five more styles, from 1962 mail order to winter evening",
    "Every party you host from now on, A4 or Letter",
]
PRICE = 5
CAPS = {}
FREE_CAPS = {}
