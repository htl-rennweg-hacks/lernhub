import sys, json, re, ast, operator, random, math, shutil, datetime, html, textwrap, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX, OUT, SITE = ROOT / "exercises", ROOT / "_site", ROOT / "site"
SCHOOLS = {"htl-rennweg": "HTL Rennweg"}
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


def esc(s):
    return html.escape(s).replace("\n", "<br>")


def js(o):
    return json.dumps(o, ensure_ascii=True, separators=(",", ":"))


def pdf(lines):
    def e(s):
        return re.sub(r"[\x00-\x1f]", " ", s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    pages = [lines[i:i + 50] for i in range(0, len(lines), 50)] or [[]]
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join("%d 0 R" % (4 + 2 * i) for i in range(len(pages))), len(pages))).encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    for i, p in enumerate(pages):
        b = ("BT /F1 11 Tf 14 TL 50 800 Td\n" + "".join("(%s) Tj T*\n" % e(l) for l in p) + "ET").encode("cp1252", "replace")
        objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % (5 + 2 * i)).encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(b) + b + b"\nendstream")
    out, offs = b"%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, x)


def wrap(s, ind=""):
    return textwrap.wrap(s, 90, subsequent_indent=ind) or [""]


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
            ql, al = [hd + " - Aufgaben", "Stand: " + today, ""], [hd + " - Loesungen", "Stand: " + today, ""]
            for name, fx, po, k in pools:
                sel = [po[(s_ * k + j) % len(po)] for j in range(min(k, len(po)))] if po else []
                ql += ["== " + name + " =="]; al += ["== " + name + " =="]
                for i, t in enumerate((fx if s_ == 0 else []) + sel, 1):
                    ql += wrap("%d) %s" % (i, t["q"]), "    ") + [""]
                    al += wrap("%d) %s" % (i, t["a"]), "    ") + [""]
            fn = "%s-blatt%02d" % (eid, s_ + 1)
            (OUT / "pdf" / (fn + "-aufgaben.pdf")).write_bytes(pdf(ql))
            (OUT / "pdf" / (fn + "-loesungen.pdf")).write_bytes(pdf(al))
            sh.append(["pdf/%s-aufgaben.pdf" % fn, "pdf/%s-loesungen.pdf" % fn])
        o = {"t": esc(d["title"]), "sh": sh, "tp": topics}
        (OUT / "e" / (eid + ".js")).write_text("LH.exam(%s);" % js(o), encoding="utf-8")
        s = tree.setdefault(sc, {}).setdefault(fa, {}).setdefault(kl, [])
        s.append({"id": eid, "n": pretty(st)})
    T = [{"n": SCHOOLS.get(sc, pretty(sc).title()),
          "f": [{"n": pretty(fa).title(), "c": [{"n": kl, "e": tree[sc][fa][kl]} for kl in sorted(tree[sc][fa])]} for fa in sorted(tree[sc])]}
         for sc in sorted(tree)]
    (OUT / "tree.js").write_text("var TREE=%s;var TREE_DATE=%s;" % (js(T), js(today)), encoding="utf-8")
    print("OK:", len(items), "Pruefungen")


if __name__ == "__main__":
    main()
