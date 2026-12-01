# Requirements: the knowledge export for isvara.io

What Agent E2 publishes for isvara.io's search, citations, quiz, exam and tools, and how it is tested. The Book on isvara.io is the author's Word book; the export gives it only the author's technical notes, copied as they are (DESIGN-3). The export is contract C4, knowledge content for isvara.io; its shape and its check are in the workspace's [knowledge-export.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/requirements/knowledge-export.md). Every requirement here belongs to milestone M4 in the workspace's [ROADMAP.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/ROADMAP.md). IDs are explained in the [glossary](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/glossary.md).

### R-E2-027 The export holds every knowledge file and the notes for isvara.io's Book

Why: isvara.io's search, its citations to knowledge files, its quiz and exam and its tools read the export, so a field the export lacks is missing from all of them. The author's notes that join isvara.io's Book travel in the same export, so isvara.io reads agent-e2 through one checked path and at one commit.

Source: DESIGN-37 (the notes in `human-knowledge/`); Q-WS-41 (the recommendation of one record per published file; the author asked to review the change first, in the [before and after](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/isvara-before-and-after.md)); [DESIGN-3](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/system.md); [SCOPE-9](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md); the author, 2026-11-30 ("include files from … include-for-isvara as you deem necessary", the folder that is now [`human-knowledge/notes/`](../../human-knowledge/notes)); [CONSTRAINT-11](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md).

- Given agent-e2 at one commit
- When the export tool runs
- Then it writes one record per knowledge file under `ai-knowledge/`: its ID, title, sections with their text, misconceptions, the tags `retriever_guide`, `technology`, `pillar`, `product`, `object`, `layer` and `metric_class`, its `related` and `internal_derive` files, its images with their tags, its `source.path`, the catalog rows it cites, a fingerprint of its text and the date it last changed
- And it writes the catalog, the glossary and the `user-terms` rows
- And it copies every file of [`human-knowledge/`](../../human-knowledge) but its README byte for byte, with each `evidence/` file a copied note names, and writes one record per copied file: its name, a fingerprint of its content and the date it last changed
- And it copies no file of [`project/sources/`](../sources) other than that evidence
- And it records the commit it was written from

Test scenarios:
- T-E2-027a (anywhere, automated by a unit test of the export tool, to write): every Markdown file under `ai-knowledge/` has one record with every field; a fixture file changed by one word gets a new fingerprint.
- T-E2-027b (anywhere, the same test): every `related`, `internal_derive` and image path of every record resolves to a record or an image file of the export.
- T-E2-027c (anywhere, the same test): every file of [`human-knowledge/`](../../human-knowledge) is in the export with the same bytes and one record; a fixture note changed by one word gets a new fingerprint; a fixture file placed in [`project/sources/`](../sources) or [`project/sources/future/`](../sources/future) is absent from the export.

### R-E2-028 KNOWLEDGE-ENGINEERING.md holds the knowledge model

Why: Agent E2's knowledge is organised in KNOWLEDGE-ENGINEERING.md, so the model that isvara.io and the coverage table use must be there too.

Source: [SCOPE-16](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md) (adding the knowledge model to agent-e2's KNOWLEDGE-ENGINEERING.md stays in release 1.0); [SCOPE-9](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md).

- Given the workspace's [knowledge model](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/knowledge-model.md)
- When a session reads agent-e2's [KNOWLEDGE-ENGINEERING.md](https://github.com/e1-rahabok/agent-e2/blob/main/KNOWLEDGE-ENGINEERING.md)
- Then it finds the three learning paths and the tags each comes from, the four lenses as a completeness check with the form that serves each lens, and the Day 2 boundary
- And the forms deferred by SCOPE-16 (workload footprints, investigations over several steps, "At large scale" notes) are named as after release 1.0

Test scenarios:
- T-E2-028a (anywhere, automated by agent-e2's rules check, extended): KNOWLEDGE-ENGINEERING.md names each value of `retriever_guide` under one lens, as the knowledge model maps them (how-it-works; metric-meaning; what-to-set, health-check and decision-tree; troubleshooting), except `term-meaning`, the glossary, which serves search; a form under no lens fails.
