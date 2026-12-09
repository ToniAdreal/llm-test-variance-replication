#!/usr/bin/env python3
"""Convert paper/refs/REFS.md verified entries into paper/manuscript/references.bib.
Parses the numbered [V] entries (IEEE-ish format). Heuristic; output is
reviewed before use. Real data only: every entry comes from REFS.md, which
holds only web-verified references."""
import re, sys

SRC = "paper/refs/REFS.md"
OUT = "paper/manuscript/references.bib"

text = open(SRC, encoding="utf-8").read()
# Entries start with "N. [V] " and run to the blank line before next entry/heading
entries = re.findall(r'(?ms)^(\d+)\. \[V\] (.+?)(?=^\d+\. \[V\]|\Z)', text)
assert len(entries) == 45, f"expected 45 entries, got {len(entries)}"

JOURNAL_HINTS = ("Transactions on", "Journal of", "Empirical Software Engineering",
                 "Information and Software Technology", "Software Quality Journal",
                 "Automated Software Engineering,", "IEEE Software", "ACM Computing Surveys")

def parse(num, body):
    # first line only holds the citation; following lines are 核验/备注
    cite = body.split("\n")[0].strip()
    cite = re.sub(r'\s+', ' ', cite)
    m = re.match(r'^(.*?),\s*"(.+?)"[,.]?\s+(.+)$', cite)
    if not m:
        raise ValueError(f"entry {num}: cannot parse: {cite[:80]}")
    authors, title, rest = m.groups()
    title = title.rstrip(',.')
    # REFS.md author lists are comma-separated ("A. B. Foo, C. D. Bar, and E. Baz").
    # BibTeX needs "and"-separated names without internal commas.
    others = False
    if re.search(r'\bet al\.?', authors):
        authors = re.sub(r'\s*et al\.?', '', authors)
        others = True
    parts = re.split(r',\s+and\s+|,\s+|\s+and\s+', authors.strip().strip(','))
    parts = [p.strip() for p in parts if p.strip()]
    # brace multi-word surnames so BibTeX does not split them
    MULTI = ["Le Traon", "De Lucia", "Di Nucci", "Da Silva Santos",
             "d'Amorim", "Carvalho Lopes", "Al Rifat", "Altmayer Pizzorno"]
    for i, p in enumerate(parts):
        for sur in MULTI:
            if p.endswith(sur):
                parts[i] = p[:-len(sur)].rstrip() + " {" + sur + "}"
                break
    authors = " and ".join(parts)
    if others:
        authors += " and others"
    doi = None
    dm = re.search(r'DOI: ([\d./a-zA-Z()-]+)\.?', rest)
    if dm:
        doi = dm.group(1).rstrip('.')
        rest = rest.replace(dm.group(0), "").strip()
    rest = rest.rstrip('.')
    rest_nox = re.sub(r'arXiv:\d+\.\d+', '', rest)
    year = None
    ym = re.search(r'\b(19|20)\d{2}\b', rest_nox)
    if ym:
        year = ym.group(0)
    arxiv = re.search(r'arXiv:(\d+\.\d+)', rest)
    venue = rest
    vol = no = pages = None
    vm = re.search(r'vol\. ([\w.-]+)', venue)
    if vm: vol = vm.group(1)
    nm = re.search(r'no\. ([\w.-]+)', venue)
    if nm: no = nm.group(1)
    pm = re.search(r'pp\. ([\d-]+)', venue)
    if pm: pages = pm.group(1)
    am = re.search(r'art\. (\d+)', venue)
    if am: pages = am.group(1)
    # strip vol/no/pp/year fragments from venue string
    venue = re.sub(r',?\s*(vol|no|pp|art)\. [\w.-]+', '', venue)
    venue = re.sub(r',?\s*\b(19|20)\d{2}\b', '', venue)
    venue = re.sub(r'DOI:.*', '', venue).strip(' ,.')
    is_journal = any(h in venue for h in JOURNAL_HINTS)
    etype = "article" if is_journal else "inproceedings"
    if venue.lower().startswith("arxiv") or (arxiv and not venue):
        etype = "misc"
    first = re.split(r'\s+and\s+', authors)[0]
    first = re.sub(r'\s+et al\.?', '', first)
    key_base = first.split(',')[0].split()[-1]
    key = re.sub(r'\W+', '', key_base) + (year or "")
    fields = [("author", authors), ("title", "{" + title + "}")]
    if etype == "article":
        fields.append(("journal", venue))
    elif etype == "inproceedings":
        fields.append(("booktitle", venue))
    if vol: fields.append(("volume", vol))
    if no: fields.append(("number", no))
    if pages: fields.append(("pages", pages.replace("-", "--")))
    if year: fields.append(("year", year))
    if doi: fields.append(("doi", doi))
    if arxiv and etype == "misc":
        fields.append(("note", "arXiv:" + arxiv.group(1)))
    out = "@%s{%s,\n" % (etype, key)
    out += ",\n".join("  %s = {%s}" % f for f in fields)
    out += "\n}\n"
    return key, out

with open(OUT, "w", encoding="utf-8") as f:
    f.write("% Auto-generated from paper/refs/REFS.md (45 verified entries) by refs2bib.py\n\n")
    seen = {}
    for num, body in entries:
        key, bib = parse(num, body)
        if key in seen:
            seen[key] += 1
            bib = bib.replace("{%s," % key, "{%s%s," % (key, chr(ord('a') + seen[key] - 1)), 1)
        else:
            seen[key] = 1
            # reserve 'a' for the first occurrence if a duplicate appears later
        f.write(bib + "\n")
print(f"wrote {OUT} with {len(entries)} entries")
