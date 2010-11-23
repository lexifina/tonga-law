# Konisitutone ʻo Tonga (Tongan text)

The official Tongan text of the Constitution of Tonga, revised edition 1988 ("Tonga Laws 1988", Vahe 2, Ko e Konisitutone
ʻo Tonga), in force from 1988-12-31. It incorporates the amendments up to 31 December 1988; later amendments are not
reflected. Current text: English, in [../](../).

- Language: Tongan (to). Kind: constitution, official text as published in the revised edition.
- Source: scanned edition of "Tonga Laws 1988", Vahe 2, 26 pages (file to009to.pdf, sha256 `b3079ea590b92ebe6f5c5dea19ec4854fe253d6558eea0481b937c146d4a6398`), published on
  WIPO Lex: <https://www.wipo.int/wipolex/en/legislation/details/5409>. The scan has no text layer; the text was recognised from the page images and corrected clause by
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

## The 2010 amending Acts (Tongan)

`amendments/` holds the three Acts of 2010 that amended the Constitution, in Tongan, from the PDFs published on PacLII
(read from the Internet Archive's copies; the PDFs have a text layer, from which the text was taken; running headers
and page footers are left out, and the glottal stop and quotation marks are written as above). They are separate
files: the files in this folder are the 1988 text, which is not amended by them.

- [`amendments/2010-05-06-lao-fika-14-2010.md`](amendments/2010-05-06-lao-fika-14-2010.md): Lao Fika 14 ʻo e 2010, Lao (Fakatonutonu) ki he Lao ʻo e Konisitutone ʻo Tonga 2010; assent and in force 2010-05-06. PDF: <http://www.paclii.org/to/legis/num_act/lkhlekt2010470.pdf> (copy: <http://web.archive.org/web/20220707220220id_/http://www.paclii.org/to/legis/num_act/lkhlekt2010470.pdf>), sha256 `cd1f082f43dd4ed4d4cd60f7b3e15b3b3e5cabbdea58744f50ec60450ebca770`.
- [`amendments/2010-09-24-lao-fika-39-2010.md`](amendments/2010-09-24-lao-fika-39-2010.md): Lao Fika 39 ʻo e 2010, Lao (Fakatonutonu) (Fika 3) ki he Lao ʻo e Konisitutone ʻo Tonga 2010; assent and in force 2010-09-24. PDF: <http://www.paclii.org/to/legis/num_act/l3khlekt2010493.pdf> (copy: <http://web.archive.org/web/20220708032801id_/http://www.paclii.org/to/legis/num_act/l3khlekt2010493.pdf>), sha256 `2a647792d3de98abf45d8f430aac68848440bca5e28b3ac41d2e68bdbeea0cb5`.
- [`amendments/2010-11-24-lao-fika-20-2010.md`](amendments/2010-11-24-lao-fika-20-2010.md): Lao Fika 20 ʻo e 2010, Lao (Fakatonutonu) (Fika 2) ki he Lao ʻo e Konisitutone ʻo Tonga 2010; assent and in force 2010-11-24. PDF: <https://www.paclii.org/to/legis/num_act/l2khlekt2010493.pdf> (copy: <http://web.archive.org/web/20241213180429id_/https://www.paclii.org/to/legis/num_act/l2khlekt2010493.pdf>), sha256 `1a6bcd6e5ec0c408f05a981ab1d096c3d2f4c901faeb9ea2a7d21f3ded2bb79e`.
