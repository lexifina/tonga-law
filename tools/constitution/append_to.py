"""Adds the official Tongan text of the Constitution (revised edition 1988) to constitution/to/.

Run from the repository root with standard-library Python 3.9 or later:

    python tools/constitution/append_to.py --check    # rebuild constitution/to/ from the source text and compare it with HEAD
    python tools/constitution/append_to.py --write    # write constitution/to/ into the working tree
    python tools/constitution/append_to.py --commit   # make the commit on HEAD (plumbing: hash-object, temporary index, commit-tree)

What it does:

1. Source. "Tonga Laws 1988" (Revised Edition), Vahe 2, "Ko e Konisitutone ʻo Tonga": the official Tongan text, a scanned
   edition that incorporates the amendments up to 31 December 1988 (preamble: "ʻi he ʻaho tolungofulu ma taha ʻo e mahina
   ko Tisema, 1988"). It is published as a scanned PDF (26 pages; file to009to.pdf, sha256
   b3079ea590b92ebe6f5c5dea19ec4854fe253d6558eea0481b937c146d4a6398) on WIPO Lex,
   https://www.wipo.int/wipolex/en/legislation/details/5409 . The scan has no usable text layer; the text in
   tools/constitution/to_1988_source.txt was recognised from the page images and then corrected, clause by clause,
   against the images (glottal stop and macrons as printed; printed italics and footnote marks kept).
2. Layout. One file per clause, constitution/to/cl-NNN.md (same numbers as the files of the English text), a heading
   "# Kupu N. <heading from the printed contents list>" and the clause text, one paragraph per line; the amendment
   citations printed in italics after a clause are kept in italics; footnotes follow the clause that carries their
   mark. parts.md lists the Konga (parts) and sub-headings with the clause each stands before; preamble.md holds the
   printed preamble; README.md describes the text.
3. The 2010 Tongan amending Acts. Three Acts of 2010 that amended the Constitution exist in Tongan as PDFs with a text
   layer on PacLII (Lao Fika 14 ʻo e 2010, Lao Fika 39 ʻo e 2010 and Lao Fika 20 ʻo e 2010); they are read from the
   Internet Archive's copies listed in tools/constitution/to_2010_acts_source.txt (with each PDF's sha256). Their text
   layer was extracted, the running headers and page footers were left out, and the glottal stop and quotation
   marks were written in the forms used above; the result is kept in that file and written to
   constitution/to/amendments/<date>-lao-fika-<number>-2010.md, one commit per Act, in order of date.
4. Commit. Author: the edition, with an address that cannot exist, dated noon Pacific/Tongatapu (+13:00) on 1988-12-31;
   committer: Lexifina, dated now and never before HEAD's committer date. Only constitution/to/ and tools/constitution/
   are touched.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import time

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "to_1988_source.txt")
ACTS_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "to_2010_acts_source.txt")
SOURCE_URL = "https://www.wipo.int/wipolex/en/legislation/details/5409"
IN_FORCE = "1988-12-31"
UNPUBLISHED_MARK = {85, 91, 92}
UNPUBLISHED_NOTE = "Naʻe teʻeki fakahoko ʻi he ʻaho 31 Tisema 1988."


def esc(s):
    return s.replace("*", "\\*")


def italic_markup(s):
    s = s.replace("<i>", "\x01").replace("</i>", "\x02")
    s = esc(s)
    return s.replace("\x01", "*").replace("\x02", "*")


def parse(path=SRC):
    t = open(path, encoding="utf8").read()
    tt, bb = t.split("[body]\n")
    titles, parts = {}, []
    for l in tt.split("\n")[1:]:
        if not l:
            continue
        if l.startswith("@"):
            parts.append([l, None])
        else:
            n, ti = l.split("|", 1)
            titles[int(n)] = ti
            if parts and parts[-1][1] is None:
                parts[-1][1] = int(n)
    clauses, cur, nxt = {}, None, 1
    preamble, pfn = None, []
    for l in bb.rstrip("\n").split("\n"):
        if l.startswith("@PREAMBLE "):
            preamble = l[len("@PREAMBLE "):]
            cur = "pre"
            continue
        m = re.match(r"^(\d+)\. (.*)$", l)
        if m and int(m.group(1)) == nxt:
            cur = nxt
            clauses[cur] = [m.group(2)]
            nxt += 1
            continue
        if l.startswith("@FN "):
            (pfn if cur == "pre" else clauses[cur]).append(l)
            continue
        if cur in (None, "pre"):
            continue
        clauses[cur].append(l)
    return titles, parts, clauses, preamble, pfn


def render(titles, parts, clauses, preamble, pfn):
    files = {}
    for n in range(1, 116):
        out = ["# Kupu %d. %s%s" % (n, esc(titles[n]), "\\*" if n in UNPUBLISHED_MARK else "")]
        notes = []
        for l in clauses[n]:
            if l.startswith("~"):
                out.append("*" + esc(l[1:]) + "*")
            elif l.startswith("@FN "):
                notes.append(esc(l[4:]))
            else:
                out.append(italic_markup(l))
        if n in UNPUBLISHED_MARK:
            notes.append("\\* " + UNPUBLISHED_NOTE)
        files["cl-%03d.md" % n] = "\n".join(out + notes) + "\n"
    pl = ["# Parts"]
    for h, before in parts:
        h = h[1:]
        if h.startswith("SUB "):
            h = "  " + h[4:].replace("Falea Alea", "Fale Alea")
        else:
            h = h.replace(".—", " - ")
        pl.append("%s [before %d]" % (h, before))
    files["parts.md"] = "\n".join(pl) + "\n"
    files["preamble.md"] = "\n".join(
        ["# Vahe 2. Ko e Konisitutone ʻo Tonga", "*" + esc(preamble) + "*"] + [esc(x[4:]) for x in pfn]) + "\n"
    return files


README = """# Konisitutone ʻo Tonga (Tongan text)

The official Tongan text of the Constitution of Tonga, revised edition 1988 ("Tonga Laws 1988", Vahe 2, Ko e Konisitutone
ʻo Tonga), in force from 1988-12-31. It incorporates the amendments up to 31 December 1988; later amendments are not
reflected. Current text: English, in [../](../).

- Language: Tongan (to). Kind: constitution, official text as published in the revised edition.
- Source: scanned edition of "Tonga Laws 1988", Vahe 2, 26 pages (file to009to.pdf, sha256 `{sha}`), published on
  WIPO Lex: <{url}>. The scan has no text layer; the text was recognised from the page images and corrected clause by
  clause against the images (115 of 115 clauses and the preamble checked). The glottal stop is written ʻ and the
  macrons and acute accents are those printed in the edition.
- Files: `cl-001.md` to `cl-115.md` (Kupu 1 to 115, numbered like the English files), `parts.md` (Konga I to III and
  the sub-headings, with the clause each stands before), `preamble.md` (printed preamble and its footnote). The
  heading of each file is the one in the printed contents list. The italic lines after a clause are the amendment
  notes printed in the edition (for example the Acts that changed it); footnotes follow the clause that carries
  their mark.
- Clauses 25 and 26 are printed as `TAMATEʻI` (repealed). Clauses 85, 91 and 92 carry the printed footnote that they
  were not yet in operation on 31 December 1988; the italic sentence in clause 50 is printed in italics in the
  edition and is kept in italics.
- The copy of the edition that was scanned carries hand-written marks on pages 5, 14, 21 and 22 (strike-throughs in
  clauses 90 and 91; margin notes and insertions near clauses 7, 50, 90, 91, 92 and 93). They are not part of the
  printed text and are not reproduced; the printed words under them, including the struck passages, are transcribed.
- Compared with the English text held for 1988-12-31 (`../`, 111 clauses), this edition has all 115 clauses, 1 to
  115; the English version of that date has no files for clauses 85, 87, 92 and 95. It has no clauses 29A, 31A-31C,
  50A, 50B, 83A-83C, 86A, 89A or 103A and no schedule; those were added later.
- Rebuild and check: `python tools/constitution/append_to.py --check` (source text: `tools/constitution/to_1988_source.txt`).
"""


def build():
    titles, parts, clauses, preamble, pfn = parse()
    files = render(titles, parts, clauses, preamble, pfn)
    files["README.md"] = README.format(sha="b3079ea590b92ebe6f5c5dea19ec4854fe253d6558eea0481b937c146d4a6398", url=SOURCE_URL)
    return files


def parse_acts(path=ACTS_SRC):
    acts = []
    for blk in open(path, encoding="utf8").read().split("[act] ")[1:]:
        lines = blk.rstrip("\n").split("\n")
        date, num, title, archive, original, sha = lines[0].split("|")
        body = ["# Lao Fika %s ʻo e 2010 — %s" % (num, title)] + [esc(l) for l in lines[1:]]
        acts.append({"date": date, "num": num, "title": title, "archive": archive, "original": original,
                     "sha": sha, "name": "amendments/%s-lao-fika-%s-2010.md" % (date, num),
                     "text": "\n".join(body) + "\n"})
    return acts


ACTS_README = """
## The 2010 amending Acts (Tongan)

`amendments/` holds the three Acts of 2010 that amended the Constitution, in Tongan, from the PDFs published on PacLII
(read from the Internet Archive's copies; the PDFs have a text layer, from which the text was taken; running headers
and page footers are left out, and the glottal stop and quotation marks are written as above). They are separate
files: the files in this folder are the 1988 text, which is not amended by them.

{rows}
"""


def readme_with_acts(files, acts):
    rows = "\n".join("- [`%s`](%s): Lao Fika %s ʻo e 2010, %s; assent and in force %s. PDF: <%s> (copy: <%s>), sha256 `%s`."
                     % (a["name"], a["name"], a["num"], a["title"], a["date"], a["original"], a["archive"], a["sha"])
                     for a in acts)
    return files["README.md"] + ACTS_README.format(rows=rows)


def git(*a, env=None, inp=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(["git"] + list(a), capture_output=True, env=e, input=inp)
    if r.returncode:
        sys.exit("git %s failed: %s" % (" ".join(a), r.stderr.decode("utf8", "replace")))
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--commit", action="store_true")
    a = ap.parse_args()
    files = build()
    acts = parse_acts()
    allfiles = dict(files)
    for ac in acts:
        allfiles[ac["name"]] = ac["text"]
    allfiles["README.md"] = readme_with_acts(files, acts)
    if a.write:
        os.makedirs("constitution/to/amendments", exist_ok=True)
        for k, v in allfiles.items():
            open("constitution/to/" + k, "w", encoding="utf8", newline="\n").write(v)
        print("wrote", len(allfiles), "files")
    if a.check:
        bad = 0
        for k, v in allfiles.items():
            got = subprocess.run(["git", "show", "HEAD:constitution/to/" + k], capture_output=True).stdout.decode("utf8", "replace")
            if got != v:
                bad += 1
                print("DIFF", k)
        print("%d/%d files match HEAD" % (len(allfiles) - bad, len(allfiles)))
        sys.exit(1 if bad else 0)
    if a.commit:
        head = git("rev-parse", "HEAD").decode().strip()
        hc = int(git("log", "-1", "--format=%ct", head).decode())
        idx = os.path.join(git("rev-parse", "--git-dir").decode().strip(), "tmp-index-to")
        env = {"GIT_INDEX_FILE": idx}
        now = max(int(time.time()), hc + 1)

        def make(parent, adds, message, author, email, adate):
            if os.path.exists(idx):
                os.remove(idx)
            git("read-tree", parent, env=env)
            for path, content in adds:
                h = git("hash-object", "-w", "--stdin", inp=content).decode().strip()
                git("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (h, path), env=env)
            tree = git("write-tree", env=env).decode().strip()
            nonlocal now
            now += 1
            env2 = {"GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": adate,
                    "GIT_COMMITTER_NAME": "Lexifina", "GIT_COMMITTER_EMAIL": "tonga-law@lexifina.com",
                    "GIT_COMMITTER_DATE": "%d +0000" % now}
            return git("commit-tree", tree, "-p", parent, env=env2, inp=message.encode("utf8")).decode().strip()

        base = [("constitution/to/" + k, v.encode("utf8")) for k, v in files.items()]
        base += [("tools/constitution/" + p, open(os.path.join(os.path.dirname(SRC), p), "rb").read())
                 for p in ("append_to.py", "to_1988_source.txt", "to_2010_acts_source.txt")]
        msg = (
            "Constitution (Tongan text): official text, revised edition 1988\n\n"
            "Official Tongan text of the Constitution of Tonga, \"Tonga Laws 1988\" (Revised Edition), Vahe 2, Ko e Konisitutone\n"
            "ʻo Tonga, incorporating the amendments to 31 December 1988; later amendments are not reflected. Held as\n"
            "constitution/to/, one file per clause (115), with parts.md, preamble.md and README.md. Recognised from the\n"
            "scanned edition and corrected clause by clause against the page images.\n\n"
            "tools/constitution/append_to.py rebuilds the files from tools/constitution/to_1988_source.txt.\n\n"
            "Kind: constitution\nIn-force: %s\nSource: %s\n" % (IN_FORCE, SOURCE_URL))
        c = make(head, base, msg, "Tonga Laws 1988 (Revised Edition), Vahe 2", "tl-1988-vahe-2@ago.gov.to.invalid",
                 "%s 12:00:00 +1300" % IN_FORCE)
        print(c)
        for n, ac in enumerate(acts):
            adds = [("constitution/to/" + ac["name"], ac["text"].encode("utf8"))]
            if n == len(acts) - 1:
                adds.append(("constitution/to/README.md", allfiles["README.md"].encode("utf8")))
                adds += [("tools/constitution/" + p, open(os.path.join(os.path.dirname(SRC), p), "rb").read())
                         for p in ("append_to.py", "to_1988_source.txt", "to_2010_acts_source.txt")]
            msg = (
                "Constitution (Tongan text): Lao Fika %(num)s ʻo e 2010, in force %(date)s\n\n"
                "%(title)s (Lao Fika %(num)s ʻo e 2010), the amending Act in Tongan, from the PDF published on PacLII\n"
                "(Internet Archive copy). Text from the PDF's text layer; running headers and page footers left out.\n"
                "Held as constitution/to/%(name)s, separate from the 1988 text.\n\n"
                "Law: Act %(num)s of 2010\nKind: amendment\nIn-force: %(date)s\nSource: %(archive)s\n" % ac)
            c = make(c, adds, msg, "Act %s of 2010" % ac["num"], "act-%s-2010@ago.gov.to.invalid" % ac["num"],
                     "%s 12:00:00 +1300" % ac["date"])
            print(c)


if __name__ == "__main__":
    main()
