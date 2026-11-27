# Structure

| Folder | What it holds |
| --- | --- |
| `constitution/` | The Constitution of Tonga (`cl-007.md` is clause 7) |
| `acts/<year>/<NNNN>-<slug>/` | An Act, filed by the Attorney General's Office item number (year and number), e.g. `acts/1924/0011-evidence-act/`, `acts/1903/0020-land-act/`. Amending Acts since the 2020 Revised Edition are filed the same way, as enacted, e.g. `acts/2024/0011-evidence-amendment-no-2-act-2024/` |
| `subsidiary/<year>/<NNNN>-<slug>/` | Regulations, rules, orders and by-laws, by the Office's item number, e.g. `subsidiary/2021/0044-education-teachers-registration-regulations-2021/` |

Each folder holds one file per provision (`sec-126.md` is section 126, `sec-078a.md` section 78A; `reg-`, `rule-`,
`cl-` for regulations, rules and clauses) and per schedule (`sch.md`, or `sch-1.md`, `sch-2.md` ...), `parts.md` with
the Part and Division headings, and a `README.md` with the Office's legislation history table (every version, its day
and its PDF) and the provision list. No folder holds more than 1,000 entries.

## Dates

Each version is one commit, dated 12:00 Pacific/Tongatapu on the day it took effect, which its `In-force:` trailer
repeats; `In-force-basis:` says where that day comes from:

- `commencement`: the "Date Commenced" the Office's legislation history table gives for that version;
- `revised-edition-1988`, `-2016`, `-2020`: a text the PDF marks as a Revised Edition, dated by the edition's day
  (31 December 1988, 31 December 2016, 4 December 2020) where the table gives only the Act's first commencement;
- `commencement-clause`: an Act as enacted, on the day its own commencement provision gives;
- `gazette-publication`: an Act as enacted that names no day of its own, on the day of its publication in the Gazette
  (the history table's note), when an Act comes into operation under the Interpretation Act (Cap. 1.02), s. 3(1).

Versions before 1970 are dated 1 January 1970 (git cannot store earlier dates), with the real day in the subject and
the `In-force:` trailer. An Act whose commencement is left to a notice, a scan with no text layer, or a version with no
day, is held out. No date in this repository is the day we downloaded anything.
