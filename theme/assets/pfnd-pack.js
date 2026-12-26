/* pfnd-pack.js: the printable table pack. Draws the sheets as HTML in real millimetres and prints only them.

   PFPack.show(el, json, size, parts)   a preview in the page. json = the server's table_pack reply (style, menu, places,
                                        labels, allergies), size "a4" | "letter", parts "menu,places,labels,allergies"
   PFPack.print()                       prints the last preview, on white paper whatever the page's own theme is
   PFPack.sheets()                      how many sheets that is
   Dashed grey lines are cut lines; dotted ones are fold lines. The layouts keep 10 mm margins on A4 and on Letter. */
(function () {
  'use strict';
  var PAPER = { a4: [210, 297], letter: [215.9, 279.4] }, last = null;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var NAMES = { milk: 'milk', eggs: 'eggs', gluten: 'gluten', peanuts: 'peanuts', nuts: 'tree nuts', sesame: 'sesame', soy: 'soya', fish: 'fish', shellfish: 'crustaceans', molluscs: 'molluscs', mustard: 'mustard', celery: 'celery', lupin: 'lupin', sulphites: 'sulphites' };
  var TAGS = { veg: 'vegetarian', vegan: 'vegan', gf: 'gluten-free', df: 'dairy-free', nuts: 'has nuts', spicy: 'spicy' };
  function orn(st, cls) { return '<svg class="pfp-orn ' + (cls || '') + '" viewBox="0 0 110 50" aria-hidden="true">' + st.orn.replace(/INK/g, st.ink).replace(/SPOT/g, st.spot) + '</svg>'; }
  /* letters shrink with the length of the word, so a long name still fits its card */
  function pt(text, big, room) { var n = String(text || '').length; return Math.max(big * .36, Math.min(big, big * room / Math.max(1, n))).toFixed(1); }
  function frame(st) { return '<i class="pfp-frame pfp-f-' + st.frame + '"></i>'; }
  function tent(st, title, small, big) {
    var face = '<div class="pfp-face">' + frame(st) + orn(st) + '<div class="pfp-name" style="font-size:' + pt(title, big, 9) + 'pt">' + (title ? esc(title) : '<span class="pfp-blank"></span>') + '</div>' +
      (small ? '<div class="pfp-small">' + esc(small) + '</div>' : '') + '</div>';
    return '<div class="pfp-tent"><div class="pfp-up">' + face + '</div>' + face + '</div>';
  }
  function chunk(a, n) { var o = []; for (var i = 0; i < a.length; i += n) o.push(a.slice(i, i + n)); return o; }
  function build(d, size, parts) {
    var st = d.style, out = [], P = PAPER[size] || PAPER.a4;
    function sheet(cls, html, what) { out.push('<section class="pfp-sheet ' + cls + '" data-what="' + what + '" style="width:' + P[0] + 'mm;height:' + (P[1] - .4) + 'mm">' + html + '</section>'); }
    if (parts.indexOf('menu') >= 0) {
      /* long menus go on to another card: about 15 lines each */
      var cards = [[]], lines = 0;
      d.menu.forEach(function (c) {
        chunk(c.dishes, 9).forEach(function (some, i) {
          var need = some.length + 1.6; if (lines + need > 14 && lines) { cards.push([]); lines = 0; }
          cards[cards.length - 1].push({ cat: i ? c.cat + ' (more)' : c.cat, dishes: some }); lines += need;
        });
      });
      cards.forEach(function (cats, i) {
        sheet('pfp-one', '<div class="pfp-menu pfp-cut">' + frame(st) + orn(st) + '<h1 style="font-size:' + pt(d.title, 34, 18) + 'pt">' + esc(d.title) + '</h1>' +
          (d.when || d.host ? '<p class="pfp-small">' + esc([d.when, d.host ? 'at ' + d.host + "'s" : ''].filter(Boolean).join(', ')) + '</p>' : '') +
          (cats.length ? cats.map(function (c) { return '<h2>' + esc(c.cat) + '</h2>' + c.dishes.map(function (x) {
            return '<p class="pfp-dish">' + esc(x.name) + (x.tags.length ? ' <small>' + esc(x.tags.map(function (t) { return TAGS[t] || t; }).join(', ')) + '</small>' : '') + '</p>'; }).join(''); }).join('')
            : '<p class="pfp-dish">The dishes appear here as your guests promise them.</p>') + orn(st, 'pfp-end') + '</div>', 'menu');
      });
    }
    if (parts.indexOf('places') >= 0 && d.places) chunk(d.places, 6).forEach(function (some) { sheet('pfp-grid pfp-tents', some.map(function (x) { return tent(st, x.name, x.small, 34); }).join(''), 'places'); });
    if (parts.indexOf('labels') >= 0 && d.labels) chunk(d.labels, 6).forEach(function (some) { sheet('pfp-grid pfp-tents', some.map(function (x) {
      return tent(st, x.name, [x.by ? 'from ' + x.by : '', x.tags.map(function (t) { return TAGS[t] || t; }).join(', ')].filter(Boolean).join(' · '), 24); }).join(''), 'labels'); });
    if (parts.indexOf('allergies') >= 0) chunk(d.allergies, 6).forEach(function (some) { sheet('pfp-grid pfp-allergy', some.map(function (x) {
      var what = x.items.map(function (k) { return NAMES[k] || k; });
      return '<div class="pfp-acard">' + frame(st) + '<div class="pfp-aname" style="font-size:' + pt(x.name, 22, 12) + 'pt">' + esc(x.name) + '</div>' +
        (what.length ? '<p class="pfp-no">No ' + esc(what.join(', no ')) + '</p>' : '') + (x.text ? '<p class="pfp-atext">' + esc(x.text) + '</p>' : '') +
        (x.checks.length ? '<p class="pfp-check">Check first: ' + esc(x.checks.map(function (c) { return c.dish; }).join(', ')) + '</p>' : '') +
        '<p class="pfp-ask">Not sure about a dish? Ask the cook and read the label.</p></div>'; }).join(''), 'allergies'); });
    return '<div class="pfp" style="--pi:' + st.ink + ';--ps:' + st.spot + ';--pt:' + st.tint + ';--ph:\'' + st.head + '\';--pb:\'' + st.body + '\'"' + (st.upper ? ' data-upper="1"' : '') + '>' + out.join('') + '</div>';
  }
  function show(el, json, size, parts) {
    last = { html: build(JSON.parse(json), size, String(parts).split(',')), size: size };
    el.innerHTML = last.html;
    var box = el.firstChild, sheets = box.querySelectorAll('.pfp-sheet');
    el.classList.add('pfp-preview');
    function scale() {
      if (!el.isConnected) return removeEventListener('resize', scale);
      if (!sheets.length || !el.clientWidth) return;
      var w = sheets[0].offsetWidth, cols = el.clientWidth > 900 ? 3 : el.clientWidth > 560 ? 2 : 1, k = Math.min(1, (el.clientWidth - (cols - 1) * 22 - 8) / cols / w);
      box.style.setProperty('--k', k); sheets.forEach(function (s) { s.style.marginRight = (-w * (1 - k)) + 'px'; s.style.marginBottom = (-s.offsetHeight * (1 - k)) + 'px'; });
    }
    scale(); addEventListener('resize', scale);
    return sheets.length;
  }
  function print() {
    if (!last) return false;
    var old = document.getElementById('pfnd-print'); if (old) old.remove();
    var root = document.createElement('div'); root.id = 'pfnd-print'; root.innerHTML = last.html;
    var css = document.createElement('style'); css.textContent = '@page { size: ' + (last.size === 'letter' ? 'letter' : 'A4') + ' portrait; margin: 0 }'; root.appendChild(css);
    document.body.appendChild(root); document.documentElement.classList.add('pfnd-printing');
    function done() { document.documentElement.classList.remove('pfnd-printing'); root.remove(); window.removeEventListener('afterprint', done); }
    window.addEventListener('afterprint', done);
    (document.fonts && document.fonts.ready || Promise.resolve()).then(function () { window.print(); });
    return true;
  }
  window.PFPack = { show: show, print: print, sheets: function () { return last ? (last.html.match(/class="pfp-sheet/g) || []).length : 0; } };
})();
