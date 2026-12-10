# Tonga: law history in git

<picture>
<source media="(prefers-color-scheme: dark)" srcset="data/effort-dark.svg">
<img alt="Tongan law in this repository: what it holds, changes by the year they took effect, completeness against the official sources, and the correctness of what is held" src="data/effort-light.svg" width="880">
</picture>

The law of Tonga as a git history: one file per provision (a clause of the Constitution, a section of an Act, a regulation or rule of subsidiary legislation, with each law's Parts headings and Schedules in files of their own), one commit per version on the day it took effect, and the Act that made each change as the commit's author. `git blame` names the Act behind every clause; `git log` lists every change to a clause; picking a date gives the text in force that day.

Part of [lexifina/global-law](https://github.com/lexifina/global-law), one git history for every country's law: this is Tonga's national law, which global-law reads at `tonga/national/acts/`.

**What is in it now:** the Constitution and the Criminal Offences Act with their full amendment history; every other Act of the Attorney General's Office catalogue (Evidence Act, Land Act and the rest) in its 1988, 2016 and 2020 Revised Edition texts; the subsidiary legislation the catalogue lists; and the amending Acts since 2020 as enacted. Each law's folder has a `README.md` with its versions, their days and PDFs. Layout and dating rules: [`STRUCTURE.md`](STRUCTURE.md).

The Constitution is in [`constitution/`](constitution/) (`constitution/cl-007.md` is clause 7, Freedom of the press); Acts are in `acts/<year>/<NNNN>-<slug>/` by the Office's item number (the Criminal Offences Act in [`acts/1924/0010-criminal-offences/`](acts/1924/0010-criminal-offences/), `sec-<number>.md`) and subsidiary legislation in `subsidiary/<year>/<NNNN>-<slug>/`.

The text is in English, as the Attorney General's Office prints it in its Revised Editions. The Office also publishes each edition in Tongan, and the Tongan text prevails in a conflict (Interpretation Act, s. 21); it is not part of this record.

## Questions as git commands

| Question | Command |
| --- | --- |
| Every change to clause 7 (Freedom of the press) of the Constitution | `git log -p --word-diff -- constitution/cl-007.md` |
| Which Act wrote each line of clause 7? | `git blame constitution/cl-007.md` |
| Every version of clause 7, with the day each took effect | `git log --format="%h %(trailers:key=In-force,valueonly,separator=) %an" -- constitution/cl-007.md` |
| Clause 7 as in force on 1 January 1990 | `python tools/on.py 1990-01-01 constitution cl-007` |

**Outside git**, we also host this record publicly, for free:

- **[Ask Claude about Tongan law](https://global-law.lexifina.com/v1/try_claude?country=tonga)**: opens Claude with a first question ready.
- **[Ask ChatGPT](https://global-law.lexifina.com/v1/try_chatgpt?country=tonga)**: the same question in ChatGPT.
- **[Search Tongan law on our site](https://lexifina.com/law?country=tonga&q=freedom+of+the+press)**: a search for "freedom of the press", with each provision's text and its versions, no account needed.
- **[Developer REST API](https://global-law.lexifina.com/v1/search_law?query=freedom+of+the+press&jurisdiction=tonga)**: the same search as JSON, with no key. See the [documentation here](https://lexifina.com/api/global-law).

Both assistants read the record through the free Global law connector (MCP, `https://global-law.lexifina.com/mcp`); the first time, the chat gives you the link that adds it. Ask in English.

**Host it yourself easily.** All it takes is git and Python, and the tools run on your machine:

```sh
git clone --depth 1 https://github.com/lexifina/global-law && cd global-law
python3 tools/countries.py add tonga/national/acts
python3 tools/law.py show 2026-01-01 tonga/national/acts/constitution/cl-007.md
```

Opened in Claude Code, Cursor, VS Code or Codex, the clone also starts a local MCP server with the same tools ([MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md)).

## Dates

Each commit is dated at noon, Pacific/Tongatapu, on the day the version took effect, and carries it in its `In-force:` trailer:

- for the 1988 Revised Edition, 31 December 1988, the day it states it was revised to; for the 2016 and 2020 editions, the "Date Commenced" of the Office's legislation history table (31 December 2016, 4 December 2020);
- for a change between editions, the commencement of the Act the later edition's notes name; an Act that gives no day of its own comes into operation on the day of its publication in the Gazette (Interpretation Act, s. 3(1));
- where several Acts changed a provision between two editions, the source gives no text between them: the provision reads "[The source does not give the text in force on this date.]" from the first Act's day to the last's, when the later edition's words arrive (clause 7 from 18 July 1990 to 21 November 2003). [`REPRODUCE.md`](REPRODUCE.md) lists each case.

The first version of each act is the "oldest version available", credited to the publisher, the Attorney General's Office of Tonga, and naming the Acts it already includes. Each later change is credited to the Act that made it (`Act 17 of 2003`); changes no amendment note explains (4 commits, on the 2016 and 2020 edition days) are credited to the publisher as "unexplained".

## How it is checked

- `tools/check_repo.py` reads every version back from git on the day it took effect and on the day before, and compares it with the corpus the repository was built from (its sha256 is in [`data/corpus.sha256`](data/corpus.sha256)). [`REPRODUCE.md`](REPRODUCE.md) does not yet record a run for this build, nor a second build.
- Wording is compared word for word between editions after quotes, dashes and spaces are normalised, so a change of layout alone is not a change.
- For the Constitution and the Criminal Offences Act, the newest version was compared word by word with the 2020 Revised Edition PDF; every word of its body is present. The other laws are each PDF's text layer as published, not yet checked this way.
- History is append-only: no merge commits, no commit dated in the future, and every commit's trailers parse.
- [vulnerabilities/](vulnerabilities/): possible drafting mistakes in this law, found by global-law's detectors and checked by hand. Not run yet.

## What it does not show

- **Amendments since the 2020 Revised Edition applied to the Acts they amend.** The amending Acts are here as enacted, in their own folders; the consolidated texts stop at the 2020 Revised Edition.
- **Changes between editions** for Acts other than the Constitution and the Criminal Offences Act: each edition is one version.
- **Text before the 1988 Revised Edition.** The 1875 Constitution as granted and earlier texts are not online in an official version.
- **Text between editions** where several Acts changed a provision (see Dates).
- **The Tongan text** and case law are not part of this record, nor scanned PDFs with no text layer.

## Sources

| Source | Kind | Past versions | Notes |
| --- | --- | --- | --- |
| [Tongan Legislation](https://www.ago.gov.to/cms/legislation/current-revised-edition/by-title.html) (Attorney General's Office) | Official Revised Editions and legislation history tables | yes, the 1988, 2016 and 2020 Revised Editions | One PDF per act and edition, read from its text layer; editorial notes and endnote markers used only to date and credit changes; retrieved on 28 October and 27 November 2026 |

## Licence

See [`LICENSE`](LICENSE). The Office allows private use and asks commercial users for permission; Lexifina relies instead on the Copyright Act (Cap. 17.05), s. 5(b), under which no official text of a legislative nature is protected by copyright in Tonga. Lexifina's own contributions (the arrangement of the history, the commit messages, the tables and the tools) are CC0 1.0.

No model wrote, translated or corrected legal text, and no model runs at build time; the scripts were written by an AI model under Lexifina's direction (see [`REPRODUCE.md`](REPRODUCE.md)).

## Visualisations

- [visualisations/](visualisations/): charts drawn from this repository. Not drawn yet.

## More

From [lexifina/global-law](https://github.com/lexifina/global-law):

- [FEATURES.md](https://github.com/lexifina/global-law/blob/main/FEATURES.md): every feature, and what every corpus must support (`git blame`, `law.py`, the MCP tools)
- [FAQ.md](https://github.com/lexifina/global-law/blob/main/FAQ.md): questions and answers · [CONTRIBUTING.md](https://github.com/lexifina/global-law/blob/main/CONTRIBUTING.md): proposing changes · [MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md): the MCP server · [REPRODUCE.md](https://github.com/lexifina/global-law/blob/main/REPRODUCE.md): how it was built · [CHANGELOG.md](https://github.com/lexifina/global-law/blob/main/CHANGELOG.md)
- [FRESHNESS.md](https://github.com/lexifina/global-law/blob/main/FRESHNESS.md): how current each corpus is · [Monitoring](https://github.com/lexifina/global-law/tree/main/monitoring): whether updates are running · [WATCHING.md](https://github.com/lexifina/global-law/blob/main/WATCHING.md): how each official source is watched for changes
- [performance/](https://github.com/lexifina/global-law/tree/main/performance): how fast the tools are, measured
- [visualisations/](https://github.com/lexifina/global-law/tree/main/visualisations): charts and bridges across the world's law
- [Vulnerabilities](https://github.com/lexifina/global-law/tree/main/vulnerabilities): mistakes in legislation as published
