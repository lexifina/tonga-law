"""Brings constitution/ up to date: the five Acts that amended the Constitution of Tonga after the 2020 Revised Edition.

Run from the repository root with standard-library Python 3.9 or later:

    python tools/constitution/append.py --src DIR            # write the text in force now into constitution/
    python tools/constitution/append.py --src DIR --check    # compare constitution/ in HEAD with the rebuilt text
    python tools/constitution/append.py --src DIR --commit   # make one commit per Act on HEAD, oldest first

What it does:

1. Source. The repository's constitution/ holds the Attorney General's Office 2020 Revised Edition (Cap. 1.01), in
   force from 2020-12-04, which is still the "CURRENT FILE" in the Office's legislation history table for the
   Constitution (item 1988-0002). No later consolidation is published, so the five amending Acts the table lists are
   applied to it. Each Act's PDF is read from DIR, downloaded from ago.gov.to first if it is not there, and checked
   against its sha256 (ACTS below).
2. Text. The PDFs are read with tools/constitution/pdftext.py (their own text layer, no OCR). The body is the text
   between "as follows:" and "Passed by the Legislative Assembly"; running headers, footers and page numbers are
   left out. Every word inserted or deleted is taken from the Act's own quotation marks; the operations (which
   clause, which words, where) are written out below from each section's amending words (OPS). Curly quotes and
   dashes are written in the plain forms the rest of constitution/ uses; each sub-clause or paragraph starts a new
   line, as in the existing files. A new clause gets a new file named like the others (cl-031b.md is clause 31B).
3. Dates. The in-force day of each Act is the "Date Commenced" of the legislation history table, the day the Act was
   published in the Gazette after the King's assent (clauses 56 and 79). Two pairs commenced on the same day; the
   Act whose clause the other one cites goes first (31B before 31C; 89A before the clauses 50 and 92 that cite it).
4. With no option, writes the newest text into constitution/, and constitution/README.md: the builder's table (as
   of README_BASE) with the new clauses and changes added, and a section naming the Acts, their PDFs and sha256.
   --commit makes one commit per Act on HEAD (only if constitution/ in HEAD is not already the rebuilt text).
   Author: the Act, with an address that cannot exist, dated noon Pacific/Tongatapu (+13:00) on its in-force day;
   committer: Lexifina, dated now (one second apart, never before HEAD's committer date). Files are written into git
   with plumbing (hash-object, a temporary index, commit-tree), so the working tree's line-ending settings do not
   matter.
5. --check rebuilds every version and compares constitution/ in HEAD (and its README.md) with the newest, file by
   file.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pdftext  # noqa: E402

BASE = 'https://www.ago.gov.to/cms/images/LEGISLATION/AMENDING/'
COMMITTER = ('Lexifina', 'tonga-law@lexifina.com')
CONSOLIDATED = 'https://www.ago.gov.to/cms/images/LEGISLATION/PRINCIPAL/1988/1988-0002/ConstitutionofTonga.pdf_3.pdf'
HISTORY = 'https://www.ago.gov.to/cms/legislation/current-revised-edition/by-title.html'
# Constitution: Schedule, In-force 2020-12-04: the last commit of the 2020 Revised Edition before these Acts.
BASE_COMMIT = '5a1c79a3c9e005e0f6908a8ec9d1b823f4b2222d'
# Documentation, tables, tools and REPRODUCE.md: the constitution/README.md table these Acts are added to.
README_BASE = '9ac4dc3d4abd94fa49e4bbd7288e5eb468618f1a'
CONSOLIDATED_SHA256 = '197f1dcaf64c3267e589354aafdc2783dae7fac9f4d3b296808d21d45f7004de'
RETRIEVED = '2026-12-10'

# In commencement order. note: the legislation history table's note for the item, as printed there.
ACTS = [
    dict(item='2021-0040', no='Act 10 of 2018', title='Act of Constitution of Tonga (Amendment) Act 2018',
         pdf='2021/2021-0040/ActofConstitutionofTongaAmendmentAct2018.pdf',
         sha256='713e0ce9dae4aeba9922844f57d4d563e9ad737b4cb1bf131e2aafab0e2b45f0',
         passed='2018-09-26', assent='2021-07-29', in_force='2021-08-11',
         note='Gazetted 11 August 2021 GS 229/21 ACT 10/18 31B Ombudsman'),
    dict(item='2021-0038', no='Act 2 of 2021', title='Act of Constitution of Tonga (Amendment) Act 2021',
         pdf='2021/2021-0038/ActofConstitutionofTongaAmendmentAct2021.pdf',
         sha256='d5e9b00853fa6d9aaddc860ce954539c6339d41e6e08e2025f65d74c5f592eb9',
         passed='2021-06-29', assent='2021-07-29', in_force='2021-08-11',
         note='Gazetted 11 August 2021 GS 228/21 ACT 2/21 31 C ‘Atita Seniale'),
    dict(item='2025-0031', no='Act 2 of 2025', title='Constitution of Tonga (Amendment) (No.1) Act 2025',
         pdf='2025/2025-0031/ConstitutionofTongaAmendmentNo.1Act2025.pdf',
         sha256='26a430c7bfd5a6a1e76e08c9f1eaf9595656c2c84906d5dbfd11400cfdd00849',
         passed='2025-04-09', assent='2025-05-22', in_force='2025-05-22',
         note='Act 2 of 2025 GAZ 05/25 22 May 2025'),
    # The Act is printed as "Act 14 of 2020" (numbered in the year it was passed, like Act 10 of 2018); the table's
    # note calls it "Act 14 of 2025".
    dict(item='2025-0062', no='Act 14 of 2020', title='Act of Constitution of Tonga (Amendment) Act 2020',
         pdf='2025/2025-0062/ActofConstitutionofTongaAmendmentAct2020.pdf',
         sha256='96195a5f21e5a2602b1a5dbf662779f32c02a241985bcdc7279bbcce76938a63',
         passed='2020-10-15', assent='2025-12-18', in_force='2025-12-19',
         note='Act 14 of 2025 GAZ_SE 18/25 19 Dec 2025',
         remark='The Act is printed as Act 14 of 2020, numbered in the year it was passed; the table\'s note calls '
                'it Act 14 of 2025.'),
    dict(item='2025-0061', no='Act 24 of 2025', title='Constitution of Tonga (Amendment) Act 2025',
         pdf='2025/2025-0061/ConstitutionofTongaAmendmentAct2025.pdf',
         sha256='d6c3313c4b1af1b06483012bbb65fd4e543b870658363fa83bd8c8dfc011c32b',
         passed='2025-07-28', assent='2025-08-28', in_force='2025-12-19',
         note='Act 24 of 2025 GAZ_SE 18/25 19 Dec 2025'),
]

# Per Act, per section: the operations. q[i] is the i-th quotation of the section, as a list of PDF lines.
OPS = {
    # s.2: inserting immediately after clause 31A the following new clause "31B Ombudsman ..."
    '2021-0040': {2: lambda q: [('new_clause', q[0])]},
    # s.2: inserting immediately after clause 31B the following new clause "31C Auditor General ..."
    '2021-0038': {2: lambda q: [('new_clause', q[0])]},
    '2025-0031': {
        # s.2: deleting the words "together with" in paragraph 1, and replacing it with the word "or"; and adding in
        # paragraph 1, the words "or a pardon and such a declaration" after the word "clause".
        2: lambda q: [('replace_words', 'cl-023', 1, words(q[0]), words(q[1])),
                      ('add_after_word', 'cl-023', 1, words(q[3]), words(q[2]))],
        # s.3: deleting the current sub-clause (2) and replacing it with the following new sub-clause (2) "...";
        # and inserting the following new sub-clause (3) immediately below sub-clause (2) "...".
        3: lambda q: [('replace_sub', 'cl-063', '(2)', paras(q[0])),
                      ('insert_after_sub', 'cl-063', '(2)', paras(q[1]))],
        # s.4: adding "-" after the word "whom"; and deleting the words "an order ... Returning Officer:" and
        # replacing it with the following "(a) ... (b) ...".
        4: lambda q: [('add_after_word', 'cl-065', 1, words(q[1]), words(q[0])),
                      ('replace_words_by_paras', 'cl-065', 1, words(q[2]), paras(q[3]))],
    },
    # s.2: inserting the following new section 89A immediately after section 89 "89A Application of Tongan customs ..."
    '2025-0062': {2: lambda q: [('new_clause', q[0])]},
    '2025-0061': {
        # s.2: Clause 50 ... is amended by inserting the following new sub-clause (2A) "(2A) ...".
        2: lambda q: [('insert_after_sub', 'cl-050', '(2)', paras(q[0]))],
        # s.3: Clause 92 ... is amended by adding the words "and matters relating to Tongan custom according to
        # clause 89A" after the word "titles".
        3: lambda q: [('add_after_word', 'cl-092', 1, words(q[1]), words(q[0]))],
    },
}

MARK = re.compile(r'^\(([0-9]+[A-Z]?|[a-z]{1,4})\)\s')


def plain(s):
    """The repository's plain forms: straight quotes, hyphen-minus for dashes, single spaces."""
    s = s.translate({0x201C: '"', 0x201D: '"', 0x2018: "'", 0x2019: "'", 0x2013: '-', 0x2014: '-', 0xA0: ' '})
    return re.sub(r'\s+', ' ', s).strip()


def words(lines):
    return plain(' '.join(lines))


def paras(lines):
    """Quoted lines -> paragraphs: a line opening with "(2)", "(2A)" or "(a)" starts a new one."""
    out = []
    for ln in lines:
        if not out or MARK.match(ln):
            out.append(ln)
        else:
            out[-1] += ' ' + ln
    return [plain(p) for p in out]


def fetch(src, act):
    path = Path(src) / Path(act['pdf']).name
    if not path.exists():
        req = urllib.request.Request(BASE + act['pdf'], headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())
    data = path.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != act['sha256']:
        sys.exit(f'{path}: sha256 {got}, expected {act["sha256"]}')
    return data


def body_lines(data):
    """The enacted text, one string per printed line."""
    by = defaultdict(list)
    for r in pdftext.read_runs(data):
        if 10.5 <= r[4] <= 12.5:  # body text; headers/footers (9.96), superscripts and the cover letters are not
            by[(r[0], round(r[2]))].append(r)
    lines = []
    for k in sorted(by):
        s, px = '', None
        for r in sorted(by[k], key=lambda r: r[1]):
            if px is not None and r[1] - px > 1.5 and not s.endswith(' ') and not r[5].startswith(' '):
                s += ' '
            s += r[5]
            px = r[3]
        s = re.sub(r'\s+', ' ', s).strip()
        if s and not re.fullmatch(r'(Page \d+ )?Act \d+ of \d{4}( Page \d+)?', s):
            lines.append(s)
    i = next(n for n, s in enumerate(lines) if s.endswith('as follows:'))
    j = next(n for n, s in enumerate(lines) if s.startswith('Passed by the Legislative Assembly'))
    return lines[i + 1:j]


def sections(lines):
    """{section number: [(line, inside a quotation)]}; a section heading is a numbered line outside quotations."""
    out, cur, depth = {}, None, 0
    for ln in lines:
        m = re.fullmatch(r'(\d+) ([A-Z].*)', ln)
        if depth == 0 and m:
            cur = int(m.group(1))
            out[cur] = []
            continue
        out[cur].append(ln)
        depth += ln.count('“') - ln.count('”')
    return out


def quotes(lines):
    """Every quotation of a section, in order, as a list of its lines (the quotation marks left out)."""
    text = '\n'.join(lines)
    return [q.strip().split('\n') for q in re.findall(r'“(.*?)”', text, re.S)]


def para_index(f, marker):
    hits = [i for i, p in enumerate(f) if i > 0 and p.startswith(marker + ' ')]
    assert len(hits) == 1, (marker, hits)
    return hits[0]


def block_end(f, i):
    """The last line of sub-clause f[i]: its own paragraphs (a), (b) ... follow it."""
    while i + 1 < len(f) and re.match(r'^\([a-z]{1,4}\) ', f[i + 1]):
        i += 1
    return i


def one(text, w):
    hits = [m.start() for m in re.finditer(r'(?<![A-Za-z])' + re.escape(w) + r'(?![A-Za-z])', text)]
    assert len(hits) == 1, (w, len(hits))
    return hits[0]


def apply(files, op):
    """files: {name: [heading line, paragraph, ...]} (a heading line '# Clause 23. ...'). Returns the names changed."""
    kind = op[0]
    if kind == 'new_clause':
        lines = op[1]
        m = re.fullmatch(r'(\d+)([A-Z]) (.+)', plain(lines[0]))
        name = f'cl-{int(m.group(1)):03d}{m.group(2).lower()}'
        assert name not in files, name
        files[name] = [f'# Clause {m.group(1)}{m.group(2)}. {m.group(3)}'] + paras(lines[1:])
        return [name]
    name = op[1]
    f = files[name]
    if kind == 'replace_words':
        _, _, i, old, new = op
        k = one(f[i], old)
        f[i] = f[i][:k] + new + f[i][k + len(old):]
    elif kind == 'add_after_word':
        _, _, i, w, add = op
        k = one(f[i], w) + len(w)
        f[i] = f[i][:k] + ' ' + add + f[i][k:]
    elif kind == 'replace_words_by_paras':
        _, _, i, old, new = op
        k = f[i].index(old)
        assert f[i].count(old) == 1
        before, after = f[i][:k].rstrip(), f[i][k + len(old):].strip()
        f[i:i + 1] = [before] + new + ([after] if after else [])
    elif kind == 'replace_sub':
        _, _, marker, new = op
        i = para_index(f, marker)
        f[i:block_end(f, i) + 1] = new
    elif kind == 'insert_after_sub':
        _, _, marker, new = op
        i = block_end(f, para_index(f, marker))
        f[i + 1:i + 1] = new
    else:
        raise ValueError(kind)
    return [name]


def git(repo, *args, env=None, inp=None):
    r = subprocess.run(['git', *args], cwd=repo, capture_output=True, input=inp, env=env)
    if r.returncode:
        sys.exit(f'git {" ".join(args)}: {r.stderr.decode("utf-8", "replace")}')
    return r.stdout.decode('utf-8')


def read_tree(repo, rev):
    """constitution/cl-*.md at rev, as {name: [line, ...]}."""
    out = {}
    for ln in git(repo, 'ls-tree', rev, 'constitution/').splitlines():
        path = ln.split('\t', 1)[1]
        name = Path(path).stem
        if name.startswith('cl-'):
            out[name] = git(repo, 'cat-file', 'blob', f'{rev}:{path}').rstrip('\n').split('\n')
    return out


def versions(src, base):
    """[(act, files after the act, names changed)], oldest first, starting from the 2020 Revised Edition files."""
    files = {k: list(v) for k, v in base.items()}
    out = []
    for act in ACTS:
        secs = sections(body_lines(fetch(src, act)))
        changed = []
        for sec, make in OPS[act['item']].items():
            for op in make(quotes(secs[sec])):
                changed += apply(files, op)
        out.append((act, {k: list(v) for k, v in files.items()}, sorted(set(changed))))
    return out


def clause_label(name):
    m = re.fullmatch(r'cl-0*(\d+)([a-z]?)', name)
    return f'Cl. {m.group(1)}{m.group(2).upper()}'


def message(act, changed, before):
    new = [n for n in changed if n not in before]
    labels = ', '.join(clause_label(n) + (' (new)' if n in new else '') for n in changed)
    head = (f'Constitution: {", ".join(clause_label(n) for n in changed)} ({act["no"]})' if len(changed) <= 5
            else f'Constitution: {len(changed)} provisions ({act["no"]})')
    d = lambda s: time.strftime('%d %B %Y', time.strptime(s, '%Y-%m-%d')).lstrip('0')  # noqa: E731
    body = (f'{act["title"]} ({act["no"]}): passed by the Legislative Assembly {d(act["passed"])}, assented to by the '
            f'King {d(act["assent"])}, in force {d(act["in_force"])}, the "Date Commenced" in the Attorney General\'s '
            f'Office legislation history table (note: "{act["note"]}").' + (' ' + act['remark'] if 'remark' in act else ''))
    how = ('Words from the Act\'s PDF text layer, applied to the 2020 Revised Edition (Cap. 1.01) as amended by the '
           'Acts before it; quotation marks and dashes in the plain forms the other files use.')
    trailers = [f'Law: {act["no"]}', 'Kind: constitution', f'In-force: {act["in_force"]}',
                'In-force-basis: commencement', f'Item: {act["item"]}', 'Words-changed: yes',
                f'Affecting: Constitution {", ".join(clause_label(n) for n in changed)}',
                f'Source: {BASE}{act["pdf"]}']
    return '\n\n'.join([head, wrap(body), f'Constitution, changed: {labels}', wrap(how), '\n'.join(trailers)]) + '\n'


def wrap(s, width=110):
    out, ln = [], ''
    for w in s.split(' '):
        if ln and len(ln) + 1 + len(w) > width:
            out.append(ln)
            ln = w
        else:
            ln = f'{ln} {w}' if ln else w
    return '\n'.join(out + [ln])


def text(lines):
    return '\n'.join(lines) + '\n'


def readme(repo, vs, base, retrieved):
    """constitution/README.md: the table of README_BASE with the Acts' changes, and a section naming the sources."""
    old = git(repo, 'cat-file', 'blob', f'{README_BASE}:constitution/README.md')
    rows, other = {}, []
    for ln in old.rstrip('\n').split('\n'):
        m = re.fullmatch(r'\| (Cl\. \w+|Parts|Schedule) \| \[([\w-]+)\.md\]\(\2\.md\) \| (\d+) \| ([\d-]*) \|', ln)
        if m:
            rows[m.group(2)] = [m.group(1), int(m.group(3)), m.group(4)]
        else:
            other.append(ln)
    for act, _, changed in vs:
        for n in changed:
            r = rows.setdefault(n, [clause_label(n), 0, ''])
            r[1] += 1
            r[2] = act['in_force']
    key = lambda n: (1, n) if not n.startswith('cl-') else (0, n)  # noqa: E731
    count = int(re.search(r'(\d+) versions', other[2]).group(1)) + len(vs)
    head = re.sub(r'\d+ versions', f'{count} versions', other[2])
    head = re.sub(r'latest in force: [\d-]+', f'latest in force: {vs[-1][0]["in_force"]}', head)
    out = other[:2] + [head] + other[3:]
    out = out + [f'| {rows[n][0]} | [{n}.md]({n}.md) | {rows[n][1]} | {rows[n][2]} |' for n in sorted(rows, key=key)]
    last = vs[-1][0]
    out += ['', '## Amendments after the 2020 Revised Edition', '',
            wrap('The Attorney General\'s Office still serves the 2020 Revised Edition (Cap. 1.01), in force from '
                 '2020-12-04, as the current consolidation of the Constitution (item 1988-0002, '
                 f'<{CONSOLIDATED}>, sha256 `{CONSOLIDATED_SHA256}`). The five amending Acts its legislation history '
                 'table lists since then are applied to it, one commit each, in order of commencement, with the '
                 'words of each Act as printed in its official PDF. The text here is the Constitution as amended to '
                 f'the {last["title"]} ({last["no"]}), in force {last["in_force"]}. Retrieved {retrieved} from '
                 f'<{HISTORY}>; `tools/constitution/append.py` rebuilds and checks it.', 120), '',
            '| In force | Act | Clauses | Assented | Source (sha256) |', '| --- | --- | --- | --- | --- |']
    before = set(base)
    for act, files, changed in vs:
        cl = ', '.join(clause_label(n)[4:] + (' (new)' if n not in before else '') for n in changed)
        before |= set(files)
        out.append(f'| {act["in_force"]} | {act["title"]} ({act["no"]}) | {cl} | {act["assent"]} | '
                   f'<{BASE}{act["pdf"]}> (`{act["sha256"]}`) |')
    return '\n'.join(out) + '\n'


def commit_files(repo, parent, files, author, adate, cdate, msg):
    idx = Path(tempfile.mkdtemp()) / 'index'
    env = dict(os.environ, GIT_INDEX_FILE=str(idx))
    git(repo, 'read-tree', parent, env=env)
    for path, data in files.items():
        oid = git(repo, 'hash-object', '-w', '--no-filters', '--stdin', inp=data.encode('utf-8')).strip()
        git(repo, 'update-index', '--add', '--cacheinfo', f'100644,{oid},{path}', env=env)
    tree = git(repo, 'write-tree', env=env).strip()
    env = dict(os.environ, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1], GIT_AUTHOR_DATE=adate,
               GIT_COMMITTER_NAME=COMMITTER[0], GIT_COMMITTER_EMAIL=COMMITTER[1], GIT_COMMITTER_DATE=cdate)
    return git(repo, 'commit-tree', tree, '-p', parent, env=env, inp=msg.encode('utf-8')).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', default='.')
    ap.add_argument('--src', required=True, help='folder for the Acts\' PDFs (downloaded if missing)')
    ap.add_argument('--base', default=BASE_COMMIT, help='a commit whose constitution/ is the 2020 Revised Edition')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    Path(a.src).mkdir(parents=True, exist_ok=True)
    base_files = read_tree(repo, a.base)
    vs = versions(a.src, base_files)
    final = vs[-1][1]
    rd = readme(repo, vs, base_files, RETRIEVED)
    if a.check:
        head = read_tree(repo, 'HEAD')
        ok = sum(1 for k in final if head.get(k) == final[k])
        extra = sorted(set(head) - set(final))
        print(f'{ok}/{len(final)} files match' + (f'; not rebuilt: {extra}' if extra else ''))
        for k in sorted(final):
            if head.get(k) != final[k]:
                print('differs:', k)
        same = git(repo, 'cat-file', 'blob', 'HEAD:constitution/README.md') == rd
        print('constitution/README.md', 'matches' if same else 'differs')
        return 0 if ok == len(final) and not extra and same else 1
    if a.commit:
        if read_tree(repo, 'HEAD') == final:
            print('constitution/ in HEAD is already the text in force; nothing to commit')
            return 0
        parent = git(repo, 'rev-parse', 'HEAD').strip()
        t = max(int(time.time()), int(git(repo, 'log', '-1', '--format=%ct', parent)))
        before = base_files
        for n, (act, files, changed) in enumerate(vs):
            num, year = re.fullmatch(r'Act (\d+) of (\d{4})', act['no']).groups()
            author = (act['no'], f'act-{num}-{year}@ago.gov.to.invalid')
            parent = commit_files(repo, parent, {f'constitution/{k}.md': text(files[k]) for k in changed}, author,
                                  f'{act["in_force"]}T12:00:00+13:00', f'{t + n} +0000',
                                  message(act, changed, before))
            print(parent, act['no'], act['in_force'], ' '.join(changed))
            before = files
        git(repo, 'update-ref', 'HEAD', parent)
        return 0
    for k, v in final.items():
        p = repo / 'constitution' / f'{k}.md'
        if not p.exists() or p.read_bytes().decode('utf-8') != text(v):
            p.write_bytes(text(v).encode('utf-8'))
            print('wrote', p.relative_to(repo).as_posix())
    (repo / 'constitution' / 'README.md').write_bytes(rd.encode('utf-8'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
