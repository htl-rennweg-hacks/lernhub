var LH = {};
function $(i) { return document.getElementById(i); }
function fillSel(id, arr, ph) {
  var s = $(id), i;
  s.options.length = 0;
  s.options[0] = new Option(ph, "");
  for (i = 0; i < arr.length; i++) { s.options[i + 1] = new Option(arr[i].n, i); }
}
function idx(id) { return $(id).selectedIndex - 1; }
function clr() { $('out').innerHTML = ''; }
function findK(arr, k) { var i; for (i = 0; i < arr.length; i++) { if (arr[i].k == k) { return i; } } return -1; }
function setHash() {
  var s = idx('s'), f = idx('f'), c = idx('c'), e = idx('e'), h = '';
  if (s >= 0) { h = TREE[s].k; if (f >= 0) { h += '/' + TREE[s].f[f].k; if (c >= 0) { h += '/' + TREE[s].f[f].c[c].k; if (e >= 0) { h += '/' + TREE[s].f[f].c[c].e[e].k; } } } }
  location.hash = h;
}
function onS() { var s = idx('s'); fillSel('f', s < 0 ? [] : TREE[s].f, 'Fach w\u00e4hlen'); fillSel('c', [], 'Klasse'); fillSel('e', [], 'Pr\u00fcfung'); clr(); setHash(); }
function onF() { var s = idx('s'), f = idx('f'); fillSel('c', f < 0 ? [] : TREE[s].f[f].c, 'Klasse w\u00e4hlen'); fillSel('e', [], 'Pr\u00fcfung'); clr(); setHash(); }
function onC() { var s = idx('s'), f = idx('f'), c = idx('c'); fillSel('e', c < 0 ? [] : TREE[s].f[f].c[c].e, 'Pr\u00fcfung w\u00e4hlen'); clr(); setHash(); }
function onE() {
  var s = idx('s'), f = idx('f'), c = idx('c'), e = idx('e'), sc;
  clr();
  setHash();
  if (e < 0) { return; }
  $('out').innerHTML = 'Lade...';
  sc = document.createElement('script');
  sc.type = 'text/javascript';
  sc.src = 'e/' + TREE[s].f[f].c[c].e[e].id + '.js';
  document.getElementsByTagName('head')[0].appendChild(sc);
}
function pick(po, k) {
  var a = po.slice(0), r = [], j;
  while (r.length < k && a.length) { j = Math.floor(Math.random() * a.length); r.push(a.splice(j, 1)[0]); }
  return r;
}
LH.exam = function (o) { LH.data = o; LH.show(); };
LH.sol = function () { var o = $('out'); o.className = (o.className == 'sol') ? '' : 'sol'; return false; };
LH.mix = function () { LH.show(); return false; };
function sheetLinks(o) {
  var r = '', i;
  for (i = 0; i < o.sh.length; i++) {
    r += 'Blatt ' + (i + 1) + ': <a href="' + o.sh[i][0] + '">Aufgaben</a> | <a href="' + o.sh[i][1] + '">L&ouml;sungen</a><br>';
  }
  return r;
}
LH.show = function () {
  var o = LH.data, h, i, j, t, l;
  h = '<h2>' + o.t + '</h2><p><b>&Uuml;bungsbl&auml;tter (PDF, jede Nacht neu):</b><br>' + sheetLinks(o) + '<br>' +
      '<a href="#" onclick="return LH.mix()">Neue Aufgaben w&uuml;rfeln</a> | <a href="#" onclick="return LH.sol()">L&ouml;sungen ein/aus</a></p>';
  for (i = 0; i < o.tp.length; i++) {
    t = o.tp[i];
    h += '<h3>' + t.n + '</h3>';
    if (t.th) { h += '<p>' + t.th + '</p>'; }
    l = t.fx.concat(pick(t.po, t.k));
    h += '<ol>';
    for (j = 0; j < l.length; j++) { h += '<li>' + l[j].q + '<div class="a">' + l[j].a + '</div></li>'; }
    h += '</ol>';
  }
  $('out').innerHTML = h;
};
$('stand').innerHTML = 'Stand: ' + TREE_DATE;
fillSel('s', TREE, 'Schule w\u00e4hlen');
fillSel('f', [], 'Fach'); fillSel('c', [], 'Klasse'); fillSel('e', [], 'Pr\u00fcfung');
function fromHash() {
  var p = location.hash.replace(/^#/, '').split('/'), s, f, c, e;
  s = findK(TREE, p[0]); if (s < 0) { return false; }
  $('s').selectedIndex = s + 1; onS();
  f = p[1] ? findK(TREE[s].f, p[1]) : -1; if (f < 0) { return true; }
  $('f').selectedIndex = f + 1; onF();
  c = p[2] ? findK(TREE[s].f[f].c, p[2]) : -1; if (c < 0) { return true; }
  $('c').selectedIndex = c + 1; onC();
  e = p[3] ? findK(TREE[s].f[f].c[c].e, p[3]) : -1; if (e < 0) { return true; }
  $('e').selectedIndex = e + 1; onE();
  return true;
}
if (!fromHash() && TREE.length == 1) { $('s').selectedIndex = 1; onS(); }
