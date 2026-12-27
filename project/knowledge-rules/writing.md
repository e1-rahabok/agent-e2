# Writing rules

Part of the knowledge rules; overview and why: [KNOWLEDGE-ENGINEERING.md](../../KNOWLEDGE-ENGINEERING.md). For writers and reviewers. Not indexed.

This file holds Voice C: technical text for a model. It is the only home of these rules, because Agent E2 is the only repository with text for a model (R-WS-050 in the workspace's [workspace.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/requirements/workspace.md)). The rules for every text, such as one fact per bullet, plain sentences, noun-phrase headings, quotation marks and flagged phrases, are in the workspace's [writing rules](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/writing/README.md) and are not repeated here. The steps of a flow take Voice B ([flows.md](flows.md)), because the author checks them; each bullet still stands alone, because the model follows them.

## The pieces that the model gets
- [`harness/knowledge_loader.py`](../../harness/knowledge_loader.py) cuts a file at every `##` heading. Each piece reaches the model alone, with only the file title and that heading in front.
- The model does not see the page, so the order of the page explains nothing.

## Editing checklist for a knowledge file
1. Each bullet stands alone. No "it", "this" or "the above" pointing to another bullet or section; name the thing again. A person finds that repetitive, and the model needs it.
2. The reason stands in the same bullet as its fact: "X, because Y". The reason lets the model apply the fact to a new case. State the mechanism, not only the definition.
3. Check each metric and term name against the metric files and the glossary. A typo in a name breaks search; a typo in prose costs little.
4. A new name needs the glossary first. Another name users say goes into the Also called line of its entry, not into the text.
5. Misconceptions go in `## Misconceptions`, in the user's words: "wrong belief" → correct reading (format: KNOWLEDGE-ENGINEERING.md, section 4). Search finds a misconception through those words. Every metric file ends its body with this section.
6. A number comes with unit, object, interval and source. A threshold in prose also needs a row in the threshold catalog.
7. A small grammar mistake costs nothing, and elegance adds nothing. Drop stories, personal asides and text aimed at human motivation; keep a one-line analogy only when it explains a mechanism a user may ask about. No date inside a sentence, such as "the drawing of <date>", and no word on who ruled a fact or a rule, or when. The rules check fails both in knowledge files, in the files of this folder and in the templates. In the [plan](../plan.md) it fails who ruled and the date of a ruling, and lets other dates pass, such as a benchmark round's (rule: the workspace's writing rules, on who ruled it or when).
8. No introduction and no transition. They take up the model's context and state no fact.
9. Leave `## Metadata` to Claude: review notes, corrections and links are kept consistent there.
10. After editing: commit, or tell Claude which files changed. Claude runs lint, updates the glossary, term map, threshold catalog and links, notes the source in the metadata, runs the retrieval check (Q-E2-206) and merges.

## Titles, headings and sections
- The workspace's heading rules matter more here, because the harness puts the file title and the heading in front of every chunk. Words such as how, why, is and does name no topic, so they add nothing to search. A claim in a heading sits outside the bullets, where a review misses it.
- The title names the scope of the whole file. A sub-topic that one section covers goes in that section's heading, not in the title: "Windows CPU scheduling", not "Windows CPU scheduling and thread states". Reason: the title repeats in every chunk, so a sub-topic in the title pulls the other chunks into searches they do not answer and spends the context budget.
- No list of contents after a colon in a title.
- Exceptions to the noun phrase, because these titles are the words users type: a metric file title is the metric name; a troubleshooting title is the symptom ("VM Storage slow"); a decision tree title is the question as users ask it ("Can this cluster take more VMs?").
- Fixed section names, from the templates in [`project/templates/`](../templates): metric `Meaning`, `Formula`, `Includes / excludes`, `Reason`; concept `Definition`, `Mechanism`, `Formula`; configuration `Setting`, `Reason`, `Exceptions`; flows `Purpose`, `Symptom` or `Question`, `Flow`, `Checks, in order` (read by [`harness/flow_executor.py`](../../harness/flow_executor.py)); a decision tree also `Verdicts`; no `Order rationale` and no `Interpretation` in a flow: a step has no `Reason:` and no `Example:` line, its theory is in the file it links (R-E2-093, R-E2-101); alerts `Coverage and receivers`, `Not alerted, and why`; every file `Misconceptions`.
- Lint checks the word limits, a list after a colon in a title, and the openers How, Why, What, When, Where, Which, Who (decision tree titles exempt). The review checks commands, claims and slogans: no pattern finds them.

## Content of a knowledge file
- Vocabulary: the agent's in [`ai-knowledge/glossary.md`](../../ai-knowledge/glossary.md), words to avoid in [vocabulary.md](vocabulary.md), repository terms in [`project/terms.md`](../terms.md).
- Facts may come from the source, official docs, or Claude's own knowledge; the author chooses what goes in. A fact still to check gets a `review_notes` line with its section and the URL to check against.
- Flagged phrases: lint checks them in diagram labels; the review checks them in the text.
- One vSphere object type per metric file (exceptions: KNOWLEDGE-ENGINEERING.md, section 5).
- Refer to another knowledge file as a link with its id: ``[`id`](relative/path.md)``. GitHub makes it clickable for review; the harness keeps only `id` for the model ([`ARCHITECTURE.md`](../../ARCHITECTURE.md), section Ingest). The same in every Markdown file of the repository, [`ai-knowledge/glossary.md`](../../ai-knowledge/glossary.md) included: its parser keeps only `id` as well. [`project/tools/link_rewriter.py`](../tools/link_rewriter.py) adds missing links; lint fails on a bare id.
- Formulas as plain text. Diagrams as Mermaid plus a text explanation. Every fact a chart shows is also in the text ([`ARCHITECTURE.md`](../../ARCHITECTURE.md), section Ingest, step 3); never write "the diagram shows" (check with [`project/tools/model_view.py`](../tools/model_view.py)).
- A table survives chunking only when it is simple, so prefer one bullet block per row when rows carry explanations.
- Every metric file says whether the counter is for operations: its use, or "not for operations" with the reason. The vSphere Client and VCF Operations show counters that only serve the kernel, and administrators misuse them; Agent E2 advises on which metrics matter.
- CPU scheduling language: a vCPU is a thread in the scheduler. It demands runtime. The kernel decides how much runtime it gets. Avoid "need", "want", "wish".

## Format choices
- Each format choice serves both readers:

| Choice | Machine benefit | Human benefit |
|---|---|---|
| Markdown, not HTML or JSON | Clean chunking by heading | Readable and reviewable on GitHub |
| One fact per bullet | Small, single-topic chunks | A mistake is one line to fix |
| Mechanism before metric name | The model learns why, not only what | Matches how an expert explains |
| Metadata at the end of the file | Parsed separately, never embedded as text | The body reads like a page |
| Wrong conclusion → correct reading | The misconception retrieves its correction | The misconception is explicit and reviewable |
| Tables only when simple | Rows survive chunking | Scannable |
| Exact data in YAML, prose in markdown | Lookups are exact; prose stays short | Data is reviewable as a table |
| Mermaid plus text for diagrams | The text carries every fact | GitHub renders the chart |

- The table is for knowledge files. Root documents are not indexed and are for people, so their diagrams are hand-laid SVG ([`project/tools/document_diagrams.py`](../tools/document_diagrams.py)), with the text of the diagram generated from the SVG under it ([`project/tools/diagram_text.py`](../tools/diagram_text.py); lint checks it). Mermaid stays in knowledge files and flows, where lint checks the chart against the numbered steps.

## Images
- `ai-knowledge/` is for Agent E2 only. An image earns its place only if it helps the agent; proof screenshots for human reviewers stay in the book.
- The model reads pixels: vision is a hard requirement (MISSION.md, Non-functional). The user's uploaded images always reach it. A knowledge-base image reaches it as its text twin and alt text: search finds words, not pixels, and an image costs about 1,500 prompt tokens.
- Keep the author's own diagrams and tables from the book. One image per concept, placed under the section it explains. The facts an image proves go in the text.
- Images live in the `images/` folder of the folder that uses them (for example `vsphere/technology/<tech>/images/`, `vsphere/object-types/cluster/images/`, `guest-os/<technology>/images/`).
- Alt text describes what the image shows. The text around it states the facts the image proves, so search finds them.
- Never write the values of a benchmark question's attachment into the knowledge base, and never attach a knowledge-base image to a question: the reading set would hold the answer (benchmark/README.md, section Question fields).
- Every image has its own tags in the file's metadata `images` list ([metadata.md](metadata.md)). The validator fails on a missing or invalid entry.
- Every image file is linked from a knowledge file. The validator fails on an unlinked image: an unlinked image has no context for the AI.
- File names describe what the image shows. No length limit applies (GitHub, git and Markdown accept long names).
  - Pattern: `<object>-<metric or topic>-<what it shows>.png`, lowercase, hyphens. Example: `esxi-storage-adapter-read-write-latency-worst-vs-average-across-hosts.png`.
  - Chart type at the end when it helps: `-distribution`, `-scatter`, `-timeline`, `-table`, `-diagram`.
  - No bare numbers. Sample sizes (192 hosts, 3,385 VMs) go in the alt text and body, not the file name. A number stays only when it is the point, e.g. `62-5-percent`.
- Third-party images (vendor diagrams, documentation screenshots) are not copied. Link the source in `review_notes`.

## Versions and sources
- Write from the current release: vSphere 9.1, VCF 9.1.1 (the Versions section of [`CLAUDE-PROJECT.md`](../../CLAUDE-PROJECT.md) holds the current list).
- Before writing from a vendor document, check that it is the current version and read its revision date; record version and revision in `source.document`.
- A file written from an older version gets a `review_notes` line naming the newer version, and is re-checked before `status: reviewed`.
- The author's books and spreadsheets (and isvara.io, a product made from them) are never named in `ai-knowledge/`: `source.document` is `Knowledge base`, plus any vendor document with its version ([metadata.md](metadata.md); KNOWLEDGE-ENGINEERING.md, section 2). Their page numbers are not used.
- A file digested from a source note in [`project/sources/`](../sources) names the note in `source.path`; the note holds the evidence ([project/sources/README.md](../sources/README.md); KNOWLEDGE-ENGINEERING.md, section 6).
- Theory and practice: theoretical advice covers the technology itself (Windows, Linux, Kubernetes), not only what VMware Tools or VCF Operations collects; practical advice states what each product can and cannot do (for example, which Guest OS counters VMware Tools collects).
- Oldest release covered: no knowledge about outdated releases; Linux starts at 5.0. Keep the knowledge base compact.
- [`project/sources/`](../sources) holds the source documents: the author adds them; Claude may edit them.
