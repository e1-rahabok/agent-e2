# Requirements: the knowledge export for isvara.io

What Agent E2 publishes for isvara.io's search, citations, quiz and tools, and how it is tested. The Book on isvara.io is the author's Word book; the export gives it only the author's technical notes, copied as they are (DESIGN-3). The export is contract C4, knowledge content for isvara.io; its shape and its check are in the workspace's [knowledge-export.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/requirements/knowledge-export.md). Every requirement here belongs to milestone M4 in the workspace's [ROADMAP.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/ROADMAP.md). IDs are explained in the [glossary](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/glossary.md).

### R-E2-027 The export holds every knowledge file and the notes for isvara.io's Book

Why: isvara.io's search, its citations to knowledge files, its quiz and its tools read the export, so a field the export lacks is missing from all of them. The author's notes that join isvara.io's Book travel in the same export, so isvara.io reads agent-e2 through one checked path and at one commit.

Source: DESIGN-37 (the notes in `human-knowledge/`); Q-WS-41 (the recommendation of one record per published file; the author asked to review the change first, in the [before and after](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/isvara-before-and-after.md)); [DESIGN-3](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/system.md); [SCOPE-9](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md); the author, 2026-11-30 ("include files from … include-for-isvara as you deem necessary", the folder that is now [`human-knowledge/notes/`](../../human-knowledge/notes)); [CONSTRAINT-11](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md).

- Given agent-e2 at one commit
- When the export tool runs
- Then it writes one record per knowledge file under `ai-knowledge/`: its ID, title, sections with their text, misconceptions, the tags `retriever_guide`, `technology`, `pillar`, `product`, `object`, `layer` and `metric_class`, its `related` and `internal_derive` files, its images with their tags, its `source.path`, the catalog rows it cites, a fingerprint of its text and the date it last changed
- And it writes the catalog, the glossary and the `user-terms` rows
- And it copies every file of [`human-knowledge/`](../../human-knowledge) but its README byte for byte, with each `evidence/` file a copied note names, and writes one record per copied file: its name, a fingerprint of its content and the date it last changed
- And it copies no file of [`project/sources/`](../sources) other than that evidence
- And it records the commit it was written from

Test scenarios:
- T-E2-027a (anywhere, automated by [`project/tools/test_knowledge_export.py`](../tools/test_knowledge_export.py)): every Markdown file under `ai-knowledge/` has one record with every field; a fixture file changed by one word gets a new fingerprint.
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

### R-E2-033 Agent E2 converts the author's Word books to text each week

Why: isvara.io's Book is the author's Word book, so the text must follow each new edition without hand work, and the conversion sits beside the notes and the export so that isvara.io reads one checked path (DESIGN-37). A conversion that drifted from the Word file would show the reader a table that the author never wrote.

Source: DESIGN-37 (the book conversion moves from isvara to Agent E2); R-CONTENT-016 and R-CONTENT-002 in isvara's [content.md](https://github.com/e1-rahabok/isvara/blob/main/requirements/content.md); Q-WS-142 (the Book's text is the author's Word book); CONSTRAINT-11 in the workspace's [brief](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md).

- Given the author's five Word books in the media store, read with no token
- When the weekly refresh [`refresh-books.yml`](../../.github/workflows/refresh-books.yml) runs, or runs on demand
- Then it fetches each Word file, compares its fingerprint with [`books-version.json`](../../human-knowledge/books/books-version.json), and opens one pull request holding the conversion only when a fingerprint changed
- And the conversion ([`book_conversion.py`](../tools/book_conversion.py), [`table_headers.py`](../tools/table_headers.py), [`table_alignment.py`](../tools/table_alignment.py), [`table_merges.py`](../tools/table_merges.py)) writes `human-knowledge/books/<book>.md`, and each table keeps the header, alignment, bold and merged cells that the Word file has
- And a table's first row is a header when the author's Word file styles it as one: every paragraph with text in that row has the paragraph style Table heading, or the table style bolds its first row
- And a label that Word merges down several rows is one cell with a `rowspan` and the empty cells below it are gone; a table whose shape differs from its Word twin is left as it is and named
- And the run stops when a chapter named in the converter lost its heading, so the page of that chapter is never lost silently
- And the figures are written to a folder that git ignores and reach the media store from the author's laptop (R-DEPLOY-005 in isvara's [deployment.md](https://github.com/e1-rahabok/isvara/blob/main/requirements/deployment.md))

Test scenarios:
- T-E2-033a (anywhere, automated by [`project/tools/test_table_alignment.py`](../tools/test_table_alignment.py) and by `python3 project/tools/table_alignment.py --report`, run by QA itself with the five Word files in `Books/`): every pairable table cell matches Word for alignment and bold; the report exits 1 for a stale edition and for one differing cell, and names each.
- T-E2-033d (anywhere, automated by [`project/tools/test_table_merges.py`](../tools/test_table_merges.py) and by `python3 project/tools/table_merges.py --report`, run by QA itself with the five Word files in `Books/`): a fixture Word table with a three-row merged label becomes one cell with `rowspan="3"`; a horizontally merged cell that pandoc spread over empty cells folds back into a `colspan`; a table whose merged cell below holds text is left alone; the report exits 1 while a merge is pending.
- T-E2-033e (anywhere, automated by [`project/tools/test_table_merges.py`](../tools/test_table_merges.py)): a fixture whose first row has the paragraph style Table heading is a header row; the same table with the style Table content is not.
- T-E2-033b (anywhere, manual by QA, once, at the move): the converter's output for the five Word files equals the five files of isvara's Book before the move, byte for byte.
- T-E2-033c (anywhere, manual by QA after the merge, on GitHub): `refresh-books.yml` run on demand with unchanged Word files opens no pull request.

### R-E2-036 The export carries the short Level 4 benchmark questions

Why: isvara.io's quiz and daily question use Agent E2's own questions as they are written, so that no second set of questions exists to drift or to write. The benchmark is an AI benchmark with no prize, so publishing its questions and keys costs it nothing the author wants kept (the author, 2026-12-02: "Even if VMware Admin knows the answer, he is only cheating himself. There is no prize here.").

Source: SCOPE-10; the author, 2026-12-02 ("pick Level 400 but short, as human can't read long questions"; quiz uses Agent E2's Level 4 questions, short ones); R-E2-027 (what the export carries); contract C4; the author, 2026-12-02 12:06 UTC, tapping "Derive from file" on the decision card: How does a quiz question get its topic and lens? (`main_knowledge` gives isvara.io the topic and the lens of a question, R-PRACTICE-002 and R-PRACTICE-004 in isvara's practice.md). This is step 1 of a contract change (the new field is added; no consumer is moved yet).

- Given the files of [`benchmark/questions/`](../../benchmark/questions) whose name starts with `L4-`
- When the export is built
- Then it holds, for each of them, the file's text unchanged, its identifier (the file name without `.md`), the knowledge files listed under `knowledge:` in its metadata with their fingerprints, `main_knowledge` (the id under `knowledge_main:` in its metadata, the one file the question is about; the first id of `knowledge:` when `knowledge_main:` is absent; absent when the question cites no file), its number of options, its number of correct options, its number of attachments (the entries of `attachments:` in its metadata, charts and tables that the text does not hold), the word count of its scenario and question, and the word count of its longest option
- And the word count of the scenario and question is the number of whitespace-separated words of the `## Prompt` section without the lettered option lines, with the markdown list markers (`-`, `*`) and the title not counted; an option's count is the words after its letter
- And a question without a `knowledge:` list is exported marked as citing no file, and isvara.io leaves it out of the quiz
- And the benchmark runner reads the same files as before and changes no score

Test scenarios:
- T-E2-036a (anywhere, automated by agent-e2's export test, to write): with a fixture folder of three Level 4 questions, one with a 120-word scenario, the export lists three with the counts by the rule above, and holds each file's text byte for byte.
- T-E2-036b (anywhere, automated by the same test): a fixture question without a `knowledge:` list is exported marked as citing no file; a fixture whose `knowledge:` names a missing file fails the export and names the question.
- T-E2-036c (anywhere, automated by the same test): a fixture whose prompt has 71 words once the list markers and the lettered options are left out counts 71, not more.
- T-E2-036d (anywhere, automated by the same test): a fixture question with two entries under `attachments:` is exported with an attachment count of 2, and one with `attachments: []` with 0.
- T-E2-036e (anywhere, automated by the same test, to write): a fixture with `knowledge_main:` set to its second listed file exports `main_knowledge` equal to that file; a fixture without `knowledge_main:` exports the first listed id; a fixture that cites no file exports no `main_knowledge`; a fixture whose `knowledge_main:` is not in its `knowledge:` list fails the export and names the question.

### R-E2-037 Agent E2 holds the method of cost and price, and the rows the calculator reads

Why: isvara.io's TCO calculator may hold no number or method of its own (DESIGN-2). The knowledge base has the price of each class and the licence rule in prose, and has no catalog row for them and no file for how a cost per VM is built, so the tool would have to keep its own copy.

Source: SCOPE-9 (revised); DESIGN-2; the author, 2026-12-06 ("Add it back"; the calculator's requirements R-TOOL-011 to R-TOOL-014 in isvara's [tools.md](https://github.com/e1-rahabok/isvara/blob/main/requirements/tools.md); [round 8](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/author-input/interview-round-8.md), section The Cost and Price calculator comes back, as a guided flow, and is named the TCO calculator); R-CONTENT-001; the author's workbook `Cost and Price calculator.xlsx` (isvara, `build/website/site-logic/calculators/workbooks/`), sheets Approach, Total Budget, Savings, Unit Cost and VM Price; [`sp5-framework/concepts/class-of-service`](../../ai-knowledge/sp5-framework/concepts/class-of-service.md) (price of each class); [`sp5-framework/capacity/host-spec-from-class-of-service`](../../ai-knowledge/sp5-framework/capacity/host-spec-from-class-of-service.md) (the licence rule, Broadcom KB 313548).

Milestone: M6 in the workspace's ROADMAP.md.

- Given the catalog and the knowledge files
- When the export is built
- Then [`ai-knowledge/catalog/thresholds-capacity.yaml`](../../ai-knowledge/catalog/thresholds-capacity.yaml) holds four new rows for the calculator, with the ids `class-price-gold`, `class-price-silver`, `class-price-bronze` and `vcf-minimum-cores-per-cpu`: the price of Gold, of Silver and of Bronze relative to Gold (1.00, 0.50 and 0.33), and the licence minimum of 16 cores for each CPU, each with its `kb:` file and its source
- And a new knowledge file `sp5-framework/concepts/cost-and-price.md`, status draft, states the method in Level 400 words: cost is what IT spends on infrastructure and price is what it charges a tenant; the public cloud price is the ceiling, and customers usually aim at half of it; a cost per VM follows from the VMs a host holds (so from overcommit and the capacity limits) and from the cost of the host over its years; a price must exceed its cost but is set by the market and the class; a saving is potential, per year and on the total, and no return on investment; and the list of what a comparison leaves out
- And the file holds no price of a vendor and no figure of the workbook: the workbook's example figures stay in isvara's calculator as labelled examples, and the file says that a price is an input the reader supplies
- And the file links to the class of service, the host specification, the overcommit and the IaaS business files, and each of those links back (`related`), so the retrieval finds the method from a question about cost per VM
- And the export carries the four rows and the file like any other

Test scenarios:
- T-E2-037a (anywhere, automated by `python3 project/tools/rules_check.py`, which must report 0 problems): the four rows exist with their `kb:` files, and the new file passes the knowledge rules, including the writing and vocabulary rules.
  - Why: the rows and the file are knowledge, and the repository's own checks decide whether they are well formed.
- T-E2-037b (anywhere, automated by agent-e2's export test, to write): the export of the catalog holds `class-price-gold` 1, `class-price-silver` 0.5, `class-price-bronze` 0.33 and `vcf-minimum-cores-per-cpu` 16, and the file [`sp5-framework/concepts/cost-and-price`](../../ai-knowledge/sp5-framework/concepts/cost-and-price.md) with its fingerprint.
  - Why: isvara reads the export at the pinned commit, and a row that is not in it cannot be read.
- T-E2-037c (anywhere, manual by QA): QA reads the new file against the workbook's sheets and records a row for each statement of method and each VMware fact, with the file, the sheet and the cell; no statement stands without a source; the file names no vendor price.
  - Why: the knowledge base is the author's knowledge, and a statement with no source is an invention.

