"""Theme kits (New Dawn round, 2026-12-26): one for every idea in pf.IDEAS. What to buy, what to play, what happens when.

    KITS[key] = {"line", "list": [(what, grams or pieces per adult, unit)], "music", "game", "timing": [(minutes before
                 dinner, text)], "steps": cooking plan items for Pages/Kitchen}
Everything here is written for Plan Friday: no recipes copied, no lyrics; artists and styles are named as ideas only.
Units: "g" and "ml" scale to kg and litres; "" = pieces, "pack" = one per N people (the number is N).
"""


def _s(name, prep=0, cook=0, where="oven", temp=0, rest=0):
    return {"name": name, "prep": prep, "cook": cook, "where": where, "temp": temp, "rest": rest, "early": 0}


KITS: dict = {
    "raclette": {
        "line": "One hot grill in the middle, everyone melts their own. Dinner lasts three hours and nobody is stuck in the kitchen.",
        "list": [("Raclette cheese, sliced", 200, "g"), ("Small waxy potatoes", 250, "g"), ("Ham, salami or other cold cuts", 100, "g"),
                 ("Cornichons and pickled onions", 40, "g"), ("Mushrooms, peppers, broccoli", 120, "g"), ("Green salad", 40, "g")],
        "music": "Alpine lounge: old French chanson, Django Reinhardt, a little yé-yé. Nothing louder than the sizzle.",
        "game": "Everyone builds one pan for the person on their left. No peeking.",
        "timing": [(90, "Boil the potatoes in their skins, slice the vegetables"), (45, "Lay out bowls: every bowl reachable from every chair"),
                   (20, "Cheese out of the fridge"), (10, "Grill on, window open a crack"), (0, "First pans in")],
        "steps": [_s("Potatoes in their skins", 10, 25, "hob"), _s("Vegetables and bowls", 25), _s("Green salad", 10)]},
    "games": {
        "line": "Food you can eat with one hand while holding cards in the other. Nothing greasy near the good deck.",
        "list": [("Flatbreads or slider buns", 2, ""), ("Fillings for them", 130, "g"), ("Popcorn, unpopped", 25, "g"),
                 ("Carrots, cucumber, peppers to dip", 100, "g"), ("Dip", 50, "g"), ("Something sweet in small pieces", 2, "")],
        "music": "Instrumental, so nobody sings over the rules: Khruangbin, old funk, video game soundtracks.",
        "game": "Start with a ten-minute game everybody knows. The long one comes after dinner.",
        "timing": [(60, "Clear the big table, find the missing dice"), (30, "Snacks in small bowls, one per corner"), (0, "Buns and the first short game"),
                   (-60, "Dessert, then the big game"), (-180, "Last round. Loser chooses the next host")],
        "steps": [_s("Pulled filling", 15, 180, "oven", 150, 20), _s("Warm the buns", 5, 8, "oven", 180), _s("Vegetables and dip", 20)]},
    "tacos": {
        "line": "Warm tortillas, two fillings, and every salsa your friends can carry.",
        "list": [("Small tortillas", 3, ""), ("Filling, meat or beans", 150, "g"), ("Tomatoes, onion, coriander for salsa", 120, "g"),
                 ("Avocado", 0.5, ""), ("Lime", 0.5, ""), ("Crumbly cheese", 30, "g")],
        "music": "Cumbia, boleros, some Selena, then whatever makes the cook dance.",
        "game": "Blind salsa tasting: guess who made it.",
        "timing": [(120, "Slow filling on the heat"), (40, "Chop, squeeze, taste for salt"), (15, "Line up the toppings, mild to brave"), (5, "Warm the tortillas in a cloth"), (0, "Open the taco line")],
        "steps": [_s("Taco filling", 15, 90, "hob"), _s("Salsas and toppings", 30), _s("Tortillas in foil", 2, 10, "oven", 180)]},
    "soupnight": {
        "line": "Three pots, one ladle each, and bread to argue over.",
        "list": [("Soup, all pots together", 500, "ml"), ("Good bread", 120, "g"), ("Butter", 20, "g"), ("Things to sprinkle: herbs, seeds, croutons", 20, "g"), ("Salad leaves", 40, "g")],
        "music": "Rain-on-the-window records: Nina Simone, Nick Drake, quiet jazz.",
        "game": "Vote with a spoon: everyone drops theirs in front of the best pot.",
        "timing": [(60, "Clear the hob: guests arrive with full pots"), (30, "Pots on low, lids on"), (15, "Bread in the oven to crisp"), (0, "Bowls out, ladles in"), (-60, "Leftovers into jars, one each")],
        "steps": [_s("Reheat the soups", 0, 30, "hob"), _s("Warm the bread", 0, 10, "oven", 200), _s("Salad", 10)]},
    "pancakes": {
        "line": "You flip, they top. Keep the finished ones warm and nobody waits.",
        "list": [("Pancake batter", 250, "ml"), ("Berries and fruit", 120, "g"), ("Yoghurt or whipped cream", 60, "g"), ("Syrup, jam or honey", 40, "ml"), ("Coffee, ground", 15, "g")],
        "music": "Sunday morning soul: Bill Withers, Al Green, soft bossa nova.",
        "game": "First pancake is always ugly. The host eats it, that's the law.",
        "timing": [(45, "Mix the batter and let it rest"), (25, "Coffee on, fruit cut"), (20, "First pancakes, into a low oven"), (0, "Stack on the table")],
        "steps": [_s("Batter, resting", 10, 30, "cold"), _s("Keep pancakes warm", 0, 20, "oven", 95), _s("Fruit and toppings", 15)]},
    "dumplings": {
        "line": "The folding is the party. Dinner is what you folded.",
        "list": [("Dumpling wrappers", 12, ""), ("Filling", 170, "g"), ("Dipping sauce", 40, "ml"), ("Greens to steam", 120, "g"), ("Rice, dry", 60, "g")],
        "music": "City pop, lo-fi, Faye Wong. Something with a steady beat for folding.",
        "game": "A prize for the prettiest dumpling and a bigger one for the ugliest.",
        "timing": [(90, "Fillings in bowls, water in saucers, flour the trays"), (75, "Everybody folds"), (20, "First pan on"), (0, "Eat in waves, straight from the pan")],
        "steps": [_s("Fold together", 60), _s("Rice", 5, 20, "hob", 0, 10), _s("Dumplings, first pan", 0, 12, "hob")]},
    "fondue": {
        "line": "One pot, long forks, and a fine for every piece of bread lost.",
        "list": [("Cheese for melting, two kinds", 200, "g"), ("Bread, a day old", 200, "g"), ("Apples and pears", 80, "g"), ("Small potatoes", 120, "g"), ("Pickles", 40, "g")],
        "music": "Seventies soft rock and Italian film music.",
        "game": "Lose your bread, do a dish.",
        "timing": [(60, "Cube the bread so it dries a little"), (30, "Grate the cheese, rub the pot with garlic"), (15, "Melt slowly, stir in eights"), (0, "Light the burner and sit down")],
        "steps": [_s("Potatoes", 5, 20, "hob"), _s("Grate the cheese", 20), _s("Melt the fondue", 0, 15, "hob")]},
    "pizza": {
        "line": "Dough from the host, toppings from the crowd, and an oven that never rests.",
        "list": [("Pizza dough", 250, "g"), ("Tomato sauce", 80, "g"), ("Mozzarella", 100, "g"), ("Toppings", 90, "g"), ("Rocket and basil", 10, "g")],
        "music": "Italo disco while it bakes, Paolo Conte while you eat.",
        "game": "One mystery topping goes on the last pizza. Everyone tries it.",
        "timing": [(1440, "Make the dough, into the fridge"), (120, "Dough out, balls under a cloth"), (45, "Oven as hot as it goes"), (15, "Stretch the first one"), (0, "Pizza one. Cut small, share, repeat")],
        "steps": [_s("Dough at room temperature", 10, 110, "hob"), _s("Slice the toppings", 25), _s("First pizza", 5, 10, "oven", 250)]},
    "roast": {
        "line": "One big roast, a long table, and guests who bring the trimmings.",
        "list": [("Meat for roasting, on the bone", 300, "g"), ("Potatoes for roasting", 250, "g"), ("Vegetables", 180, "g"), ("Gravy", 100, "ml"), ("Pudding", 1, "")],
        "music": "Slow Sunday: Etta James, Otis Redding, a brass band if you dare.",
        "game": "Whoever finds the best crispy corner has to give it away.",
        "timing": [(210, "Meat out of the fridge"), (180, "Meat into the oven"), (75, "Potatoes in"), (40, "Meat out to rest, gravy on"), (0, "Carve at the table")],
        "steps": [_s("The roast", 15, 100, "oven", 180, 30), _s("Roast potatoes", 15, 50, "oven", 200), _s("Vegetables", 15, 10, "hob"), _s("Gravy", 0, 15, "hob")]},
    "garden": {
        "line": "Blankets, cold drinks, salads that don't mind waiting.",
        "list": [("Big salads, all together", 250, "g"), ("Bread", 100, "g"), ("Something savoury to slice", 1, ""), ("Fruit", 150, "g"), ("Cold drinks", 750, "ml"), ("Ice", 900, "g")],
        "music": "Highlife, reggae, summer pop. Keep it low for the neighbours.",
        "game": "Boules with anything round.",
        "timing": [(90, "Freeze water bottles as cool packs the night before"), (60, "Salads dressed late, not early"), (20, "Blankets down, shade up"), (0, "Everything out at once"), (-90, "Food back in the cool box")],
        "steps": [_s("Salads, undressed", 40), _s("Drinks in ice", 10)]},
    "pie": {
        "line": "Everyone brings a pie. Everyone leaves with a slice of six.",
        "list": [("Savoury pie", 0.35, ""), ("Sweet pie", 0.35, ""), ("Salad to pretend with", 40, "g"), ("Ice cream", 90, "ml"), ("Tea or coffee", 2, "")],
        "music": "Dolly Parton, Patsy Cline and friends.",
        "game": "Secret ballot: best crust, best filling, best story.",
        "timing": [(60, "Write a flag for every pie: what's in it, who made it"), (30, "Savoury pies in to warm"), (0, "Savoury first"), (-45, "Sweet pies and ice cream")],
        "steps": [_s("Warm the savoury pies", 0, 25, "oven", 160), _s("Salad", 10)]},
    "grill": {
        "line": "Light it early, cook in waves, and give one person the tongs.",
        "list": [("Things for the grill", 250, "g"), ("Buns", 1.5, ""), ("Corn and vegetables", 150, "g"), ("Slaw or potato salad", 120, "g"), ("Sauces", 40, "g"), ("Ice", 900, "g")],
        "music": "Funk and soul: Sharon Jones, Tina Turner, Stevie Wonder.",
        "game": "Name that smell: eyes shut, guess what's on the grill.",
        "timing": [(60, "Light the charcoal"), (30, "Sides on the table, covered"), (20, "Vegetables on first"), (0, "First wave off the grill"), (-40, "Second wave")],
        "steps": [_s("Slaw", 20), _s("Heat the grill", 0, 45, "hob"), _s("First wave on the grill", 0, 15, "hob", 0, 5)]},
    "cheese": {
        "line": "No cooking. One rule: every cheese gets a flag with its name.",
        "list": [("Cheese, all kinds", 150, "g"), ("Bread and crackers", 120, "g"), ("Grapes, figs, apples", 100, "g"), ("Nuts, in their own bowl", 25, "g"), ("Chutney and pickles", 30, "g")],
        "music": "Late-night jazz: Bill Evans, Chet Baker, Melody Gardot.",
        "game": "Rank them blind, then turn the flags over.",
        "timing": [(60, "Cheese out of the fridge"), (20, "Flags in, mild to strong, clockwise"), (0, "Start mild"), (-90, "The blue one")],
        "steps": [_s("Lay out the cheese", 15, 0, "hob", 0, 45), _s("Bread and fruit", 15)]},
    "birthday": {
        "line": "A potluck with candles. Someone hides the cake, someone else forgets the matches.",
        "list": [("Mains, all together", 220, "g"), ("Sides", 200, "g"), ("Cake", 1.1, ""), ("Candles and matches", 8, "pack"), ("Something to toast with, fizzy or not", 150, "ml")],
        "music": "The birthday person's teenage years, in order.",
        "game": "Everyone tells one story about them. Two minutes, no slideshows.",
        "timing": [(60, "Hide the cake"), (15, "Matches in your pocket"), (0, "Dinner"), (-75, "Lights off, cake in"), (-90, "Stories")],
        "steps": [_s("Mains to warm", 5, 40, "oven", 170), _s("Sides", 25)]},
    "classic": {
        "line": "A little of everything, and nobody cooks more than one thing.",
        "list": [("Mains, all together", 220, "g"), ("Sides and salad", 200, "g"), ("Bread", 100, "g"), ("Dessert", 1.1, ""), ("Drinks without alcohol", 900, "ml")],
        "music": "Let each guest add three songs. No skipping.",
        "game": "Label the dishes, then guess who brought what.",
        "timing": [(60, "Clear a shelf in the fridge and the whole counter"), (30, "Oven on low for whatever arrives hot"), (0, "Lids off"), (-60, "Dessert")],
        "steps": [_s("Keep dishes warm", 0, 45, "oven", 90), _s("Set the table", 20)]},
}


def amount(per, unit, adults, kids, metric=True):
    """'1.5 kg', '18', '2 packs' for this many people (children eat half)."""
    n = per * (adults + kids * 0.5)
    if unit == "pack":
        k = int((adults + kids + per - 1) // per)
        return "%d pack%s" % (max(1, k), "" if k <= 1 else "s")
    if unit in ("g", "ml"):
        if metric:
            return ("%d %s" % (round(n / 50.0) * 50 or 50, unit)) if n < 1000 else ("%.1f %s" % (n / 1000.0, "kg" if unit == "g" else "litres")).replace(".0 ", " ")
        if unit == "g":
            return "%d oz" % round(n / 28.35) if n < 454 else ("%.1f lb" % (n / 453.6)).replace(".0 ", " ")
        return "%d fl oz" % round(n / 29.57) if n < 946 else ("%.1f quarts" % (n / 946.0)).replace(".0 ", " ")
    return "%d" % (int(n) if n == int(n) else int(n) + 1)


def when(minutes):
    """120 -> '2 h before', 0 -> 'Dinner', -60 -> '1 h later'."""
    if not minutes:
        return "Dinner"
    m = abs(minutes)
    words = "the day before" if m >= 1200 else ("%d h" % (m // 60) + (" %d" % (m % 60) if m % 60 else "")) if m >= 60 else "%d min" % m
    return words if m >= 1200 else words + (" before" if minutes > 0 else " in")
