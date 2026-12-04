#!/usr/bin/env python3
"""One-off: convert the 2026 edition's ruled tables (|l|c| with \\hline) to booktabs style."""
import re, sys
for p in sys.argv[1:]:
    s = open(p).read(); n = 0
    def fix(m):
        global n; n += 1
        spec, body = m.group(1).replace("|", ""), m.group(2)
        lines = body.split("\n")
        idx = [i for i, l in enumerate(lines) if l.strip() == "\\hline" or l.strip().endswith("\\\\ \\hline") or l.strip() == "\\toprule"]
        out, rule_seen, header_done = [], False, False
        last_row = max(i for i, l in enumerate(lines) if "\\\\" in l)
        for i, l in enumerate(lines):
            st = l.strip()
            if st in ("\\hline", "\\toprule"):
                if not rule_seen: out.append("\\toprule"); rule_seen = True
                elif not header_done: out.append("\\midrule"); header_done = True
                elif i > last_row: out.append("\\bottomrule")
                continue
            if st == "\\midrule": header_done = True; out.append(l); continue
            if st == "\\bottomrule": out.append(l); continue
            if st.endswith("\\hline"):
                l = l.rstrip()[:-len("\\hline")].rstrip()
                if not header_done and rule_seen: out.append(re.sub(r"\\textbf\{([^{}]*)\}", r"\1", l)); out.append("\\midrule"); header_done = True; continue
                out.append(l); continue
            if rule_seen and not header_done: l = re.sub(r"\\textbf\{([^{}]*)\}", r"\1", l)
            out.append(l)
        if out and out[-1].strip() not in ("\\bottomrule",) and not any(x.strip() == "\\bottomrule" for x in out): out.append("\\bottomrule")
        return "\\begin{tabular}{" + spec + "}" + "\n".join(out) + "\\end{tabular}"
    s = re.sub(r"\\begin\{tabular\}\{((?:[^{}]|\{[^{}]*\})*\|(?:[^{}]|\{[^{}]*\})*)\}(.*?)\\end\{tabular\}", fix, s, flags=re.S)
    open(p, "w").write(s); print(p, n, "tables")
