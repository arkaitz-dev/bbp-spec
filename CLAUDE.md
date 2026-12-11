# bbp-spec

The BBP (Basque Binary Protocol) specification: `bbp-spec.md`, a single Markdown document, with `README.md` as its overview. `tables/han-rank-v1.txt` and `tools/han-rank` hold the frozen Han rank table and its generator (§5.6, Appendix K). There is no code to build or test: a change is verified by recomputing every hex value and test vector it touches, checking that each § reference resolves to a heading, and reading the result back.

## Conventions

- **One revision per branch** (`spec/rNN-<topic>`), one commit per unit of work, Conventional Commits (`docs(spec): …`).
- **Every revision** bumps the version string, both in `bbp-spec.md` (the `**Version:**` line) and in `README.md`, and adds a new `### Changelog (rNN−1 → rNN)` table at the top of Appendix J. Each row has an ID, a change, the sections touched, and a description. Rows marked NORMATIVE, ARCHITECTURE or SEMANTICS SHIFT name the author decision behind them.
- Older changelog rows and Appendix B are historical. Do not edit them to match newer text.
- Design decisions belong to the author. Raise them **one at a time, in prose, with full context**, never as multiple-choice menus.

## Active work

As of 2026-12-11, **r44 is merged** (master b4e9359), and no branch is open. The next session starts from the deferred defects of the spec. In proposed order:

1. Per-lemma metadata that assumed a lexical dictionary.
2. The LANG_* and SCI_CHEMISTRY identity, which sits in FEATURES.
3. An Appendix B rewrite.
4. Leftovers from the profile era.
5. Smaller items:
   - the sentence-end selector, which has three names;
   - the dictionary-era example lemmas in §8.4.2 and §15.4.0.4.

Three r44 choices are still to be confirmed with the author:

- the Phase C data flow;
- the targets in the wave-2 row of §15.8;
- the Scorecard rows of §15.9, retargeted from Finnish to Hungarian.

Details, and the reasons behind each decision, are in the Claude project memory: `resume-point`, `spec-internal-inconsistencies` and `chinese-pivot-translation`.
