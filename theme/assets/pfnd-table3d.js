/* pfnd-table3d.js: the dinner table in 3D, drawn like the rest of Plan Friday: flat paper colours and ink outlines.
   Needs nd-stage.js (ND.stage) and its three.js; without WebGL the page keeps the drawn picture inside the element.

   PFTable.mount(el, json, onpick)  the party page. json = {"seats": [{"name", "dish", "cat", "allergy", "late", "me", "maybe"}],
                                    "day": "Sat 7 pm", "on": true, "empty": 2}; onpick(index) when someone is tapped
   "extras": [{"dish", "cat"}] are the other dishes on the table.
   PFTable.update(el, json)         new data for the same stage: people and dishes move, arrive or leave
   PFTable.landing(root)            the first screen: [data-pfnd-stage], [data-pfnd-add], [data-pfnd-say], [data-pfnd-again].
                                    Every tap seats a friend who brings a dish; the sixth one gets the day stamped.
   The picture is decoration for screen readers: the same facts are always in the page as words and buttons. */
(function () {
  'use strict';
  var SKIN = ['#F1C9A5', '#C98F62', '#8A5A3B', '#E3AE84', '#5F3D2A', '#F6D9BE'], HAIR = ['#2B2A27', '#6B4327', '#B5702C', '#D9D2C3', '#8C2F1E', '#443A33'];
  var SHIRT = ['#6B8E72', '#D9694A', '#4C7391', '#F2C94C', '#A8628A', '#4A5E4E', '#C9825A', '#7D86B8'];
  function hash(s) { var h = 7; for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0; return h; }
  function kind(dish, cat) {
    var t = (dish + ' ' + (cat || '')).toLowerCase();
    if (/soup|stew|chil|curry|gravy|fondue|sauce|dip|compote/.test(t)) return 'pot';
    if (/bread|bun|loaf|dough|tortilla|baguette|focaccia/.test(t)) return 'bread';
    if (/salad|fruit|veg|slaw|green|leaves|topping|salsa|snack/.test(t)) return 'bowl';
    if (/wine|drink|cider|juice|coffee|beer|water|tea|punch|soda/.test(t)) return 'bottle';
    if (/cake|candle/.test(t)) return 'cake';
    if (/pie|tart|crumble|dessert|pudding|quiche|pizza|cheese|sweet/.test(t)) return 'pie';
    return 'dish';
  }
  function rebuild(el) { if (el.__pf && window.ND) build(el); }
  new MutationObserver(function () { document.querySelectorAll('.pfnd-stage').forEach(rebuild); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

  function build(el) {
    var st = el.__pf;
    el.classList.add('pfnd-stage');
    var ready = document.fonts && document.fonts.load ? Promise.all([document.fonts.load('40px "Caveat Brush"'), document.fonts.load('700 40px Caveat')]).catch(function () {}) : Promise.resolve();
    ready.then(function () {
      if (!el.isConnected || el.__pf !== st || !window.ND) return;
      st.stage = ND.stage(el, { fov: 34, camera: [0, 5.4, 8.6], look: [0, .55, -.15], build: function (ctx) { return scene(ctx, st); } });
    });
  }

  function scene(ctx, st) {
    var T = ctx.THREE, S = ctx.scene, still = ctx.still;
    var INK = ctx.color('--c-ink', '#2B2A27'), PAPER = ctx.color('--c-surface', '#FFFDF8'), dark = PAPER.r < .5;
    var CLOTH = new T.Color(dark ? '#EFE6D2' : '#FFFDF8'), WOOD = new T.Color(dark ? '#A98256' : '#D9A668');
    var YEL = new T.Color('#F2C94C'), SAGE = new T.Color('#6B8E72'), RED = new T.Color('#D9694A');
    var line = new T.MeshBasicMaterial({ color: dark ? new T.Color('#12110F') : INK, side: T.BackSide });
    var mats = {};
    function mat(c) { var k = c.getHexString ? c.getHexString() : c; return mats[k] || (mats[k] = new T.MeshLambertMaterial({ color: c })); }
    S.add(new T.HemisphereLight(0xffffff, dark ? 0x9a8f7c : 0xe8dcc0, dark ? 2.1 : 2.5));
    var sun = new T.DirectionalLight(0xfff1d6, 1.5); sun.position.set(-4, 8, 5); S.add(sun);
    /* a shape and its ink outline (the same shape, a little fatter, seen from inside) */
    function ink(geo, colour, t) {
      var g = new T.Group(), m = new T.Mesh(geo, mat(colour)), o = geo.clone(), p = o.attributes.position, n = o.attributes.normal;
      t = t || .028;
      for (var i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) + n.getX(i) * t, p.getY(i) + n.getY(i) * t, p.getZ(i) + n.getZ(i) * t);
      g.add(m, new T.Mesh(o, line)); return g;
    }
    function at(o, x, y, z, ry) { o.position.set(x, y, z); if (ry) o.rotation.y = ry; return o; }
    function cyl(a, b, h, c, t, seg) { return ink(new T.CylinderGeometry(a, b, h, seg || 28), c, t); }
    function ball(r, c, t) { return ink(new T.SphereGeometry(r, 20, 14), c, t); }
    function box(x, y, z, c, t) { return ink(new T.BoxGeometry(x, y, z), c, t); }
    /* words on paper */
    function paper(w, h, draw) {
      var c = document.createElement('canvas'), s = 256; c.width = Math.round(w * s); c.height = Math.round(h * s);
      var x = c.getContext('2d'); draw(x, c.width, c.height);
      var tx = new T.CanvasTexture(c); tx.colorSpace = T.SRGBColorSpace; tx.anisotropy = 4;
      return new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: tx, transparent: true, side: T.DoubleSide }));
    }
    function edge(x, w, h, fill, stroke, lw) {
      x.fillStyle = fill; x.strokeStyle = stroke; x.lineWidth = lw; x.lineJoin = 'round'; x.beginPath();
      x.moveTo(lw, lw * 1.6); x.lineTo(w - lw * 1.3, lw); x.lineTo(w - lw, h - lw * 1.5); x.lineTo(lw * 1.5, h - lw); x.closePath(); x.fill(); x.stroke();
    }
    function fit(x, text, w, size, font) { do { x.font = font.replace('$', size); size -= 3; } while (size > 14 && x.measureText(text).width > w); }

    var world = new T.Group(); S.add(world);
    /* table, cloth, legs, a soft drawn shadow on the floor */
    var RX = 2.35, RZ = 1.42, TOP = .86;
    var shade = new T.Mesh(new T.CircleGeometry(1, 48), new T.MeshBasicMaterial({ color: INK, transparent: true, opacity: dark ? .16 : .09 }));
    shade.rotation.x = -Math.PI / 2; shade.scale.set(3.05, 2.1, 1); shade.position.y = -.24; world.add(shade);
    var top = cyl(1, 1, .1, WOOD, .02, 56); top.scale.set(RX + .1, 1, RZ + .1); top.position.y = TOP - .07; world.add(top);
    var cloth = cyl(1, 1, .05, CLOTH, .012, 56); cloth.scale.set(RX - .06, 1, RZ - .06); cloth.position.y = TOP; world.add(cloth);
    var stripe = new T.Mesh(new T.RingGeometry(.9, .93, 56), new T.MeshBasicMaterial({ color: RED })); stripe.rotation.x = -Math.PI / 2; stripe.scale.set(RX - .06, RZ - .06, 1); stripe.position.y = TOP + .032; world.add(stripe);
    [[-1.3, .6], [1.3, .6], [-1.3, -.6], [1.3, -.6]].forEach(function (q) { world.add(at(cyl(.07, .05, 1, WOOD, .025, 10), q[0], .28, q[1])); });
    /* candles */
    var flames = [];
    [[-.3, -.28], [.32, -.34]].forEach(function (q) {
      world.add(at(cyl(.1, .12, .06, SAGE, .02), q[0], TOP + .06, q[1])); world.add(at(cyl(.045, .045, .36, new T.Color('#FFF6E0'), .02), q[0], TOP + .25, q[1]));
      var f = new T.Mesh(new T.SphereGeometry(.055, 12, 10), new T.MeshBasicMaterial({ color: '#F2A33A' })); f.scale.y = 1.9; f.position.set(q[0], TOP + .54, q[1]); world.add(f); flames.push(f);
    });

    /* the day, on a sheet of paper behind the table, and its stamp */
    var sheet = new T.Group(); sheet.position.set(0, 3.02, -2.7); sheet.rotation.x = -.16; world.add(sheet);
    var page = null, stamp = null, stampAt = 1;
    function day(text, on) {
      if (page) { sheet.remove(page); page.material.map.dispose(); page.material.dispose(); page.geometry.dispose(); }
      page = paper(2.9, .92, function (x, w, h) {
        edge(x, w, h, '#FFFDF8', '#2B2A27', 7); x.fillStyle = '#2B2A27'; x.textBaseline = 'middle';
        x.textAlign = on ? 'left' : 'center'; fit(x, text, on ? w * .48 : w * .88, 112, '$px "Caveat Brush"'); x.fillText(text, on ? w * .06 : w / 2, h * .53);
      });
      sheet.add(page);
      if (on && !stamp) {
        stamp = paper(1.12, .66, function (x, w, h) {
          x.strokeStyle = x.fillStyle = '#A3301F'; x.lineWidth = 9; x.beginPath(); x.ellipse(w / 2, h / 2, w * .46, h * .42, 0, 0, 7); x.stroke();
          x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '84px "Caveat Brush"'; x.fillText("It's on!", w / 2, h * .53);
        });
        stamp.position.set(.82, 0, .03); stamp.rotation.z = .13; sheet.add(stamp); stampAt = still ? 1 : 0;
      } else if (!on && stamp) { sheet.remove(stamp); stamp = null; }
    }

    /* people */
    function friend(seat) {
      var h = hash(seat.name || '?'), g = new T.Group(), body = new T.Group(), shirt = new T.Color(seat.me ? '#F2C94C' : SHIRT[h % SHIRT.length]);
      var chair = new T.Group(); chair.add(at(box(.52, .07, .48, WOOD, .022), 0, .42, 0)); chair.add(at(box(.52, .34, .06, WOOD, .022), 0, 1, -.25));
      [-.2, .2].forEach(function (x) { chair.add(at(cyl(.03, .03, 1.1, WOOD, .018, 8), x, .55, -.25)); chair.add(at(cyl(.03, .03, .62, WOOD, .018, 8), x, .1, .2)); });
      g.add(chair); g.add(body);
      if (seat.empty) return g;
      var torso = ink(new T.CapsuleGeometry(.23, .36, 6, 18), shirt, .028); torso.position.y = .82; body.add(torso);
      var head = new T.Group(); head.position.y = 1.42; body.add(head);
      head.add(ball(.235, new T.Color(SKIN[(h >> 3) % SKIN.length])));
      var hairC = new T.Color(seat.hair || HAIR[(h >> 6) % HAIR.length]), hair = ink(new T.SphereGeometry(.25, 20, 12, 0, 7, 0, 1.45), hairC, .022); hair.rotation.x = -.42; hair.position.y = .02; head.add(hair);
      if ((h >> 9) % 3 === 0) head.add(at(ball(.1, hairC, .02), 0, .29, -.08)); else if ((h >> 9) % 3 === 1) { head.add(at(ball(.1, hairC, .02), -.22, -.06, -.1)); head.add(at(ball(.1, hairC, .02), .22, -.06, -.1)); }
      var dot = new T.MeshBasicMaterial({ color: '#2B2A27' }), eye = new T.SphereGeometry(.026, 8, 8);
      [-.085, .085].forEach(function (x) { head.add(at(new T.Mesh(eye, dot), x, .02, .232)); });
      var mouth = new T.Mesh(new T.TorusGeometry(.07, .012, 6, 14, Math.PI), dot); mouth.rotation.z = Math.PI; mouth.position.set(0, -.055, .228); head.add(mouth);
      [-1, 1].forEach(function (s) { var a = ink(new T.CapsuleGeometry(.06, .3, 4, 10), shirt, .022); a.position.set(s * .25, .84, .18); a.rotation.x = -1.05; a.rotation.z = s * .2; body.add(a); });
      g.userData.head = head; g.userData.body = body; g.userData.wob = h % 7;
      if (seat.maybe) body.scale.set(.94, .94, .94);
      return g;
    }
    var plateC = new T.Color('#FFFFFF');
    function place(seat) {
      var g = new T.Group(); g.add(cyl(.23, .19, .035, plateC, .014)); var r = new T.Mesh(new T.RingGeometry(.13, .145, 28), new T.MeshBasicMaterial({ color: '#6B8E72' })); r.rotation.x = -Math.PI / 2; r.position.y = .02; g.add(r);
      return g;
    }
    function card(seat) {
      var name = seat.empty ? (st.data.plus || '+ You?') : seat.name, w = .92, m = paper(w, .36, function (x, cw, ch) {
        edge(x, cw, ch, seat.me || seat.empty ? '#FBEFC4' : '#FFFDF8', '#2B2A27', 7); x.fillStyle = '#2B2A27'; x.textAlign = 'center'; x.textBaseline = 'middle';
        fit(x, name, cw * .84, 74, '$px "Caveat Brush"'); x.fillText(name, cw / 2, ch * .54);
      });
      return m;
    }
    function flag(text, colour, fill) {
      return paper(.95, .3, function (x, w, h) { edge(x, w, h, fill, colour, 8); x.fillStyle = colour; x.textAlign = 'center'; x.textBaseline = 'middle'; fit(x, text, w * .86, 58, '700 $px Caveat'); x.fillText(text, w / 2, h * .53); });
    }
    function food(seat) {
      var k = kind(seat.dish, seat.cat), g = new T.Group(), h = hash(seat.dish || ''), hot = [RED, YEL, new T.Color('#C9825A'), SAGE][h % 4];
      if (k === 'pot') { g.add(at(cyl(.21, .19, .2, RED), 0, .1, 0)); g.add(at(cyl(.175, .175, .02, hot === RED ? YEL : hot, .004), 0, .2, 0)); [-1, 1].forEach(function (s) { g.add(at(box(.08, .04, .1, RED, .018), s * .24, .14, 0)); }); g.userData.steam = 1; }
      else if (k === 'bread') { var l = ink(new T.CapsuleGeometry(.11, .3, 5, 14), new T.Color('#D8A05B')); l.rotation.z = Math.PI / 2; l.position.y = .1; g.add(l); [-.1, 0, .1].forEach(function (x) { var c = box(.02, .02, .14, new T.Color('#F6E2BC'), .004); c.rotation.y = .5; g.add(at(c, x, .21, 0, .5)); }); }
      else if (k === 'bowl') { var b = ink(new T.SphereGeometry(.23, 22, 10, 0, 7, Math.PI / 2, 1.2), new T.Color('#4C7391')); b.position.y = .22; g.add(b); for (var i = 0; i < 7; i++) g.add(at(ball(.075, i % 3 ? SAGE : RED, .014), Math.cos(i * 1.9) * .11 * (i ? 1 : 0), .23 + (i % 2) * .03, Math.sin(i * 1.9) * .11 * (i ? 1 : 0))); }
      else if (k === 'bottle') { g.add(at(cyl(.09, .09, .3, SAGE), 0, .15, 0)); g.add(at(cyl(.035, .08, .12, SAGE), 0, .36, 0)); g.add(at(cyl(.035, .035, .1, SAGE), 0, .46, 0)); g.add(at(cyl(.094, .094, .12, new T.Color('#FFF6E0'), .002), 0, .15, 0)); }
      else if (k === 'cake') { g.add(at(cyl(.22, .22, .18, new T.Color('#F6D9DF')), 0, .09, 0)); g.add(at(cyl(.225, .225, .04, new T.Color('#FFFDF8'), .01), 0, .19, 0)); [-.08, .08].forEach(function (x) { g.add(at(cyl(.014, .014, .14, YEL, .01, 8), x, .27, 0)); }); }
      else if (k === 'pie') { g.add(at(cyl(.25, .2, .09, new T.Color('#FFFFFF')), 0, .045, 0)); g.add(at(cyl(.225, .225, .05, new T.Color('#DDA457'), .014), 0, .1, 0)); [-.08, .08].forEach(function (x) { g.add(at(box(.03, .02, .36, new T.Color('#F3D08C'), .004), x, .135, 0)); g.add(at(box(.36, .02, .03, new T.Color('#F3D08C'), .004), 0, .14, x)); }); }
      else { g.add(at(cyl(.27, .22, .05, new T.Color('#FFFFFF')), 0, .025, 0)); [[-.09, 0], [.09, .05], [0, -.09], [.02, .1]].forEach(function (q, i) { g.add(at(ball(.085, i % 2 ? hot : new T.Color('#C9825A'), .014), q[0], .09, q[1])); }); }
      return g;
    }

    var folks = [], puffs = [];   // {key, seat, g (person), p (plate), c (card), d (dish), a (flag), x: 0..1 arrival}
    function drop(o) { if (!o) return; world.remove(o); o.traverse(function (m) { if (m.geometry) m.geometry.dispose(); if (m.material && m.material.map) { m.material.map.dispose(); m.material.dispose(); } }); }
    function gone(f) { [f.g, f.p, f.c, f.d, f.a].forEach(drop); ctx.pickables.splice(ctx.pickables.indexOf(f.g), 1); }
    function set(data) {
      var want = data.seats.slice(0, 13).map(function (s, i) { return Object.assign({ i: i, key: (s.id || s.name) + '|' + i }, s); });
      if (data.seats.length < 13) for (var e = 0; e < Math.min(data.empty || 0, 13 - data.seats.length); e++) want.push({ empty: true, i: -1, key: 'empty' + e, name: '' });
      folks = folks.filter(function (f) { var ok = want.some(function (w) { return w.key === f.key && w.name === f.seat.name && !!w.me === !!f.seat.me; }); if (!ok) gone(f); return ok; });
      want.forEach(function (w) {
        var f = folks.find(function (q) { return q.key === w.key; });
        if (!f) { f = { key: w.key, seat: {}, x: still ? 1 : 0, g: friend(w), p: place(w), c: card(w), isNew: true }; f.g.userData.seat = w.i; [f.g, f.p, f.c].forEach(function (o) { world.add(o); }); ctx.pickables.push(f.g); folks.push(f); }
        if (f.seat.dish !== w.dish) { drop(f.d); f.d = w.dish ? food(w) : null; if (f.d) { f.dx = still ? 1 : 0; world.add(f.d); } }
        var tag = w.late ? 'late' + w.late : w.allergy || '';
        if (f.tag !== tag) { drop(f.a); f.a = !tag ? null : w.late ? flag('+' + w.late + ' min', '#4A5E4E', '#E3EBE4') : flag(w.allergy, '#A3301F', '#FFF1EC'); f.tag = tag; if (f.a) world.add(f.a); }
        f.seat = w; f.g.userData.seat = w.i;
      });
      folks.sort(function (a, b) { return want.findIndex(function (w) { return w.key === a.key; }) - want.findIndex(function (w) { return w.key === b.key; }); });
      var n = folks.length, span = Math.min(Math.PI * 1.9, .56 * n + (n > 8 ? 0 : .15)), di = 0, own = folks.filter(function (f) { return f.d; }).length, also = (data.extras || []).slice(0, Math.max(0, 10 - own)), dn = own + also.length;
      extras(also);
      function spot(i) { var t = i / Math.max(1, dn) * Math.PI * 2 + .5, r = dn > 1 ? 1 : 0; return [Math.cos(t) * 1.12 * r, Math.sin(t) * .5 * r + .3]; }
      more.forEach(function (g, i) { var q = spot(own + i); g.position.set(q[0], TOP + .03, q[1]); g.scale.setScalar(1.12); });
      folks.forEach(function (f, i) {
        /* fill the far side first, then round the ends; the near side only when the table is full */
        var order = i % 2 ? (i + 1) / 2 : -i / 2, a = -Math.PI / 2 + (order - (n % 2 ? 0 : .5)) * (n > 1 ? span / n : 0);   /* an even number sits evenly round the middle */
        var cx = Math.cos(a), cz = Math.sin(a);
        f.to = { x: cx * (RX + .5), z: cz * (RZ + .52), ry: Math.atan2(-cx * (RX + .5) * .8, -cz * (RZ + .5)), px: cx * (RX - .42), pz: cz * (RZ - .33), near: cz > .3 };
        if (f.d) { var sp = spot(di++); f.to.dx = sp[0]; f.to.dz = sp[1]; }
        if (f.isNew) { f.cur = Object.assign({}, f.to); f.isNew = false; }
        if (f.d && f.cur.dx === undefined) { f.cur.dx = f.to.dx; f.cur.dz = f.to.dz; }
        if (still) f.cur = Object.assign({}, f.to);
      });
      day(data.day || 'Which day?', !!data.on);
    }
    /* what else is on the menu: second dishes, and dishes nobody at the table owns */
    var more = [], moreKey = '';
    function extras(list) {
      var k = JSON.stringify(list); if (k === moreKey) return;
      moreKey = k; more.forEach(drop); more = list.map(function (s) { var g = food(s); world.add(g); return g; });
    }
    st.apply = set; set(st.data);

    var puffG = new T.SphereGeometry(.05, 8, 6), puffM = new T.MeshBasicMaterial({ color: dark ? '#CBC3B3' : '#B8B1A2', transparent: true, opacity: .55 });
    for (var i = 0; i < 6; i++) { var m = new T.Mesh(puffG, puffM); m.visible = false; world.add(m); puffs.push(m); }
    function ease(x) { x = Math.min(1, x); var c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); }
    return {
      frame: function (t, dt) {
        folks.forEach(function (f) {
          f.x = Math.min(1, f.x + dt * 1.9); var k = still ? 1 : ease(f.x), c = f.cur, to = f.to, s = still ? 1 : Math.min(1, dt * 6);
          ['x', 'z', 'ry', 'px', 'pz', 'dx', 'dz'].forEach(function (q) { if (to[q] !== undefined) c[q] = c[q] === undefined ? to[q] : c[q] + (to[q] - c[q]) * s; });
          f.g.position.set(c.x, (1 - k) * 1.6 - .02, c.z); f.g.rotation.y = c.ry; f.g.scale.setScalar(Math.max(.01, k));
          if (f.g.userData.head && !still) { f.g.userData.head.rotation.z = Math.sin(t * .9 + f.g.userData.wob) * .07; f.g.userData.head.rotation.y = Math.sin(t * .5 + f.g.userData.wob * 2) * .22; }
          f.p.position.set(c.px, TOP + .045, c.pz); f.p.scale.setScalar(Math.max(.01, k));
          f.c.position.set(c.x, f.g.userData.head ? 2.02 : 1.5, c.z + .05); f.c.rotation.x = -.42; f.c.scale.setScalar(Math.max(.01, k));
          if (f.a) { f.a.position.set(c.px, TOP + .17, c.pz + (to.near ? -.3 : .24)); f.a.rotation.x = -.55; f.a.scale.setScalar(Math.max(.01, k)); }
          if (f.d) { f.dx = Math.min(1, (f.dx || 0) + dt * 1.6); var q = still ? 1 : ease(Math.max(0, f.dx * 1.4 - .4)); f.d.position.set(c.dx, TOP + .03 + (1 - q) * .9, c.dz); f.d.scale.setScalar(Math.max(.01, q * 1.12)); }
        });
        var pots = folks.filter(function (f) { return f.d && f.d.userData.steam; });
        puffs.forEach(function (m, i) { var f = pots[i % Math.max(1, pots.length)]; m.visible = !!f && !still; if (!f) return; var u = (t * .35 + i / 6) % 1; m.position.set(f.cur.dx + Math.sin(u * 7 + i) * .05, TOP + .3 + u * .55, f.cur.dz); m.scale.setScalar(.5 + (1 - u) * .8); });
        if (!still) flames.forEach(function (f, i) { f.scale.set(1 + Math.sin(t * 9 + i) * .08, 1.9 + Math.sin(t * 11 + i * 2) * .2, 1); });
        if (stamp) { stampAt = Math.min(1, stampAt + dt * 3.2); var z = 1 + Math.pow(1 - stampAt, 2) * 2.2; stamp.scale.setScalar(z); stamp.material.opacity = Math.min(1, stampAt * 1.6); }
      },
      pick: function (o) { while (o && o.userData.seat === undefined) o = o.parent; if (o && st.onpick) st.onpick(o.userData.seat); },
      resize: function (w, h) { var a = w / h, cam = ctx.camera; cam.position.set(0, 4.5, 7.9).multiplyScalar(a < 1.42 ? Math.min(1.5, 1.42 / a) * .94 : .94); cam.lookAt(0, 1.18, -.4); }
    };
  }

  function mount(el, json, onpick) {
    if (!el) return;
    el.__pf = { data: JSON.parse(json), onpick: onpick || null, apply: null, stage: null };
    build(el);
  }
  function update(el, json) {
    if (!el || !el.__pf) return;
    var st = el.__pf; st.data = JSON.parse(json);
    if (st.apply) { st.apply(st.data); if (st.stage) st.stage.redraw(); }
  }

  /* ------------------------------------------------------------------ the first screen */
  var CAST = [
    { name: 'Priya', dish: 'Red lentil soup', cat: 'Soup', say: 'Priya brings a red lentil soup.' },
    { name: 'Lou', hair: '#6B4226', dish: 'Apple crumble', cat: 'Dessert', allergy: 'no nuts', say: 'Lou brings an apple crumble. No nuts for Lou: the card goes by the right plate, and only you see the name.' },
    { name: 'Kofi', dish: 'Hot spiced cider', cat: 'Drinks', say: 'Kofi has the hot spiced cider.' },
    { name: 'Grandma', hair: '#D9D2C3', dish: 'Rye bread', cat: 'Bread', say: 'Grandma has no phone, so you answer for her. She brings bread, obviously.' },
    { name: 'Sam', dish: 'Bitter leaf salad', cat: 'Salad', late: 20, say: 'Sam brings the salad and is running 20 minutes late. One tap told you.' },
    { name: 'Jonah', dish: 'Lemon tart', cat: 'Dessert', say: "Jonah brings a lemon tart. That's everyone: Saturday, 7 pm. It's on!" }];
  function landing(root) {
    var el = root.querySelector('[data-pfnd-stage]'), add = root.querySelector('[data-pfnd-add]'), say = root.querySelector('[data-pfnd-say]'), again = root.querySelector('[data-pfnd-again]');
    var n = 0;
    function data() {
      var seats = [{ name: 'You', dish: 'Tomato soup', cat: 'Soup', me: true }].concat(CAST.slice(0, n)), on = n >= CAST.length;
      return JSON.stringify({ seats: seats, day: on ? 'Sat 7 pm' : n ? 'Saturday: ' + (n + 1) + ' free' : 'Friday? Saturday?', on: on, empty: on ? 0 : 1, plus: '+ a friend' });
    }
    function seat() {
      if (n >= CAST.length) return;
      say.textContent = CAST[n].say; n++; update(el, data());
      var on = n >= CAST.length; add.hidden = on; again.hidden = !on;
      if (on) { again.focus({ preventScroll: true }); if (window.PF && PF.confetti) PF.confetti(); }
    }
    add.addEventListener('click', seat);
    again.addEventListener('click', function () { n = 0; again.hidden = true; add.hidden = false; say.textContent = again.getAttribute('data-first'); add.focus({ preventScroll: true }); update(el, data()); });
    mount(el, data(), seat);
  }
  window.PFTable = { mount: mount, update: update, landing: landing };
})();
