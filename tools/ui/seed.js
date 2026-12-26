/* For screenshots of member pages: sign up a fresh account, make a party with guests, allergies, dishes, a kitty and a
   cooking plan through the app's own server calls, and one page in the dinner book. Resolves to window.SEED (addresses). */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 30000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  /* the app's own server functions, called as the signed-in browser would (Anvil's Python runtime: Sk) */
  const srv = Sk.sysmodules.mp$subscript(new Sk.builtin.str('anvil.server')), pyCall = srv.tp$getattr(new Sk.builtin.str('call_s'));
  const call = async (fn, ...a) => { const r = Sk.ffi.remapToJs(await Sk.misceval.asyncToPromise(() => Sk.misceval.callsimOrSuspendArray(pyCall, [fn, ...a].map((x) => Sk.ffi.remapToPy(x))))); if (r && r.ok === false) throw new Error(fn + ': ' + r.error); return r; };
  const day = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  try {
    if (location.hash !== '#home') {   /* already signed in: the app opened on home */
    if (location.hash !== '#auth/signup') window.UI_READY = false;
    location.hash = '#auth/signup';
    await until(() => window.UI_READY && $$('.au-card input').length >= 3, 'sign-up');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
    type(inputs[0], 'Sam Rivera'); type(inputs[1], 'shots' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
    $$('.anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
    await until(() => location.hash === '#home' && window.UI_READY, 'home', 60000);
    }
    const off = -new Date().getTimezoneOffset(), today = day(0) + '|late';
    const p = await call('create_party', { title: 'Raclette with the neighbours', blurb: 'Bring a jumper you can spill cheese on.', location: '12 Rue des Lilas, 3rd floor', style: 'potluck', cover: 'raclette',
      cap: 10, slots: [today, day(1) + '|dinner'], categories: ['Cheese', 'Vegetables for the grill', 'Dessert', 'Drinks'], wanted: { Cheese: 2, 'Vegetables for the grill': 2, Dessert: 1, Drinks: 2 },
      theme: 'raclette', hide_addr: true, off: off });
    const who = [['Priya', 'yes', 2, { kids: 1, dry: 1, allergy: { items: ['nuts'], text: 'Even traces of hazelnut', share: false } }, 'Dessert', 'Hazelnut brownies'],
      ['Kofi', 'yes', 0, {}, 'Drinks', 'Hot spiced cider'], ['Lou', 'maybe', 0, { diet: ['veg'] }, 'Cheese', 'A wheel of raclette']];
    /* this browser is the host, so the guests are ones the host answers for (a real guest joins from another browser) */
    for (const [name, rsvp, plus, more] of who) await call('host_save_guest', p.id, null, Object.assign({ name: name, rsvp: rsvp, plus: plus, avail: { [today]: 'yes' } }, more));
    for (const w of who) await call('dish_add', p.token, null, { category: w[4], name: w[5], serves: 6 });
    await call('host_save_guest', p.id, null, { name: 'Grandma', rsvp: 'yes', plus: 0, diet: [], allergy: { items: [], text: 'No raw onion' } });
    await call('dish_add', p.token, null, { category: 'Vegetables for the grill', name: 'Peppers and mushrooms', serves: 8 });
    await call('kitty_add', p.token, null, 'Cheese and potatoes', 64.5, 'all'); await call('kitty_add', p.token, null, 'Cider', 18, 'drinks');
    await call('host_kid_share', p.id, 0.5);
    await call('host_arrival', p.id, { door: '4711, second bell', parking: 'Free after 6 behind the church', phone: '+1 514 555 0100' }, off);
    await call('lock_slot', p.id, today, '21:30');
    await call('save_plan', p.id, { serve: '21:45', ovens: 1, unit: 'C', items: [{ name: 'Roast chicken', prep: 15, cook: 90, where: 'oven', temp: 180, rest: 15, early: 0 }, { name: 'Potatoes', prep: 10, cook: 45, where: 'oven', temp: 220, rest: 0, early: 0 }, { name: 'Green salad', prep: 10, cook: 0, where: 'hob', temp: 0, rest: 0, early: 0 }] });
    await call('book_save', null, { title: 'Soup night', day: day(-20), people: ['Priya', 'Kofi', 'Bea'], served: [{ n: 'Lentil soup', s: 'out' }, { n: 'Rye bread', s: 'left' }], note: 'Make double the soup.', years: 1 });
    window.SEED = { home: '#home', party: '#p/' + p.token, kitchen: '#kitchen/' + encodeURIComponent(p.id), cards: '#cards/' + encodeURIComponent(p.id), book: '#book', edit: '#edit/' + encodeURIComponent(p.id), token: p.token };
    return window.SEED;
  } catch (e) {
    return { error: String(e && e.message || e) };
  }
})();
