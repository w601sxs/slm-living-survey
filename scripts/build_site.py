#!/usr/bin/env python3
"""Build the survey website (GitHub Pages) from the same data that draws the PDF figures.

Usage: python3 scripts/build_site.py [outdir]      (default: _site)

Inputs, all already in the repository:
  latex/edition.tex                          edition number and season
  latex/figdata/timeline_*.dat               releases (Figs. timeline)
  latex/tab_arch2026.tex, typesofslms.tex    architecture tables
  scripts/punch_index.py (ROWS, EST)         effective-size claims
  papers/sweeps/*/lineage_recipes.json       recipes and distillation edges
  scripts/lineage_recipes.py (T, S)          teacher/student grouping of the tree
  papers/atlas_refs.json, latex/bib.tex, latex/refs_*.tex, papers/sweeps/*/sweep_*.json   references
  latex/main_paper.aux (optional)            resolves \\ref numbers in the Markdown text

"New in" tags: an item is tagged with the first edition tag (vYYYY.Q) whose sources contain it, or with the
current edition if no tag contains it yet. Items carried over from the 2026 edition are tagged "2026".
Everything is written as static HTML (tables are complete without JavaScript), plus Markdown, JSON and CSV
for agents (llms.txt, llms-full.txt)."""
import ast, csv, glob, html, io, json, os, re, shutil, subprocess, sys
from datetime import date

R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
L = os.path.join(R, "latex")
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, "_site"))
REPO = "w601sxs/slm-living-survey"
SITE = "https://w601sxs.github.io/slm-living-survey/"
GH = f"https://github.com/{REPO}"
ISSUE = f"{GH}/issues/new?template=paper-suggestion.yml"
VIDEO = "https://www.youtube.com/watch?v=p1a-_ZxrfFs"  # 2026.4 launch video
E = lambda s: html.escape(str(s), quote=True)


def read(p):
    return open(os.path.join(R, p), encoding="utf-8").read()


# ---------------------------------------------------------------- edition and tag history
ed_tex = read("latex/edition.tex")
EDITION = re.search(r"\\EditionNumber\}\{([^}]*)\}", ed_tex).group(1)
SEASON = re.search(r"\\EditionSeason\}\{([^}]*)\}", ed_tex).group(1)
ARXIV_V = re.search(r"\\ArxivVersion\}\{([^}]*)\}", ed_tex).group(1)
PDF = f"{GH}/releases/download/v{EDITION}/slm-living-survey-v{EDITION}.pdf"


def git(*a):
    try:
        return subprocess.run(["git", "-C", R, *a], capture_output=True, text=True, check=True).stdout
    except Exception:
        return ""


TAGS = sorted((t for t in git("tag", "-l", "v20*").split() if re.fullmatch(r"v\d{4}\.[1-4]", t)),
              key=lambda t: tuple(map(int, t[1:].split("."))))


def at_tag(tag, pattern):
    """Concatenated text of the files matching a glob pattern at a tag."""
    names = [n for n in git("ls-tree", "-r", "--name-only", tag).split() if glob.fnmatch.fnmatch(n, pattern)]
    return "\n".join(git("show", f"{tag}:{n}") for n in names)


def first_edition(ident, pattern, contains, legacy=False):
    if legacy:
        return "2026"
    for t in TAGS:
        if contains(at_tag(t, pattern), ident):
            return t[1:]
    return EDITION


_tag_cache = {}


def edition_of(ident, pattern, contains, legacy=False):
    key = (ident, pattern)
    if key not in _tag_cache:
        _tag_cache[key] = first_edition(ident, pattern, contains, legacy)
    return _tag_cache[key]


def in_text(text, ident):
    return ident in text


# ---------------------------------------------------------------- releases (timeline figures)
ARCH = {1: "Dense", 2: "Hybrid", 3: "Small-active MoE", 4: "Diffusion"}


def lanes(fig):
    m = re.search(r"yticklabels=\{([^}]*)\}", read(f"latex/{fig}"))
    return [x.strip() for x in m.group(1).split(",")]


def releases():
    out = []
    ln = lanes("fig_timeline2024.tex")
    for line in read("latex/figdata/timeline_2023_2024.dat").splitlines():
        if line.startswith("#") or line.startswith("x ") or not line.strip():
            continue
        p = line.split(None, 3)
        x, lane, label = int(p[0]), int(p[1]), p[3].strip().strip("{}")
        y, mo = 2023 + x // 12, x % 12 + 1
        out.append({"model": label, "developer": ln[lane], "date": f"{y}-{mo:02d}", "arch": "Dense", "new_in": "2026"})
    ln = lanes("fig_timeline.tex")
    for line in read("latex/figdata/timeline_2025_2026.dat").splitlines():
        if line.startswith("#") or line.startswith("x ") or not line.strip():
            continue
        m = re.match(r"(\d+)\s+(\d+)\s+(\d+)\s+(\{[^}]*\}|\S+)\s+\{(.*)\}\s*$", line)
        x, lane, arch, label = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(5)
        y, mo = 2025 + x // 12, x % 12 + 1
        dev = ln[lane]
        out.append({"model": label, "developer": "Various" if dev == "Diffusion LMs" else dev, "date": f"{y}-{mo:02d}",
                    "arch": ARCH[arch],
                    "new_in": edition_of("{" + label + "}", "latex/figdata/timeline_2025_2026.dat", in_text)})
    return sorted(out, key=lambda r: r["date"])


# ---------------------------------------------------------------- architecture tables
def tab_rows(tex):
    body = tex[tex.index("\\midrule") + 8: tex.index("\\bottomrule")]
    rows = []
    for line in body.split("\\\\"):
        line = line.strip()
        if not line or "&" not in line:
            continue
        rows.append([c.strip() for c in line.split("&")])
    return rows


COLS_ARCH = ["dim", "layers", "head_dim", "ffn", "heads", "kv_heads", "window", "context", "vocab"]


def architectures():
    out = []
    t = read("latex/tab_arch2026.tex")
    for r in tab_rows(t):
        d = dict(zip(["model"] + COLS_ARCH + ["layer_mix"], [latex_plain(c) for c in r]))
        d["source_table"] = "2025-2026"
        d["new_in"] = edition_of(r[0] + " &", "latex/tab_arch2026.tex", in_text)
        out.append(d)
    ts = read("latex/typesofslms.tex")
    a = ts.index("\\label{tab:2}")
    t1 = ts[a: ts.index("\\end{tabular}", a)]
    for r in tab_rows(t1):
        d = dict(zip(["model"] + COLS_ARCH, [latex_plain(c) for c in r]))
        d["layer_mix"] = "uniform attention"
        d["source_table"] = "2026 edition (corrected in 2026.4)"
        d["new_in"] = "2026"
        out.append(d)
    return out


# ---------------------------------------------------------------- effective-size claims (Punch Index)
def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


CLAIM_ALIAS = {"Tiny Llama": "TinyLlama", "Mistral": "Mistral 7B", "Code Llama": "Code Llama 7B", "Palm 3.8": "PaLM 2 (3.8B)",
               "Palm 7": "PaLM 2 (7B)", "Qwen3-4B-Thinking-2507": "Qwen3-4B-Thinking", "DeepSeek-R1-0528-Qwen3-8B": "R1-0528-Qwen3-8B",
               "GLM-4.1V-9B-Thinking": "GLM-4.1V-9B", "1B policy + TTS": "1B + TTS"}


def claim_text():
    """Claim sentence, eval datasets and survey citation key for each model, from Tables tab:model-specs and tab:model-specs-2026."""
    out = {}
    for f, lab in (("latex/main_paper.tex", "tab:model-specs"), ("latex/tab_effsize_2026.tex", "tab:model-specs-2026")):
        src = read(f)
        i = src.index("\\label{" + lab + "}")
        a = src.rfind("\\begin{table", 0, i); b = src.index("\\end{table", i)
        body = src[a:b]
        body = body[body.index("\\midrule") + 8:] if "\\midrule" in body else body.split("\\hline", 2)[2]
        for row in re.split(r"\\\\\s*(?:\\hline)?", body):
            cells = [c.strip() for c in row.split("&")]
            if len(cells) < 5:
                continue
            raw = cells[0]
            key = (re.findall(r"\\cite\{([^}]*)\}", raw) or re.findall(r"\\cite\{([^}]*)\}", cells[2]) or [""])[0]
            name = re.sub(r"\\(cite|footnote)\{[^}]*\}", "", raw).strip()
            name = CLAIM_ALIAS.get(name, name)
            out[name] = {"claim": latex_plain(re.sub(r"\s*\\cite\{[^}]*\}", "", cells[2])), "eval_datasets": latex_plain(cells[4]), "cite": key}
    return out


def claims():
    src = read("scripts/punch_index.py")
    rows = re.search(r'ROWS = """(.*?)"""', src, re.S).group(1)
    est = ast.literal_eval(re.search(r"EST = (\{.*?\})", src, re.S).group(1))
    REF = {1: "dense reference", 2: "MoE reference (total params)", 3: "with test-time scaling"}
    prov = {p["model"]: p for p in json.load(open(os.path.join(R, "scripts", "punch_sources.json")))}
    txt = claim_text()
    out = []
    for line in rows.strip().splitlines():
        m, d, s, e, ed, ref = line.split("|")
        s, e = float(s), float(e)
        p, t = prov.get(m, {}), txt.get(m, {})
        out.append({"model": m, "slug": slugify(m), "date": d, "size_b": s, "equivalent_b": e, "punch": round(e / s, 2),
                    "reference": REF[int(ref)], "reference_size_estimated": m in est,
                    "new_in": "2026" if ed == "1" else edition_of(line.split("|")[0] + "|", "scripts/punch_index.py", in_text),
                    "claim": t.get("claim", ""), "eval_datasets": t.get("eval_datasets", ""), "survey_ref": t.get("cite", ""),
                    "paper": p.get("paper"), "model_card": p.get("model_card"), "reference_model": p.get("reference"),
                    "evidence": p.get("evidence", []), "benchmarks": p.get("benchmarks", []), "note": p.get("note", ""),
                    "source_support": p.get("support", ""), "correction": p.get("correction", "")})
    return sorted(out, key=lambda r: r["date"])


# ---------------------------------------------------------------- recipes and lineage
LR = sorted(glob.glob(os.path.join(R, "papers/sweeps/*/lineage_recipes.json")))[-1]
LRD = json.load(open(LR))
RECIPE_COLS = [("kd", "Distillation from a larger teacher"), ("synthetic", "Synthetic data"), ("rl", "RL beyond DPO"),
               ("long_cot_sft", "Long-CoT SFT"), ("hybrid_ssm", "Hybrid or SSM layers"), ("moe", "MoE"),
               ("pruning", "Pruning"), ("quantized_release", "Official quantized release"),
               ("data_curation", "Explicit data curation"), ("open_data", "Fully open data")]


def recipes():
    out = []
    for r in sorted(LRD["recipes"], key=lambda r: r["date"]):
        out.append({"family": r["family"], "date": r["date"], "params": r["params"], "cells": r["cells"],
                    "sources": r.get("sources", {}),
                    "new_in": edition_of('"family": "' + r["family"] + '"', "papers/sweeps/*/lineage_recipes.json", in_text)})
    return out


def lineage():
    src = read("scripts/lineage_recipes.py")
    tree = ast.parse(src)
    vals = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("T", "S"):
            vals[node.targets[0].id] = ast.literal_eval(node.value)
    T, S = vals["T"], vals["S"]
    METH = {"s": "traces or synthetic data", "k": "logit distillation", "p": "pruning + distillation"}
    teachers = [{"id": k, "label": latex_plain(v[0]), "open_weights": bool(v[1])} for k, v in T.items()]
    students = []
    for lab, d, es in S:
        students.append({"label": latex_plain(lab), "date": d,
                         "teachers": [{"id": t, "method": METH[m]} for t, m in es],
                         "new_in": "2026" if d < "2025" else edition_of('("' + lab + '"', "scripts/lineage_recipes.py", in_text)})
    edges = [{k: e.get(k) for k in ("teacher", "student", "student_params_b", "date", "method", "source_url", "evidence")}
             for e in LRD["edges"]]
    return {"teachers": teachers, "students": students, "edges": edges}


# ---------------------------------------------------------------- references
def latex_plain(s):
    """LaTeX fragment -> plain text."""
    s = s or ""
    s = re.sub(r"(?<!\\)%.*", "", s)
    rep = [("\\&", "&"), ("\\%", "%"), ("\\$", "$"), ("\\_", "_"), ("\\#", "#"), ("~", " "), ("``", '"'), ("''", '"'),
           ("---", "-"), ("--", "–"), ("\\textperiodcentered", "·"), ("\\times", "×"), ("\\le", "≤"), ("\\ge", "≥"),
           ("\\ ", " "), ("\\,", " "), ('\\"o', "ö"), ('"o', "ö"), ('\\"u', "ü"), ('\\"a', "ä"), ("\\'e", "é"), ("\\`e", "è"),
           ("\\'a", "á"), ("\\'o", "ó"), ("\\'i", "í"), ("\\c{c}", "ç"), ("\\ss", "ß")]
    for a, b in rep:
        s = s.replace(a, b)
    s = re.sub(r"\$([^$]*)\$", lambda m: m.group(1).replace("\\", ""), s)
    for _ in range(3):
        s = re.sub(r"\\(?:textbf|textit|emph|texttt|textsc|mbox|text|url|sc|em|bf|it)\s*\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\{\\(?:sc|em|bf|it|tt)\s+([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\[a-zA-Z]+\*?", "", s)
    s = s.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", s).strip()


def references():
    meta = json.load(open(os.path.join(R, "papers/atlas_refs.json")))
    bib = read("latex/bib.tex") + "\n" + "\n".join(open(f).read() for f in sorted(glob.glob(os.path.join(L, "refs_*.tex"))))
    items = {}
    for m in re.finditer(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}(.*?)(?=\\bibitem|\\end\{thebibliography\}|\Z)", bib, re.S):
        key, body = m.group(1), re.sub(r"(?<!\\)%.*", "", m.group(2))
        parts = [p.strip() for p in body.split("\\newblock")]
        items[key] = {"authors": latex_plain(parts[0]), "title": latex_plain(parts[1]) if len(parts) > 1 else "",
                      "venue": latex_plain(" ".join(parts[2:])) if len(parts) > 2 else "", "raw": body}
    urls = {}
    for f in glob.glob(os.path.join(R, "papers/sweeps/*/sweep_*.json")):
        for e in json.load(open(f)):
            if isinstance(e, dict) and e.get("key") and e.get("url"):
                urls[e["key"]] = e["url"]
    areas = atlas_rows()
    out = []
    for key, m in meta.items():
        it = items.get(key, {})
        url = urls.get(key)
        if not url:
            a = re.search(r"(?:arXiv:|arxiv\.org/abs/)\s*(\d{4}\.\d{4,5})", it.get("raw", "") + " " + key)
            if a:
                url = "https://arxiv.org/abs/" + a.group(1)
            else:
                u = re.search(r"https?://[^\s}]+", it.get("raw", ""))
                url = u.group(0) if u else None
        title = it.get("title") or key
        out.append({"key": key, "title": title, "authors": it.get("authors", ""), "venue": it.get("venue", ""),
                    "year": m.get("year"), "url": url, "area": area_of(areas, m["sec"], m["sub"]),
                    "section": m["sec"] + (" / " + m["sub"] if m["sub"] else ""),
                    "new_in": edition_of(key, "papers/atlas_refs.json", lambda t, k: ('"' + k + '"') in t,
                                         legacy=not m.get("new"))})
    return sorted(out, key=lambda r: (-(r["year"] or 0), r["title"].lower()))


def atlas_rows():
    src = read("scripts/atlas.py")
    block = src[src.index("ROWS = ["): src.index("\nCOLS")]
    env = {}
    exec(block, env)
    return [(re.sub(r"\s*\(\\S.*$", "", name), f) for name, f in env["ROWS"]]


def area_of(rows, sec, sub):
    return next(name for name, f in rows if f(sec, sub))


# ---------------------------------------------------------------- LaTeX -> Markdown (for agents)
def labels_from_aux():
    p = os.path.join(L, "main_paper.aux")
    lab = {}
    if os.path.exists(p):
        for m in re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", open(p, encoding="utf-8", errors="ignore").read()):
            lab[m.group(1)] = m.group(2)
    return lab


def expand(name):
    p = os.path.join(L, name if name.endswith(".tex") else name + ".tex")
    if not os.path.exists(p) or os.path.basename(p) in ("bib.tex", "edition.tex") or re.match(r"refs_", os.path.basename(p)):
        return ""
    if os.path.basename(p).startswith("figdata"):
        return ""
    txt = re.sub(r"(?<!\\)%.*", "", open(p, encoding="utf-8").read())
    return re.sub(r"\\input\{([^}]+)\}", lambda m: expand(m.group(1)), txt)


def brace(s, i):
    """Return (content, end) of the {...} group starting at s[i] == '{'."""
    d = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            d += 1
        elif s[j] == "}":
            d -= 1
            if d == 0:
                return s[i + 1: j], j + 1
    return s[i + 1:], len(s)


def replace_cmd(s, cmd, fn):
    out, i = [], 0
    pat = re.compile(r"\\" + cmd + r"\*?\s*(\[[^\]]*\])?\s*\{")
    while True:
        m = pat.search(s, i)
        if not m:
            out.append(s[i:])
            return "".join(out)
        arg, end = brace(s, m.end() - 1)
        out.append(s[i:m.start()])
        out.append(fn(arg))
        i = end


def to_markdown(stats, lab):
    doc = expand("main_paper.tex")
    title = re.search(r"\\title\{(.*?)\\thanks", doc, re.S).group(1).strip()
    body = doc[doc.index("\\begin{abstract}"): doc.index("\\end{document}")]
    body = re.sub(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", "", body, flags=re.S)
    macros = {"EditionLine": f"This is the {SEASON} edition ({EDITION}, arXiv {ARXIV_V}). The latest edition and changelog are at {GH}.",
              **{k: v for k, v in stats.items()}}
    for k, v in macros.items():
        body = re.sub(r"\\" + k + r"(?![A-Za-z])(\{\})?", lambda m, v=v: str(v), body)
    figs = {"fig:atlas": "figures.html#atlas", "fig:timeline2026": "figures.html#timeline", "fig:punch": "figures.html#punch",
            "fig:lineage": "figures.html#lineage", "fig:recipes": "models.html#recipes", "fig:effsize2026": "models.html#claims"}

    def ref(m):
        k = m.group(1)
        return lab.get(k, "?")
    body = re.sub(r"\\(?:ref|eqref)\{([^}]+)\}", ref, body)
    body = re.sub(r"\\NewIn\{([^}]*)\}", r"**[new in \1]** ", body)
    body = replace_cmd(body, "footnote", lambda a: f" ({a.strip()})")
    body = replace_cmd(body, "cite", lambda a: "[" + ", ".join(f"[{k.strip()}](references.md#{k.strip().lower()})" for k in a.split(",")) + "]")

    def figure(m):
        env = m.group(0)
        labm = re.search(r"\\label\{([^}]+)\}", env)
        cap = ""
        ci = env.find("\\caption")
        if ci >= 0:
            cap, _ = brace(env, env.index("{", ci))
        num = lab.get(labm.group(1), "") if labm else ""
        link = figs.get(labm.group(1)) if labm else None
        extra = f" Interactive version and data: {SITE}{link}" if link else ""
        kind = "Table" if m.group(1).startswith("table") else "Figure"
        if kind == "Table":
            return "\n\n" + table_md(env, f"Table {num}: " + cap) + "\n\n"
        return f"\n\n> **Figure {num}.** {cap}{extra}\n\n"
    body = re.sub(r"\\begin\{(figure\*?|table\*?)\}.*?\\end\{\1\}", figure, body, flags=re.S)
    body = body.replace("\\begin{abstract}", "\n## Abstract\n\n").replace("\\end{abstract}", "\n")
    body = re.sub(r"\\appendix", "", body)
    for lvl, cmd in (("##", "section"), ("###", "subsection"), ("####", "subsubsection")):
        body = replace_cmd(body, cmd, lambda a, lvl=lvl: f"\n\n{lvl} {a.strip().rstrip(':')}\n\n")
    body = replace_cmd(body, "footnote", lambda a: f" ({a.strip()})")
    body = replace_cmd(body, "cite", lambda a: "[" + ", ".join(f"[{k.strip()}](references.md#{k.strip().lower()})" for k in a.split(",")) + "]")
    body = re.sub(r"\\NewIn\{([^}]*)\}", r"**[new in \1]** ", body)
    body = replace_cmd(body, "textbf", lambda a: f"**{a}**")
    body = replace_cmd(body, "emph", lambda a: f"*{a}*")
    body = replace_cmd(body, "textit", lambda a: f"*{a}*")
    body = replace_cmd(body, "texttt", lambda a: f"`{a}`")
    body = replace_cmd(body, "url", lambda a: a)
    body = re.sub(r"\\item\s*", "\n- ", body)
    body = re.sub(r"\\(begin|end)\{(itemize|enumerate|center|small|threeparttable|tablenotes)\}", "", body)
    body = re.sub(r"\\label\{[^}]*\}", "", body)
    body = re.sub(r"\\(clearpage|centering|small|footnotesize|maketitle|itemsep0em|noindent|newpage)\b", "", body)
    body = re.sub(r"\\vspace\*?\{[^}]*\}|\\vskip\s*-?[\d.]+in", "", body)
    out = []
    for para in re.split(r"\n\s*\n", body):
        if para.lstrip().startswith(("|", ">", "#", "- ")):
            out.append(md_inline(para, keep_lines=True))
        else:
            out.append(md_inline(para))
    text = "\n\n".join(p for p in out if p.strip())
    text = text.replace("@@SEP@@", "---")
    return f"# {latex_plain(title)}\n\n{SEASON} edition ({EDITION}, arXiv:2501.05465{ARXIV_V}). Shreyas Subramanian. {SITE}\n\n" + text + "\n"


def md_inline(s, keep_lines=False):
    rep = [("\\&", "&"), ("\\%", "%"), ("\\$", "$"), ("\\_", "_"), ("\\#", "#"), ("~", " "), ("``", '"'), ("''", '"'),
           ("---", "-"), ("--", "–"), ("$\\times$", "×"), ("\\times", "×"), ("$\\le$", "≤"), ("\\ldots", "..."), ("\\ ", " "), ("\\,", " ")]
    for a, b in rep:
        s = s.replace(a, b)
    s = re.sub(r"\$\^\{?\*+\}?\$", "*", s)
    s = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?\{([^{}]*)\}", r"\2", s)
    s = re.sub(r"\\[a-zA-Z]+\*?", "", s)
    s = s.replace("{", "").replace("}", "")
    if keep_lines:
        return "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines() if ln.strip())
    return re.sub(r"\s+", " ", s).strip()


def table_md(env, caption):
    t = env.find("\\begin{tabular")
    if t < 0:
        return f"> **{caption.strip()}**"
    _, after = brace(env, env.index("{", t + 10))
    if env[after:after + 1] == "{":
        _, after = brace(env, after)
    tab = env[after: env.index("\\end{tabular}", after)]
    tab = re.sub(r"\\(toprule|midrule|bottomrule|hline|addlinespace(\[[^\]]*\])?|cmidrule(\([^)]*\))?\{[^}]*\})", "", tab)
    rows = [r.strip() for r in tab.split("\\\\") if r.strip()]
    cells = []
    for r in rows:
        r = re.sub(r"\\multicolumn\{\d+\}\{[^}]*\}\{([^}]*)\}", r"\1", r)
        cells.append([md_inline(c).replace("|", "/") for c in r.split("&")])
    n = max(len(c) for c in cells)
    cells = [c + [""] * (n - len(c)) for c in cells]
    lines = ["| " + " | ".join(cells[0]) + " |", "|" + "@@SEP@@|" * n] + ["| " + " | ".join(c) + " |" for c in cells[1:]]
    notes = re.search(r"\\begin\{tablenotes\}(.*?)\\end\{tablenotes\}", env, re.S)
    nt = ("\n\n" + md_inline(re.sub(r"\\item(\[[^\]]*\])?", " Note: ", notes.group(1)))) if notes else ""
    return f"**{md_inline(caption)}**\n\n" + "\n".join(lines) + nt


# ---------------------------------------------------------------- HTML
def page(name, title, body, desc, extra_head=""):
    nav = [("index.html", "Overview"), ("punch.html", "Punch Index"), ("models.html", "Model explorer"), ("figures.html", "Interactive figures"),
           ("references.html", "References")]
    links = "".join(f'<a href="{h}"{" aria-current=page" if h == name else ""}>{t}</a>' for h, t in nav)
    md = {"index.html": "llms.txt", "punch.html": "punch.md", "models.html": "models.md", "references.html": "references.md", "figures.html": "models.md"}[name]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<link rel="alternate" type="text/markdown" href="{md}" title="Markdown for agents">
<link rel="stylesheet" href="assets/style.css">{extra_head}</head>
<body><header class="top"><div class="wrap"><a class="brand" href="index.html">SLMs Can Still Pack a Punch <span class="ed">{SEASON} · {EDITION}</span></a>
<nav>{links}<a class="cta" href="{ISSUE}">Suggest a paper</a></nav></div></header>
<main class="wrap">{body}</main>
<footer class="wrap"><p>Edition {EDITION} ({SEASON}), arXiv:2501.05465{ARXIV_V}. Generated from the survey repository by <code>scripts/build_site.py</code>; every value comes from the paper's own data files.
For agents: <a href="llms.txt">llms.txt</a> · <a href="llms-full.txt">full text</a> · <a href="data/">data (JSON, CSV)</a>. <a href="{GH}">Source</a>.</p></footer>
<div id="tip" role="tooltip" hidden></div><script src="assets/app.js" defer></script></body></html>
"""


def badge(new_in):
    return f'<span class="new">new in {E(new_in)}</span>' if new_in == EDITION else ""


def html_table(tid, cols, rows, facets=(), caption=""):
    """cols: list of (key, label, kind) kind in {'text','num','html'}; rows: dicts. Static, enhanced by app.js."""
    head = "".join(f'<th data-k="{k}" data-kind="{kind}" scope="col">{E(lbl)}</th>' for k, lbl, kind in cols)
    body = []
    for r in rows:
        tds = []
        for k, _, kind in cols:
            v = r.get(k, "")
            cell = v if kind == "html" else E("" if v is None else v)
            sv = r.get("_sort_" + k, v if kind != "html" else re.sub("<[^>]+>", "", str(v)))
            tds.append(f'<td data-v="{E(sv)}">{cell}</td>')
        attrs = " ".join(f'data-{f}="{E(r.get(f, ""))}"' for f in facets)
        rid = f' id="{E(r["_id"])}"' if r.get("_id") else ""
        body.append(f'<tr{rid} data-new="{1 if r.get("new_in") == EDITION else 0}" {attrs}>' + "".join(tds) + "</tr>")
    filt = "".join(f'<label>{E(f.replace("_", " ").title())} <select data-facet="{f}"><option value="">All</option>' +
                   "".join(f'<option>{E(o)}</option>' for o in sorted({str(r.get(f, "")) for r in rows if r.get(f, "")})) +
                   "</select></label>" for f in facets)
    return f"""<div class="tablebox" data-table="{tid}">
<div class="filters"><label class="grow">Search <input type="search" placeholder="Filter rows" data-search></label>{filt}
<label class="chk"><input type="checkbox" data-newonly> New in {EDITION} only</label><span class="count" aria-live="polite"></span></div>
<div class="scroll"><table id="{tid}" class="data">{f"<caption>{caption}</caption>" if caption else ""}<thead><tr>{head}</tr></thead><tbody>
{chr(10).join(body)}
</tbody></table></div></div>"""


HF = "https://huggingface.co/"


def hf_model(i):
    return HF + i if i else ""


def hf_data(b):
    return (HF + "datasets/" + b["dataset"]) if b.get("dataset") else (b.get("url") or "")


def num(v):
    return ("%g" % v) if isinstance(v, (int, float)) else ("–" if v in (None, "") else E(str(v)))


def claim_card(c):
    """Static HTML card with the full trace for one Punch Index claim."""
    rm = c.get("reference_model") or {}
    a = lambda href, text, cls="": f'<a href="{E(href)}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{text}</a>' if href else text
    small = a(hf_model(c.get("model_card")), E(c["model"]))
    refn = E(rm.get("name") or "reference model")
    refl = a(hf_model(rm.get("card")), refn)
    est = c["reference_size_estimated"]
    ev = []
    for x in c.get("evidence", []):
        sm, rf = x.get("small"), x.get("ref")
        bar = ""
        if isinstance(sm, (int, float)) and isinstance(rf, (int, float)):
            top = max(sm, rf, 1e-9) if max(sm, rf) > 100 else 100.0
            bar = (f'<span class="bars"><span class="b s" style="width:{100*sm/top:.1f}%"></span>'
                   f'<span class="b r" style="width:{100*rf/top:.1f}%"></span></span>')
        bmk = next((b for b in c.get("benchmarks", []) if b.get("name", "").lower() == str(x.get("benchmark", "")).lower()), None)
        bname = a(hf_data(bmk), E(x.get("benchmark", ""))) if bmk else E(x.get("benchmark", ""))
        ev.append(f'<tr><td>{bname}<div class="sub"{f' title="Source location: {E(x["where"])}"' if x.get("where") else ""}>{E(x.get("metric", ""))}{" · " + E(x["where"][:38] + ("…" if len(x["where"]) > 38 else "")) if x.get("where") else ""}</div></td>'
                  f'<td class="v s">{num(sm)}</td><td class="v r">{num(rf)}<div class="sub" title="{E(x.get("ref_model", ""))}">{E(short(x.get("ref_model", ""), 26))}</div></td><td class="barc">{bar}</td></tr>')
    evid = (f'<table class="ev"><thead><tr><th>Benchmark</th><th class="v">{E(c["model"])}</th><th class="v">Reference</th><th></th></tr></thead><tbody>{"".join(ev)}</tbody></table>'
            if ev else '<p class="sub">No per-benchmark scores are recorded for this claim; see the source.</p>')
    chips = "".join(f'<li>{a(hf_data(b), E(b.get("name", "")))}{"<span class=hf>HF</span>" if b.get("dataset") else ""}</li>' for b in c.get("benchmarks", []))
    links = []
    src = ""
    if c.get("paper"):
        src = f'<p class="src"><span class="sub">Source</span> {a(c["paper"].get("url"), E(c["paper"].get("title") or c["paper"].get("url")))}</p>'
        links.append(a(c["paper"].get("url"), "Paper", "chip"))
    if c.get("model_card"):
        links.append(a(hf_model(c["model_card"]), "Model card", "chip"))
    if rm.get("card"):
        links.append(a(hf_model(rm["card"]), "Reference model card", "chip"))
    if c.get("survey_ref"):
        links.append(a("references.html#ref-" + slugify(c["survey_ref"]), "In the survey's references", "chip"))
    caveat = []
    corr = f'<p class="corr">{E(c["correction"])}</p>' if c.get("correction") else ""
    if est:
        caveat.append("The reference model's size was never disclosed; the 2026 edition estimated it, so this ratio is an upper bound.")
    if c.get("note"):
        caveat.append(E(c["note"]))
    return f"""<article class="claim{' est' if est else ''}" id="c-{c['slug']}" data-period="{'early' if c['date'] < '2025' else 'late'}" data-ref="{E(c['reference'])}" data-known="{0 if est else 1}" data-new="{1 if c['new_in'] == EDITION else 0}" data-support="{E(c.get('source_support', ''))}">
<header><div><h3>{small} {badge(c['new_in'])}</h3><div class="sub">{E(c['date'])} · {num(c['size_b'])}B parameters</div></div>
<div class="ratio{' muted' if est else ''}"><b>{fmt_ratio(c['punch'])}×</b><span>Punch Index</span>{f'<i class="sup {slugify(c["source_support"])}" title="Does the cited source support the survey&#39;s claim and equivalent size?">{E(c["source_support"])}</i>' if c.get("source_support") else ''}</div></header>
<p class="chain"><span class="node">{small}<em>{num(c['size_b'])}B</em></span><span class="arr" data-kind="{E(c['reference'])}{' est' if est else ''}">matches</span><span class="node">{refl}<em>{num(c['equivalent_b'])}B{' (estimated)' if est else ''}</em></span></p>
{f'<p class="sub refsize">{E(rm["size_note"])}</p>' if rm.get("size_note") else ''}
<blockquote>{E(c['claim'])}</blockquote>
{corr}
{evid}
{f'<div class="bm"><span class="sub">Benchmarks</span><ul>{chips}</ul></div>' if chips else ''}
{src}<div class="links">{" ".join(links)}</div>
{''.join(f'<p class="caveat">{x}</p>' for x in caveat)}
</article>"""


def short(t, n):
    t = str(t or "")
    return t if len(t) <= n else t[:n - 1] + "…"


def fmt_ratio(r):
    return f"{r:.1f}" if r < 10 else f"{r:,.0f}"


def build():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    os.makedirs(os.path.join(OUT, "data"))
    for f in ("style.css", "app.js"):
        shutil.copy(os.path.join(R, "site_src", f), os.path.join(OUT, "assets", f))

    REL, ARC, CLA, REC, LIN, REF = releases(), architectures(), claims(), recipes(), lineage(), references()
    stats = {}
    for line in read("latex/figdata/punch_stats.tex").splitlines():
        for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", line):
            stats[k] = v
    n_new_refs = sum(r["new_in"] == EDITION for r in REF)

    # ---- data files
    datasets = {"releases": REL, "architectures": ARC, "claims": CLA, "recipes": REC, "lineage": LIN, "references": REF}
    for k, v in datasets.items():
        json.dump({"edition": EDITION, "generated": date.today().isoformat(), "source": GH, k: v},
                  open(os.path.join(OUT, "data", f"{k}.json"), "w"), indent=1, ensure_ascii=False)
        rows = v if isinstance(v, list) else v["edges"]
        flat = [{a: (json.dumps(b, ensure_ascii=False) if isinstance(b, (dict, list)) else b) for a, b in r.items()} for r in rows]
        with open(os.path.join(OUT, "data", f"{k}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(flat[0].keys()))
            w.writeheader(); w.writerows(flat)
    idx = "".join(f'<li><a href="{k}.json">{k}.json</a> · <a href="{k}.csv">{k}.csv</a></li>' for k in datasets)
    open(os.path.join(OUT, "data", "index.html"), "w").write(
        f'<!doctype html><meta charset="utf-8"><title>Data</title><link rel="stylesheet" href="../assets/style.css"><main class="wrap"><h1>Data, edition {EDITION}</h1><ul>{idx}</ul></main>')

    # ---- index
    new_models = [r for r in REL if r["new_in"] == EDITION]
    body = f"""<section class="hero"><p class="kicker">A living survey, updated quarterly · arXiv:2501.05465</p>
<h1>Small Language Models (SLMs) Can Still Pack a Punch</h1>
<p class="lede short">A survey of about 300 papers on small language models, mostly from 1 to 14 billion parameters together with mixture-of-experts models that activate a few billion parameters per token: which models exist, how they are built, how they are used, and how far their reported results reach.</p>
<p class="actions"><a class="btn" href="{PDF}">Read the PDF ({SEASON})</a><a class="btn ghost" href="https://arxiv.org/abs/2501.05465">arXiv</a><a class="btn ghost" href="{VIDEO}">Watch the 2-minute overview</a><a class="btn ghost" href="{ISSUE}">Suggest a paper</a></p></section>
<section id="punch" class="headline"><h2>The Punch Index</h2>
<p class="lede">How much bigger a model each small model is reported to match. Every row is a published claim: the dot is the model's own size, the arrow ends at the size of the model it matches, and the number is the ratio. Restricted to references of known size, the median has risen from <b>{stats.get('PunchEarly')}×</b> in 2023–24 to <b>{stats.get('PunchLate')}×</b> in 2025–26; the giant ratios of 2023 (up to 2,917×) all compare against models whose size was never disclosed, and are hidden until you include them.</p>
<div class="bigstats"><div><span class="n">{stats.get('PunchEarly')}×</span><span class="cap">2023–24 median (n={stats.get('PunchEarlyN')})</span></div><span class="arrow">→</span><div><span class="n">{stats.get('PunchLate')}×</span><span class="cap">2025–26 median (n={stats.get('PunchLateN')})</span></div></div>
<div class="fig" data-fig="punch" data-known="1" data-href="punch.html"></div>
<p class="note">Claims are best-case and benchmark-specific, as reported by each paper. Click any row to see where its number comes from: the paper, the model cards, the benchmarks and the scores. <a href="punch.html">All {len(CLA)} claims with sources →</a> · <a href="data/claims.json">claims.json</a></p></section>
<script type="application/json" id="figdata">{json.dumps({"edition": EDITION, "claims": CLA}, ensure_ascii=False).replace("</", "<\\/")}</script>
<section class="stats"><div><b>{len(REF)}</b><span>works cited</span></div><div><b>{n_new_refs}</b><span>added in {EDITION}</span></div>
<div><b>{len(REL)}</b><span>model releases on the timelines</span></div><div><b>{stats.get('PunchLate', '?')}×</b><span>median Punch Index, 2025–26 (known references)</span></div></section>
<section><h2>New in {EDITION}</h2><p>{len(new_models)} releases from 2025 and 2026 on the timeline, {sum(r['new_in']==EDITION for r in ARC)} new architecture rows, {sum(c['new_in']==EDITION for c in CLA)} new effective-size claims, {len(REC)} recipe families and {n_new_refs} new references. Rows added in this edition carry a <span class="new">new in {EDITION}</span> tag in every table.</p>
<ul class="cards">
<li><a href="models.html"><b>Model explorer</b><span>Releases, architectures, effective-size claims and training recipes, sortable and filterable, each with its source.</span></a></li>
<li><a href="figures.html"><b>Interactive figures</b><span>Release timeline, Punch Index, distillation family tree and the SLM Atlas, with details on hover.</span></a></li>
<li><a href="references.html"><b>References</b><span>All {len(REF)} works, searchable by area, year and the edition that added them.</span></a></li>
<li><a href="{ISSUE}"><b>Suggest a paper</b><span>A short form; suggestions are reviewed at each quarterly update and answered on the issue.</span></a></li></ul></section>
<section><h2>Cite</h2><pre class="cite">@article{{subramanian2025slm,
  title   = {{Small Language Models (SLMs) Can Still Pack a Punch: A Living Survey}},
  author  = {{Subramanian, Shreyas}},
  journal = {{arXiv preprint arXiv:2501.05465}},
  year    = {{2025}},
  note    = {{{SEASON} edition ({EDITION}), arXiv:2501.05465{ARXIV_V}}}
}}</pre><p>Cite <code>arXiv:2501.05465</code> for the latest edition or <code>arXiv:2501.05465vN</code> for a specific one.</p></section>
<section><h2>A note on the numbers</h2><p>Results are as reported by each paper or model card and have not been reproduced; several 2026 entries are vendor-reported, and the survey's caveats on contamination and benchmark choice apply (Section 5.1 of the PDF).</p></section>"""
    open(os.path.join(OUT, "index.html"), "w").write(page("index.html", "Small Language Models Can Still Pack a Punch: A Living Survey", body,
                                                          "A living survey of small language models, updated quarterly, with a model explorer, interactive figures and searchable references."))

    # ---- punch index page: chart + one traceable card per claim
    from collections import Counter
    sup = Counter(c["source_support"] for c in CLA)
    PROV = json.load(open(os.path.join(R, "scripts", "punch_sources.json")))
    removed = [p for p in PROV if p.get("status") == "removed"]
    ncorr = sum(1 for c in CLA if c.get("correction"))
    nev = sum(1 for c in CLA if c["evidence"]); nmc = sum(1 for c in CLA if c["model_card"])
    nds = len({b.get("dataset") for c in CLA for b in c["benchmarks"] if b.get("dataset")})
    cards = "\n".join(claim_card(c) for c in sorted(CLA, key=lambda c: -c["punch"]))
    body = f"""<h1>The Punch Index</h1>
<p class="lede">How much bigger a model each small model is reported to match, and exactly where each number comes from. Click a row of the chart to jump to its claim: the paper, the model cards on Hugging Face, the benchmark datasets and the scores that put the arrowhead where it is.</p>
<div class="bigstats"><div><span class="n">{stats.get('PunchEarly')}×</span><span class="cap">2023–24 median (n={stats.get('PunchEarlyN')})</span></div><span class="arrow">→</span><div><span class="n">{stats.get('PunchLate')}×</span><span class="cap">2025–26 median (n={stats.get('PunchLateN')})</span></div><div class="aside">known-size references only; {stats.get('PunchEst')}× median over the {stats.get('PunchEstN')} estimated ones</div></div>
<div class="fig" data-fig="punch" data-known="0" data-href=""></div>
<section id="how"><h2>How a claim becomes a number</h2>
<ol class="howto"><li><b>A published claim.</b> A paper or model card reports that the small model matches or beats a larger model on named benchmarks.</li>
<li><b>The reference size.</b> The larger model's parameter count, from its own configuration (total parameters for mixture-of-experts models). If the size was never disclosed, the 2026 edition estimated it, and the claim is drawn gray and dashed.</li>
<li><b>The ratio.</b> Punch Index = reference size ÷ the small model's size. A 1.5B model matching a 671B model scores 447×.</li>
<li><b>The source check.</b> In {EDITION} every claim was traced back to its source. {ncorr} claims were corrected or reworded to match what the source shows and {len(removed)} were removed (listed below); each card says what changed. Of the {len(CLA)} that remain, the source fully supports {sup['supported']}{f" and partly supports {sup['partly supported']}" if sup['partly supported'] else ""}.</li></ol>
<p class="note">{len(CLA)} claims; {nev} with per-benchmark scores, {nmc} with a model card, {nds} distinct benchmark datasets on Hugging Face. Claims are best-case and benchmark-specific, as reported by each source, and have not been reproduced. Found an error or a missing claim? <a href="{ISSUE}">Open an issue</a>.</p></section>
<section id="claims-list"><h2>Every claim, with its sources</h2>
<div class="filters claimfilters"><label class="grow">Search <input type="search" placeholder="Model, benchmark, reference" data-csearch></label>
<label>Period <select data-cf="period"><option value="">All</option><option value="early">2023–2024</option><option value="late">2025–2026</option></select></label>
<label>Reference <select data-cf="known"><option value="">All</option><option value="1">size known</option><option value="0">size estimated</option></select></label>
<label>Source check <select data-cf="support"><option value="">All</option><option>supported</option><option>partly supported</option><option>not supported</option></select></label>
<label class="chk"><input type="checkbox" data-cnew> New in {EDITION} only</label><span class="count" aria-live="polite"></span></div>
<div class="claims">{cards}</div></section>
<section id="removed"><h2>Removed in {EDITION}</h2><p>Claims from the 2026 edition that the source check could not support. They remain in the paper's table without an equivalent size.</p>
<ul class="removed">{"".join(f'<li><b>{E(p["model"])}</b>: {E(p["correction"].replace("Removed from the Punch Index in " + EDITION + ". ", ""))}' + (f' <a href="{E(p["paper"]["url"])}">Source</a>' if p.get("paper") else "") + "</li>" for p in removed)}</ul></section>
<script type="application/json" id="figdata">{json.dumps({"edition": EDITION, "claims": [{k: v for k, v in c.items() if not (k.endswith("_html") or k.startswith("_sort_"))} for c in CLA]}, ensure_ascii=False).replace("</", "<\\/")}</script>"""
    open(os.path.join(OUT, "punch.html"), "w").write(page("punch.html", "The Punch Index · SLM living survey", body,
                                                          "Every effective-size claim behind the Punch Index for small language models, traced to its paper, Hugging Face model cards, benchmark datasets and scores."))

    # ---- models
    for r in REL:
        r["model_html"] = E(r["model"]) + " " + badge(r["new_in"])
    rel_t = html_table("releases", [("model_html", "Model", "html"), ("developer", "Developer", "text"), ("date", "Date", "text"),
                                    ("arch", "Architecture", "text"), ("new_in", "In survey since", "text")], REL, facets=("developer", "arch"))
    for r in ARC:
        r["model_html"] = E(r["model"]) + " " + badge(r["new_in"])
        for k in COLS_ARCH:
            r["_sort_" + k] = r[k] if r[k] not in ("-", "") else ""
    arc_t = html_table("architectures", [("model_html", "Model", "html")] + [(k, lbl, "num") for k, lbl in zip(COLS_ARCH, ["dim", "layers", "head dim", "FFN", "heads", "KV heads", "window", "context", "vocab"])]
                       + [("layer_mix", "Layer mix", "text"), ("source_table", "Table", "text")], ARC, facets=("source_table",))
    for r in CLA:
        nm = f'<a href="{HF + r["model_card"]}">{E(r["model"])}</a>' if r.get("model_card") else E(r["model"])
        r["model_html"] = nm + " " + badge(r["new_in"])
        r["_sort_model_html"] = r["model"]
        r["reference_size"] = "estimated" if r["reference_size_estimated"] else "known"
        rm = r.get("reference_model") or {}
        r["ref_html"] = (f'<a href="{HF + rm["card"]}">{E(rm.get("name", ""))}</a>' if rm.get("card") else E(rm.get("name", ""))) or "–"
        r["_sort_ref_html"] = rm.get("name", "")
        r["trace_html"] = f'<a href="punch.html#c-{r["slug"]}">sources →</a>'
        r["_sort_trace_html"] = r["slug"]
    cla_t = html_table("claims", [("model_html", "Model", "html"), ("date", "Date", "text"), ("size_b", "Size (B)", "num"),
                                  ("equivalent_b", "Matches size (B)", "num"), ("punch", "Punch Index", "num"),
                                  ("ref_html", "Matches", "html"), ("reference", "Reference type", "text"), ("reference_size", "Reference size", "text"),
                                  ("trace_html", "Trace", "html")], CLA, facets=("reference_size", "reference"))
    sym = {"Y": '<span class="y" title="reported">●</span>', "N": '<span class="n" title="not reported">·</span>', "?": '<span class="q" title="unclear">?</span>'}
    rrows = []
    for r in REC:
        d = {"family_html": E(r["family"]) + " " + badge(r["new_in"]), "date": r["date"], "params": r["params"], "new_in": r["new_in"]}
        for k, lbl in RECIPE_COLS:
            v = r["cells"].get(k, "?")
            srcs = r["sources"].get(k, "")
            d[k] = f'<span class="cell" data-tip="{E(lbl + ": " + srcs)}" tabindex="0">{sym.get(v, E(v))}</span>'
            d["_sort_" + k] = v
        rrows.append(d)
    rec_t = html_table("recipes", [("family_html", "Family", "html"), ("date", "Date", "text"), ("params", "Size", "text")]
                       + [(k, lbl, "html") for k, lbl in RECIPE_COLS], rrows)
    body = f"""<h1>Model explorer</h1><p class="lede">Everything below is read from the tables and figures of the {SEASON} edition. Sort by clicking a column header; filter with the controls above each table. Each table is also available as <a href="data/">JSON and CSV</a>.</p>
<nav class="toc"><a href="#releases-s">Releases</a><a href="#architectures-s">Architectures</a><a href="#claims">Effective-size claims</a><a href="#recipes">Training recipes</a></nav>
<section id="releases-s"><h2>Releases</h2><p>Models on the survey's two release timelines, dated by technical report (or model card where there is none). Architecture classes follow the paper: dense, hybrid (state space, linear attention or convolution layers), small-active MoE (at most about 4B active parameters) and diffusion.</p>{rel_t}</section>
<section id="architectures-s"><h2>Architectures</h2><p>Tables 1 and 2 of the paper, from each model's released configuration. Context is the maximum position in the configuration; window is the sliding-window size of local layers.</p>{arc_t}</section>
<section id="claims"><h2>Effective-size claims</h2><p>The claims behind the Punch Index: a model of the given size is reported to match or exceed a model of the "matches" size on at least one benchmark. "Estimated" means the reference model's size is undisclosed and was estimated in the 2026 edition; these drive the largest early ratios. Claims are best-case and benchmark-specific.</p>{cla_t}</section>
<section id="recipes"><h2>Training recipes</h2><p>What the technical reports of each family say they used: <span class="y">●</span> reported, <span class="n">·</span> not reported, <span class="q">?</span> unclear. Hover or focus a cell for its source.</p>{rec_t}</section>"""
    open(os.path.join(OUT, "models.html"), "w").write(page("models.html", "Model explorer · SLM living survey", body,
                                                           "Sortable tables of small language model releases, architectures, effective-size claims and training recipes."))

    # ---- figures
    fig_data = {"edition": EDITION, "releases": REL, "claims": CLA, "lineage": LIN,
                "atlas": {"rows": [n for n, _ in atlas_rows()], "refs": [{k: r[k] for k in ("key", "title", "year", "area", "new_in")} for r in REF]}}
    for r in fig_data["releases"] + fig_data["claims"]:
        for k in [k for k in r if k.endswith("_html") or k.startswith("_sort_")]:
            r.pop(k)
    body = f"""<h1>Interactive figures</h1><p class="lede">The survey's data figures, redrawn from the same data. Hover or tap a mark for details; every figure has a table view in the <a href="models.html">model explorer</a> or on the <a href="references.html">references page</a>.</p>
<section id="timeline"><h2>Release timeline, 2023–2026</h2><p>Each mark is a release, by developer and date of its technical report. Shape and color give the architecture class.</p><div class="fig" data-fig="timeline"></div></section>
<section id="punch"><h2>Punch Index</h2><p>The ratio of the size a model is reported to match to its own size, on a log scale. Each row runs from a model's own size to the size it is reported to match; gray dashed arrows compare against references of undisclosed (estimated) size. Medians for references of known size: {stats.get('PunchEarly')}× in 2023–24 (n={stats.get('PunchEarlyN')}) and {stats.get('PunchLate')}× in 2025–26 (n={stats.get('PunchLateN')}).</p><div class="fig" data-fig="punch" data-href="punch.html"></div></section>
<section id="lineage"><h2>Who taught whom</h2><p>Documented teacher-to-student distillation. Hover a teacher or student to highlight its links; line style gives the method.</p><div class="fig" data-fig="lineage"></div></section>
<section id="atlas"><h2>SLM Atlas</h2><p>Each dot is a cited work, placed by the area where the survey first discusses it and its year. Orange dots were added in {EDITION}.</p><div class="fig" data-fig="atlas"></div></section>
<script type="application/json" id="figdata">{json.dumps(fig_data, ensure_ascii=False).replace("</", "<\\/")}</script>"""
    open(os.path.join(OUT, "figures.html"), "w").write(page("figures.html", "Interactive figures · SLM living survey", body,
                                                            "Interactive release timeline, Punch Index, distillation family tree and literature atlas for small language models."))

    # ---- references
    for r in REF:
        t = E(r["title"])
        r["title_html"] = (f'<a href="{E(r["url"])}">{t}</a>' if r["url"] else t) + " " + badge(r["new_in"]) + \
            f'<div class="sub">{E(r["authors"])}{" · " + E(r["venue"]) if r["venue"] else ""}</div>'
        r["_sort_title_html"] = r["title"]
        r["_id"] = "ref-" + slugify(r["key"])
    ref_t = html_table("refs", [("title_html", "Work", "html"), ("year", "Year", "num"), ("area", "Area", "text"), ("new_in", "Added", "text")],
                       REF, facets=("area", "year", "new_in"))
    body = f"""<h1>References</h1><p class="lede">All {len(REF)} works cited in the {SEASON} edition, with the area of the survey where each is first discussed. {n_new_refs} were added in {EDITION}. Missing something? <a href="{ISSUE}">Suggest a paper</a>.</p>{ref_t}"""
    open(os.path.join(OUT, "references.html"), "w").write(page("references.html", "References · SLM living survey", body,
                                                               "Searchable list of the works cited in the SLM living survey."))

    # ---- markdown and llms.txt
    lab = labels_from_aux()
    survey = to_markdown(stats, lab)
    open(os.path.join(OUT, "survey.md"), "w").write(survey)
    refs_md = [f"# References, edition {EDITION}\n", f"{len(REF)} works. Fields: title, authors, venue, year, survey area, edition added.\n"]
    for r in sorted(REF, key=lambda r: r["key"].lower()):
        link = f" <{r['url']}>" if r["url"] else ""
        refs_md.append(f'<a id="{r["key"].lower()}"></a>\n- **[{r["key"]}]** {r["title"]}. {r["authors"]}. {r["venue"]}{link} (year {r["year"]}; area: {r["area"]}; added in {r["new_in"]})\n')
    open(os.path.join(OUT, "references.md"), "w").write("\n".join(refs_md))

    def mdtab(rows, cols):
        return "\n".join(["| " + " | ".join(c for c, _ in cols) + " |", "|" + "---|" * len(cols)] +
                         ["| " + " | ".join(str(r.get(k, "")).replace("|", "/") for _, k in cols) + " |" for r in rows])
    mm = [f"# Model data, edition {EDITION}\n", "Tables behind the survey's figures. JSON and CSV versions are in data/.\n",
          "## Releases\n", mdtab(REL, [("Model", "model"), ("Developer", "developer"), ("Date", "date"), ("Architecture", "arch"), ("Added", "new_in")]),
          "\n## Architectures\n", mdtab(ARC, [("Model", "model")] + [(k, k) for k in COLS_ARCH] + [("Layer mix", "layer_mix"), ("Added", "new_in")]),
          "\n## Effective-size claims (Punch Index)\n", mdtab(CLA, [("Model", "model"), ("Date", "date"), ("Size B", "size_b"), ("Matches B", "equivalent_b"),
                                                                    ("Punch", "punch"), ("Reference", "reference"), ("Estimated reference size", "reference_size_estimated"), ("Added", "new_in")]),
          "\n## Training recipes (Y reported, N not reported, ? unclear)\n",
          mdtab([{**{"family": r["family"], "date": r["date"], "params": r["params"]}, **r["cells"]} for r in REC],
                [("Family", "family"), ("Date", "date"), ("Size", "params")] + [(lbl, k) for k, lbl in RECIPE_COLS]),
          "\nSources for every recipe cell are in data/recipes.json.\n",
          "\n## Distillation edges\n", mdtab(LIN["edges"], [("Teacher", "teacher"), ("Student", "student"), ("Date", "date"), ("Method", "method"), ("Source", "source_url")])]
    open(os.path.join(OUT, "models.md"), "w").write("\n".join(mm) + "\n")
    # punch.md: the full trace of every claim, for agents
    pm = [f"# Punch Index claims with sources, edition {EDITION}\n",
          "Punch Index = size of the reference model a small model is reported to match ÷ the small model's size. "
          "Each entry gives the claim as written in the survey, the source, Hugging Face model and dataset cards, and the scores. "
          "Reference sizes marked estimated were never disclosed and were estimated in the 2026 edition. Results are as reported, not reproduced.\n"]
    for c in sorted(CLA, key=lambda c: -c["punch"]):
        rm = c.get("reference_model") or {}
        pm.append(f'<a id="c-{c["slug"]}"></a>\n## {c["model"]}: {fmt_ratio(c["punch"])}×\n')
        pm.append(f'- {c["size_b"]:g}B, {c["date"]}; matches {rm.get("name") or "a reference model"} at {c["equivalent_b"]:g}B'
                  f'{" (estimated size)" if c["reference_size_estimated"] else ""}; {c["reference"]}')
        if rm.get("size_note"): pm.append(f'- Reference size: {rm["size_note"]}')
        pm.append(f'- Claim in the survey: {c["claim"]}')
        if c.get("paper"): pm.append(f'- Source: [{c["paper"].get("title") or c["paper"].get("url")}]({c["paper"].get("url")})')
        if c.get("model_card"): pm.append(f'- Model card: {HF}{c["model_card"]}')
        if rm.get("card"): pm.append(f'- Reference model card: {HF}{rm["card"]}')
        for x in c.get("evidence", []):
            pm.append(f'- Score: {x.get("benchmark")} ({x.get("metric", "")}): {x.get("small")} vs. {x.get("ref")} for {x.get("ref_model", "the reference")}'
                      f'{" [" + x["where"] + "]" if x.get("where") else ""}')
        bl = [f'[{b["name"]}]({hf_data(b)})' if hf_data(b) else b["name"] for b in c.get("benchmarks", [])]
        if bl: pm.append("- Benchmarks: " + ", ".join(bl))
        if c.get("note"): pm.append(f'- Caveat: {c["note"]}')
        pm.append("")
    open(os.path.join(OUT, "punch.md"), "w").write("\n".join(pm) + "\n")

    llms = f"""# Small Language Models (SLMs) Can Still Pack a Punch: A Living Survey

> A survey of about 300 papers on small language models (mostly 1B to 14B parameters, plus mixture-of-experts models with at most about 4B active parameters), updated quarterly under arXiv:2501.05465. This is the {SEASON} edition ({EDITION}, arXiv {ARXIV_V}), covering work up to its December {EDITION[:4]} cutoff. Author: Shreyas Subramanian.

Notes for agents:
- Results are as reported by each paper, model card or vendor and have not been reproduced; entries without a technical report are marked as vendor-reported in the text.
- Cite arXiv:2501.05465 for the latest edition, or arXiv:2501.05465{ARXIV_V} for this one. Text added in an edition is marked "[new in {EDITION}]".
- Every table and figure is generated from the data files below, so the Markdown, JSON and PDF agree.

## Survey

- [Full text (Markdown)]({SITE}survey.md): the complete paper with tables, figure captions and citation keys linked to the reference list
- [PDF]({PDF}): the typeset edition
- [References (Markdown)]({SITE}references.md): all {len(REF)} cited works with title, authors, venue, link, survey area and the edition that added them

## Data

- [Releases]({SITE}data/releases.json): {len(REL)} SLM releases, 2023-2026, with developer, date and architecture class (also .csv)
- [Architectures]({SITE}data/architectures.json): layer counts, widths, heads, context and vocabulary from released configurations (also .csv)
- [Punch Index claims with sources (Markdown)]({SITE}punch.md): every effective-size claim with its paper, Hugging Face model and dataset cards, and the scores behind it
- [Effective-size claims]({SITE}data/claims.json): the {len(CLA)} claims behind the Punch Index, with the same provenance fields (also .csv)
- [Training recipes]({SITE}data/recipes.json): techniques reported by {len(REC)} families, each cell with its source (also .csv)
- [Distillation lineage]({SITE}data/lineage.json): teacher-to-student edges with method and evidence (also .csv)
- [All model tables (Markdown)]({SITE}models.md)

## Video

- [SLMs can still pack a punch : v3]({VIDEO}): 2-minute overview of the Fall 2026 edition (YouTube)

## Contribute

- [Suggest a paper]({ISSUE}): GitHub issue form; suggestions are reviewed at each quarterly update

## Optional

- [Repository]({GH}): LaTeX source, data and generators
- [Edition history]({SITE}survey.md#edition-history)
"""
    open(os.path.join(OUT, "llms.txt"), "w").write(llms)
    open(os.path.join(OUT, "llms-full.txt"), "w").write(survey)
    urls = ["", "punch.html", "punch.md", "models.html", "figures.html", "references.html", "survey.md", "models.md", "references.md", "llms.txt"]
    open(os.path.join(OUT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
                                                      "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls) + "</urlset>\n")
    open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    print(f"site: {OUT} | releases {len(REL)} | arch {len(ARC)} | claims {len(CLA)} | recipes {len(REC)} | refs {len(REF)} ({n_new_refs} new) | "
          f"survey.md {len(survey)//1000}k chars | unresolved refs {survey.count('?]') + survey.count(' ? ')}")


if __name__ == "__main__":
    build()
