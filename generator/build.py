import sys, json, re, ast, operator, random, math, shutil, datetime, html, textwrap, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX, OUT, SITE = ROOT / "exercises", ROOT / "_site", ROOT / "site"
SCHOOLS = {"htl-rennweg": "HTL Rennweg"}
SRC_URL = "http://lernhub.htlrennweg.danltech.xyz/"
SEG = re.compile(r"^[A-Za-z0-9_-]+$")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
CMP = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
       ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
FN = {"abs": abs, "min": min, "max": max, "gcd": math.gcd}


def ev(n, env):
    """Sicherer Ausdrucks-Auswerter (kein eval)."""
    if isinstance(n, ast.Expression):
        return ev(n.body, env)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
        return n.value
    if isinstance(n, ast.Name) and n.id in env:
        return env[n.id]
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        return OPS[type(n.op)](ev(n.left, env), ev(n.right, env))
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
        b, e = ev(n.left, env), ev(n.right, env)
        if abs(e) > 6:
            raise ValueError("Exponent")
        return b ** e
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        v = ev(n.operand, env)
        return -v if isinstance(n.op, ast.USub) else v
    if isinstance(n, ast.Compare):
        l = ev(n.left, env)
        for op, c in zip(n.ops, n.comparators):
            r = ev(c, env)
            if type(op) not in CMP or not CMP[type(op)](l, r):
                return False
            l = r
        return True
    if isinstance(n, ast.BoolOp):
        vals = [ev(v, env) for v in n.values]
        return all(vals) if isinstance(n.op, ast.And) else any(vals)
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FN and not n.keywords:
        return FN[n.func.id](*[ev(a, env) for a in n.args])
    raise ValueError("nicht erlaubt")


def fmt(v):
    if isinstance(v, float):
        v = int(v) if v == int(v) else round(v, 4)
    return str(v).replace(".", ",")


def fill(s, env):
    def r(m):
        v = env[m.group(1)]
        if m.group(2):
            return ("- " + fmt(-v)) if v < 0 else ("+ " + fmt(v))
        return fmt(v)
    return re.sub(r"\{(\w+)(:s)?\}", r, s)


def gen(t, rng, n):
    out, seen, tries = [], set(), 0
    while len(out) < n and tries < n * 30:
        tries += 1
        try:
            env = {k: rng.randint(lo, hi) for k, (lo, hi) in t.get("vars", {}).items()}
            for k, e in t.get("derive", {}).items():
                env[k] = ev(ast.parse(e, mode="eval"), env)
            if not all(ev(ast.parse(w, mode="eval"), env) for w in t.get("where", [])):
                continue
            q, a = fill(t["q"], env), fill(t["a"], env)
            parse(q, 0, ""); parse(a, 0, "")
        except (ZeroDivisionError, ValueError, KeyError, SyntaxError, OverflowError, TypeError):
            continue
        if q not in seen:
            seen.add(q)
            out.append({"q": q, "a": a})
    return out


def check_exam(d):
    e = []
    if not isinstance(d, dict) or not isinstance(d.get("title"), str) or not isinstance(d.get("topics"), list) or not d["topics"]:
        return ["title (Text) und topics (Liste) fehlen"]
    if "sheets" in d and not (type(d["sheets"]) is int and 1 <= d["sheets"] <= 20):
        e.append("sheets muss eine ganze Zahl von 1 bis 20 sein")
    if d.get("type") not in (None, "math", "text"):
        e.append('type muss "math" oder "text" sein')
    for i, tp in enumerate(d["topics"]):
        p = "topics[%d]" % i
        if not isinstance(tp, dict) or not isinstance(tp.get("name"), str):
            e.append(p + ": name fehlt"); continue
        tasks, tpls = tp.get("tasks", []), tp.get("templates", [])
        if not tasks and not tpls:
            e.append(p + ": tasks oder templates noetig")
        if d.get("type") == "math" and not tpls:
            e.append(p + ": Mathe-Thema braucht Zufalls-templates (keine reinen Fixaufgaben)")
        if d.get("type") == "math" and len(tasks) > 2:
            e.append(p + ": Mathe: max. 2 feste Beispielaufgaben, Rest muss per template zufaellig sein")
        for j, t in enumerate(tasks):
            if not (isinstance(t, dict) and isinstance(t.get("q"), str) and isinstance(t.get("a"), str)):
                e.append("%s.tasks[%d]: q und a (Text) noetig" % (p, j))
            else:
                try:
                    parse(t["q"], 0, ""); parse(t["a"], 0, "")
                except ValueError as ex:
                    e.append("%s.tasks[%d]: frac(...;...) falsch (%s)" % (p, j, ex))
        for j, t in enumerate(tpls):
            q = "%s.templates[%d]" % (p, j)
            try:
                if not (isinstance(t["q"], str) and isinstance(t["a"], str)):
                    raise ValueError("q/a")
                for k, v in t.get("vars", {}).items():
                    if not (isinstance(v, list) and len(v) == 2 and all(type(x) is int for x in v) and v[0] <= v[1]):
                        raise ValueError("vars %s: [min,max] ganze Zahlen" % k)
                for x in list(t.get("derive", {}).values()) + t.get("where", []):
                    ast.parse(x, mode="eval")
                if not t.get("vars"):
                    raise ValueError("vars fehlt - ohne Zufallsvariablen kein Zufall")
                if len(gen(t, random.Random(1), 10)) < 5:
                    raise ValueError("zu wenig Zufall: muss mind. 5 verschiedene Aufgaben ergeben (vars/derive/where pruefen)")
                if "{" not in t["q"] or "{" not in t["a"]:
                    raise ValueError("q und a muessen Platzhalter {..} enthalten")
            except Exception as ex:
                e.append("%s: %s" % (q, ex))
    return e


def load():
    errs, items = [], []
    for f in sorted(EX.rglob("*")):
        rel = f.relative_to(EX).parts
        if f.is_dir() or (len(rel) == 1 and f.name in (".gitkeep", "README.md", "LICENSE.md", "LICENSE.txt")):
            continue
        if len(rel) != 4 or not f.name.endswith(".json") or not all(SEG.match(x.replace(".json", "")) for x in rel):
            errs.append("%s: Pfad muss schule/fach/klasse/pruefung.json sein (nur A-Z a-z 0-9 _ -)" % "/".join(rel)); continue
        if f.stat().st_size > 300000:
            errs.append("%s: Datei zu gross" % "/".join(rel)); continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception as ex:
            errs.append("%s: kein gueltiges JSON (%s)" % ("/".join(rel), ex)); continue
        errs += ["%s: %s" % ("/".join(rel), x) for x in check_exam(d)]
        items.append((rel[0], rel[1], rel[2], rel[3][:-5], d))
    return errs, items


def validate_all():
    return load()[0]


def parse(s, i, stop):
    """Text mit frac(Zaehler;Nenner) -> Knoten (str oder ("f", zaehler, nenner))."""
    nodes, buf, depth = [], "", 0
    while i < len(s):
        if s.startswith("frac(", i):
            if buf:
                nodes.append(buf); buf = ""
            n, i = parse(s, i + 5, ";")
            d, i = parse(s, i + 1, ")")
            nodes.append(("f", n, d)); i += 1
            continue
        c = s[i]
        if stop and depth == 0 and c == stop:
            break
        if c == "(":
            depth += 1
        elif c == ")":
            if depth == 0 and stop:
                raise ValueError("Klammer")
            depth = max(depth - 1, 0)
        buf += c; i += 1
    else:
        if stop:
            raise ValueError("frac nicht geschlossen")
    if buf:
        nodes.append(buf)
    return nodes, i


def esc(s):
    def r(nodes):
        o = ""
        for n in nodes:
            o += html.escape(n).replace("\n", "<br>") if isinstance(n, str) else \
                '<span class="fr"><span class="nu">%s</span><span class="de">%s</span></span>' % (r(n[1]), r(n[2]))
        return o
    try:
        return r(parse(s, 0, "")[0])
    except ValueError:
        return html.escape(s)


def js(o):
    return json.dumps(o, ensure_ascii=True, separators=(",", ":"))


_W = [278,278,355,556,556,889,667,191,333,333,389,584,278,333,278,278] + [556]*10 + [278,278,584,584,584,556,1015] + \
     [667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611] + \
     [278,278,278,469,556,333] + [556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500] + \
     [334,260,334,584]
WID = dict(zip([chr(c) for c in range(32, 127)], _W))
NOOP = lambda x, y: ""


def tw(s, sz, font="F1"):
    return sum(WID.get(c, 556) for c in s) * sz / 1000.0 * (1.07 if font == "F2" else 1)


def text_box(s, font, sz):
    s = re.sub(r"[\x00-\x1f]", " ", s.encode("cp1252", "replace").decode("cp1252"))
    ps = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return (tw(s, sz, font), 0.72 * sz, 0.21 * sz,
            lambda x, y: "BT /%s %.1f Tf %.2f %.2f Td (%s) Tj ET\n" % (font, sz, x, y, ps))


def hbox(boxes):
    def fn(x, y):
        o = ""
        for bx in boxes:
            o += bx[3](x, y); x += bx[0]
        return o
    return (sum(bx[0] for bx in boxes), max([bx[1] for bx in boxes] + [0]), max([bx[2] for bx in boxes] + [0]), fn)


def row(ws, sz):
    boxes = []
    for i, (sb, w) in enumerate(ws):
        if i and sb:
            boxes.append((tw(" ", sz), 0, 0, NOOP))
        boxes += w
    return hbox(boxes)


def frac_box(n, font, sz):
    z = max(sz * 0.85, 6)
    nu, de = row(words(n[1], font, z), z), row(words(n[2], font, z), z)
    w, axis, gap = max(nu[0], de[0]) + 4, 0.28 * sz, 0.18 * sz

    def fn(x, y):
        return (nu[3](x + (w - nu[0]) / 2, y + axis + gap + nu[2]) + de[3](x + (w - de[0]) / 2, y + axis - gap - de[1]) +
                "0.6 w %.2f %.2f m %.2f %.2f l S\n" % (x + 1, y + axis, x + w - 1, y + axis))
    return (w, axis + gap + nu[1] + nu[2], max(de[1] + de[2] + gap - axis, 0), fn)


def words(nodes, font, sz):
    out, cur, pend, sb = [], [], False, False
    for n in nodes:
        if isinstance(n, str):
            for part in re.split(r"(\s+)", n):
                if not part:
                    continue
                if part.isspace():
                    if cur:
                        out.append((sb, cur)); cur = []
                    pend = True
                else:
                    if not cur:
                        sb, pend = pend, False
                    cur.append(text_box(part, font, sz))
        else:
            if not cur:
                sb, pend = pend, False
            cur.append(frac_box(n, font, sz))
    if cur:
        out.append((sb, cur))
    return out


def pdf(paras):
    """paras: Liste von (art, text), art = h1/h2/p. Eigenes Layout inkl. Bruchstrichen."""
    pages, y = [[]], 800
    for kind, text in paras:
        font, sz, gap = {"h1": ("F2", 15, 8), "h2": ("F2", 12, 4), "p": ("F1", 11, 5)}[kind]
        lines, cur, x = [], [], 0
        for sb, bx in words(parse(text, 0, "")[0], font, sz):
            wb = sum(q[0] for q in bx)
            s = tw(" ", sz) if (cur and sb) else 0
            if cur and x + s + wb > 495 - (18 if lines else 0):
                lines.append(cur); cur, x, s = [], 0, 0
            if s:
                cur.append((s, 0, 0, NOOP)); x += s
            cur += bx; x += wb
        if cur:
            lines.append(cur)
        for li, ln in enumerate(lines):
            hb = hbox(ln)
            asc, desc = max(hb[1], 0.72 * sz), max(hb[2], 0.21 * sz)
            if y - asc - desc < 50:
                pages.append([]); y = 800
            pages[-1].append(hb[3](50 + (18 if li and kind == "p" else 0), y - asc))
            y -= asc + desc + 2
        y -= gap
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join("%d 0 R" % (5 + 2 * i) for i in range(len(pages))), len(pages))).encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    for i, p in enumerate(pages):
        wt = "lernhub.htlrennweg.danltech.xyz"
        wb = text_box(wt, "F2", 30)
        k = 0.7071 * wb[0] / 2
        wm = "0.9 g\nq 0.7071 0.7071 -0.7071 0.7071 %.2f %.2f cm\n" % (297.5 - k, 421 - k) + wb[3](0, 0) + "Q\n0 g\n"
        ft = text_box("Quelle: " + SRC_URL + "  |  \u00a9 Lernhub-Mitwirkende, CC BY-SA 4.0", "F1", 8)
        pn = text_box("Seite %d/%d" % (i + 1, len(pages)), "F1", 8)
        fo = "0.35 g\n" + ft[3](50, 28) + pn[3](545 - pn[0], 28) + "0 g\n"
        c = (wm + "".join(p) + fo).encode("cp1252", "replace")
        an = "/Annots [<< /Type /Annot /Subtype /Link /Rect [50 24 %.1f 38] /Border [0 0 0] /A << /S /URI /URI (%s) >> >>]" % (50 + ft[0], SRC_URL)
        objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] %s /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>" % (an, 6 + 2 * i)).encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(c) + c + b"\nendstream")
    out, offs = b"%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, x)


def pretty(s):
    return s.replace("-", " ").replace("_", " ")


def main():
    errs, items = load()
    if errs:
        print("FEHLER:\n" + "\n".join(errs)); sys.exit(1)
    today = datetime.date.today().isoformat()
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SITE, OUT)
    (OUT / "e").mkdir(); (OUT / "pdf").mkdir()
    tree = {}
    for sc, fa, kl, st, d in items:
        eid = "%s__%s__%s__%s" % (sc, fa, kl, st)
        rng = random.Random(today + eid)
        has_t = any(tp.get("templates") for tp in d["topics"])
        S = int(d.get("sheets", 10)) if has_t else 1
        topics, pools = [], []
        for tp in d["topics"]:
            fx = tp.get("tasks", [])
            po = []
            for t in tp.get("templates", []):
                po += gen(t, rng, min(int(t.get("count", 30)), 100))
            rng.shuffle(po)
            k = int(tp.get("show", 5))
            topics.append({"n": esc(tp["name"]), "th": esc(tp.get("theory", "")),
                           "fx": [{"q": esc(t["q"]), "a": esc(t["a"])} for t in fx],
                           "po": [{"q": esc(t["q"]), "a": esc(t["a"])} for t in po], "k": k})
            pools.append((tp["name"], fx, po, k))
        sh = []
        for s_ in range(S):
            hd = "%s - Uebungsblatt %d von %d" % (d["title"], s_ + 1, S)
            ql, al = [("h1", hd + " - Aufgaben"), ("p", "Stand: " + today)], [("h1", hd + " - Loesungen"), ("p", "Stand: " + today)]
            for name, fx, po, k in pools:
                sel = [po[(s_ * k + j) % len(po)] for j in range(min(k, len(po)))] if po else []
                ql.append(("h2", name)); al.append(("h2", name))
                for i, t in enumerate((fx if s_ == 0 else []) + sel, 1):
                    ql.append(("p", "%d) %s" % (i, t["q"])))
                    al.append(("p", "%d) %s" % (i, t["a"])))
            fn = "%s-blatt%02d" % (eid, s_ + 1)
            (OUT / "pdf" / (fn + "-aufgaben.pdf")).write_bytes(pdf(ql))
            (OUT / "pdf" / (fn + "-loesungen.pdf")).write_bytes(pdf(al))
            sh.append(["pdf/%s-aufgaben.pdf" % fn, "pdf/%s-loesungen.pdf" % fn])
        o = {"t": esc(d["title"]), "sh": sh, "tp": topics}
        (OUT / "e" / (eid + ".js")).write_text("LH.exam(%s);" % js(o), encoding="utf-8")
        s = tree.setdefault(sc, {}).setdefault(fa, {}).setdefault(kl, [])
        s.append({"id": eid, "n": pretty(st), "k": st})
    T = [{"k": sc, "n": SCHOOLS.get(sc, pretty(sc).title()),
          "f": [{"k": fa, "n": pretty(fa).title(), "c": [{"k": kl, "n": kl, "e": tree[sc][fa][kl]} for kl in sorted(tree[sc][fa])]} for fa in sorted(tree[sc])]}
         for sc in sorted(tree)]
    (OUT / "tree.js").write_text("var TREE=%s;var TREE_DATE=%s;" % (js(T), js(today)), encoding="utf-8")
    print("OK:", len(items), "Pruefungen")


if __name__ == "__main__":
    main()
