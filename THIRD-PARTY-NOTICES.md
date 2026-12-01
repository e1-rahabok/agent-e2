# Third-party notices

What this repository holds or ships that is not the author's, with its owner, its licence and where it is used (R-WS-032 in the workspace's [workspace.md](https://github.com/e1-rahabok/private-cloud-workspace/blob/main/spec/requirements/workspace.md)). The repository has no licence file of its own until the author answers Q-WS-147.

## Code that ships

[`requirements.txt`](requirements.txt) pins every Python dependency, and CI audits it with `pip-audit`.

| Package | Owner | Licence | Used for |
| --- | --- | --- | --- |
| `pyyaml` | the PyYAML authors | MIT | reading the knowledge files' metadata and catalogs |
| `requests` | Python Software Foundation | Apache-2.0 | calls to the model gateway and the web lookup |
| `python-docx` | Steve Canny | MIT | reading the author's Word books in the book conversion |
| `sentence-transformers` | UKP Lab and Hugging Face | Apache-2.0 | optional re-ranking model of the search ([`search_reranker.py`](harness/search_reranker.py)); loaded only when its switch is on; not in [`requirements.txt`](requirements.txt) |
| `pypandoc-binary` | the pypandoc authors | MIT, with Pandoc inside it under GPL-2.0-or-later | converting Word files to Markdown in the book conversion |

The harness itself uses the Python standard library. The book conversion ([`project/tools/`](project/tools)) runs on the author's side and ships to no customer.

## Vendor documents

Broadcom owns these. The author decided to keep them in the repository (the author, 2026-12-01: "Keep"), as an accepted risk: a takedown request from Broadcom would remove them from the repository and its history. The knowledge files cite them as the source of vendor figures.

- [`project/sources/vmware-vsphere-9-1.pdf`](project/sources/vmware-vsphere-9-1.pdf): the vSphere 9.1 documentation.
- [`project/sources/vsphere-esxi-vcenter-server-90-performance-best-practices.pdf`](project/sources/vsphere-esxi-vcenter-server-90-performance-best-practices.pdf) and [`project/sources/vsphere-esxi-vcenter-server-91-performance-best-practices.pdf`](project/sources/vsphere-esxi-vcenter-server-91-performance-best-practices.pdf): Performance Best Practices for vSphere 9.0 and 9.1.

The export that isvara.io reads never includes the vendor PDFs ([`project/sources/README.md`](project/sources/README.md)).

## Screenshots and diagrams

- The images under `ai-knowledge/*/*/images/` and [`project/sources/evidence/`](project/sources/evidence) are screenshots of VCF Operations and vSphere. The products' interfaces belong to Broadcom. Not checked: who took each image, and whether any comes from a vendor document or another source; the author confirms this before the list is final.
- The diagrams of the root documents (`images/`) are drawn by the author's scripts in [`project/tools/`](project/tools).

## Written material

The knowledge files, the notes and the books are the author's own work (CONSTRAINT-11). Links to Broadcom's documentation point to it and copy none of it.
