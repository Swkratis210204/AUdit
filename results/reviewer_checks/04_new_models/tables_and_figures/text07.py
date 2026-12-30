import re


def clean(cell):
    cell = cell.strip()
    for _ in range(4):
        cell = re.sub(r"\\multirow\{\d+\}\{\*\}\{(.*)\}", r"\1", cell)
        cell = re.sub(r"\\multicolumn\{\d+\}\{[^}]*\}\{(.*)\}", r"\1", cell)
    mark = ""
    m = re.fullmatch(r"\\(aln|mis)\{(.*)\}", cell)
    if m:
        cell, mark = m.group(2), "  [aligned]" if m.group(1) == "aln" else "  [misaligned]"
    cell = cell.replace("$^\\dagger$", "†").replace("$^\\ddagger$", "‡").replace("$-$", "-").replace("$n$", "n").replace("\\%", "%").replace("\\textit{", "").replace("\\quad ", "")
    cell = cell.replace("{", "").replace("}", "")
    return cell.strip() + mark


def multicolumn_width(cell):
    m = re.search(r"\\multicolumn\{(\d+)\}", cell)
    return int(m.group(1)) if m else 1


def to_text(tabular):
    rows = []
    for line in tabular.splitlines():
        line = line.strip()
        if line.startswith(("\\toprule", "\\midrule", "\\bottomrule")):
            rows.append("-")
        elif line.endswith("\\\\") and not line.startswith("\\cmidrule"):
            cells = []
            for c in re.split(r"(?<!\\)&", line[:-2]):
                cells += [clean(c)] + [""] * (multicolumn_width(c) - 1)
            rows.append(cells)
    width = max(len(r) for r in rows if r != "-")
    rows = [r if r == "-" else r + [""] * (width - len(r)) for r in rows]
    sizes = [max(len(r[i]) for r in rows if r != "-") for i in range(width)]
    out = []
    for r in rows:
        out.append("-" * (sum(sizes) + 2 * (width - 1)) if r == "-" else "  ".join(c.ljust(sizes[i]) for i, c in enumerate(r)).rstrip())
    return "\n".join(out)


