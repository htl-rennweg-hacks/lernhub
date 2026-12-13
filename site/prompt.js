function $(i) { return document.getElementById(i); }
function slug(s, keep) {
  s = s.replace(/\u00e4/g, 'ae').replace(/\u00f6/g, 'oe').replace(/\u00fc/g, 'ue').replace(/\u00c4/g, 'Ae').replace(/\u00d6/g, 'Oe').replace(/\u00dc/g, 'Ue').replace(/\u00df/g, 'ss');
  s = s.replace(/\s+/g, '-').replace(/[^A-Za-z0-9_-]/g, '');
  return keep ? s : s.toLowerCase();
}
function mk() {
  var sc = slug($('sc').value), fa = slug($('fa').value), kl = slug($('kl').value, 1), pr = slug($('pr').value);
  var math = $('ty').value == 'math';
  var stoff = $('st').value.replace(/^\s+|\s+$/g, '');
  var path = 'exercises/' + sc + '/' + fa + '/' + kl + '/' + pr + '.json';
  var p = [
    'Erstelle Lern- und \u00dcbungsmaterial f\u00fcr eine \u00f6sterreichische Schule.',
    'Schule: ' + $('sc').value + ' | Fach: ' + $('fa').value + ' | Klasse: ' + $('kl').value + ' | Pr\u00fcfung/Test: ' + $('pr').value,
    '',
    stoff ? 'STOFF:\n' + stoff : 'STOFF: Verwende den Stoff laut Anhang (hochgeladene Datei/Fotos).',
    '',
    'Gib AUSSCHLIESSLICH eine einzige g\u00fcltige JSON-Datei in einem Codeblock aus (kein Text davor/danach). Format:',
    '{',
    '  "type": "' + (math ? 'math' : 'text') + '",',
    '  "title": "Titel der Pr\u00fcfung",',
    '  "topics": [',
    '    {',
    '      "name": "Thema",',
    '      "theory": "Kurze Zusammenfassung / Merkh\u00e4ndchen (optional)",',
    '      "tasks": [ {"q": "Aufgabe", "a": "L\u00f6sung mit Rechenweg kurz"} ],',
    '      "templates": [',
    '        {"q": "L\u00f6se: {a}x {b:s} = {c}", "a": "x = {x}",',
    '         "vars": {"a": [2,9], "b": [-20,20], "x": [-10,10]},',
    '         "derive": {"c": "a*x+b"}, "where": ["b!=0"], "count": 30}',
    '      ],',
    '      "show": 5',
    '    }',
    '  ]',
    '}',
    '',
    'URHEBERRECHT: Erstelle ausschlie\u00dflich eigene, neue Aufgaben. Kopiere oder paraphrasiere keine Texte, Aufgaben oder L\u00f6sungen aus Schulb\u00fcchern, Arbeitsbl\u00e4ttern oder echten Schularbeiten. Der Stoff ist nur Themenvorgabe. Die Ausgabe steht unter CC BY-SA 4.0.',
    '',
    'Regeln:',
    '- Jedes Thema braucht "tasks" (feste Aufgaben) und/oder "templates" (Zufallsvorlagen); alle Themen des Stoffs abdecken.',
    '- Templates NUR bei rechnerischen F\u00e4chern: vars = zuf\u00e4llige ganze Zahlen [min,max]; derive = berechnete Werte (erlaubt: + - * / // % ** abs min max gcd); where = Bedingungen, die erf\u00fcllt sein m\u00fcssen (z.B. "a!=0"). Platzhalter {name}, {name:s} gibt Vorzeichen mit Leerzeichen aus (z.B. "+ 3" / "- 3"). L\u00f6sung muss mit derive aus den vars exakt berechenbar sein.',
    '- Nicht-rechnerische F\u00e4cher: nur "tasks" (Fragen + Musterantworten), \u00fcberall sinnvolle Selbstkontrolle.',
    '- Formeln nur in ASCII: x^2, sqrt(x), *, keine Sonderzeichen wie Wurzel- oder Bruchsymbole. BR\u00dcCHE immer mit frac(Z\u00e4hler;Nenner) schreiben, Doppelbr\u00fcche verschachtelt: frac(frac(1;2);frac(3;4)). Auch in Vorlagen: frac({a};{b}); gek\u00fcrzte Werte per derive mit gcd: "g": "gcd(n,m)", "nn": "n//g", "mm": "m//g". Nie 1/2 f\u00fcr Br\u00fcche schreiben. Umlaute sind ok.',
    '- Mindestens 3 feste Aufgaben pro Thema, je 1 Template pro rechenbarem Aufgabentyp, steigende Schwierigkeit.',
    '',
    'Der Dateiname/Pfad im Repo wird: ' + path
  ];
  if (math) {
    p.push('',
      'ZUFALL-PFLICHT (rechnerisches Fach):',
      '- Rechenaufgaben d\u00fcrfen NICHT als feste Zahlenaufgaben geliefert werden. JEDES Thema braucht mindestens 2 "templates" mit Zufallszahlen (vars); der Generator erzeugt daraus jede Nacht neue Aufgaben samt L\u00f6sung.',
      '- Feste "tasks" nur als h\u00f6chstens 2 Beispiele pro Thema.',
      '- Jede Vorlage muss mindestens 5 verschiedene Aufgaben ergeben, sonst wird der Upload abgelehnt.',
      '- Die L\u00f6sung "a" besteht nur aus Platzhaltern, die per vars/derive berechnet werden. Nichts von Hand ausrechnen.',
      '- Trick f\u00fcr glatte Ergebnisse: L\u00f6sung als Zufallsvariable w\u00e4hlen und die Angabe r\u00fcckw\u00e4rts per derive berechnen (x zuf\u00e4llig, c = a*x+b).',
      '- Pro Thema mehrere Aufgabentypen (leicht/mittel/schwer), jeweils eigene Vorlage.');
  }
  $('out').value = p.join('\n');
  $('pf').innerHTML = path;
}
$('ty').onchange = mk;
mk();
