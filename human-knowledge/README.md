# Human knowledge

The author's own text, for people. isvara.io's Book shows what is here; the model reads [`knowledge/`](../knowledge) (DESIGN-37 in the workspace's [system design](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/design/system.md)).

- `notes/`: the author's technical notes and the capacity planning spreadsheet. isvara.io shows each Markdown note as a technical note of its Book, with its text unchanged, linked from the Book section it deepens, and offers the spreadsheet as a download. Which note deepens which section: isvara's [structure of the Book](https://github.com/e1-rahabok/isvara/blob/main/spec/book-structure.md), section Technical notes.
- `books/`: the five Word books converted to text each week. Added when the book conversion moves here from isvara (M4).
- The export for isvara.io copies every file of `notes/` and `books/` as it is (R-E2-027 in [knowledge-export.md](../project/requirements/knowledge-export.md)).
- A change to a note changes a page of isvara.io's Book the next time isvara.io takes the export. In release 1.0 the Book holds only the author's text (CONSTRAINT-11 in the workspace's [brief](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/brief.md)), so Claude changes a note only when the author asks, or when the note format in [`project/sources/README.md`](../project/sources/README.md) needs it: the `Release:` line, the evidence tags and the `## Evidence` section.
- Whatever is here is shown. A file the author has not named for isvara.io stays in [`project/sources/`](../project/sources).
- The Word files and the figures stay in the media store: Part 3 is over GitHub's 50 MB warning.
