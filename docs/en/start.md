# Workspace

Workspace is a guide for researchers, developers and AI agents working on projects related to Roman Dudnikov’s monophenomenalism. It shows where to find an original text, which sites publish it and what to check after an edit.

[Phenomenon](https://prostostone.github.io/yavlenie/en/) introduces the philosophy in plain language. [All projects](https://prostostone.github.io/en/) lists the public sites.

## Where to start

- [Ecosystem health](https://prostostone.github.io/workspace/#lang=en&section=health)
- [Primary sources](https://prostostone.github.io/workspace/#lang=en&section=sources) - Monophenomenalism, Model of the Phenomenon and Working Map in TXT, HTML and PDF.
- [Material catalog](https://prostostone.github.io/workspace/#lang=en&section=materials) - Russian and English editions of research and criticism. Entries can be found by number, for example [CR-053](https://prostostone.github.io/workspace/#lang=en&section=materials&q=cr-053).
- [Ecosystem map](https://prostostone.github.io/workspace/#lang=en&section=map) - websites and their repositories. [Architecture](https://prostostone.github.io/workspace/#lang=en&section=architecture) shows how the projects are connected.
- [File inventory](https://prostostone.github.io/workspace/#lang=en&section=files) - source files and their connections. [Update plans](https://prostostone.github.io/workspace/#lang=en&section=works) identify editions to check when a work changes.
- [Agent instructions](https://prostostone.github.io/workspace/#lang=en&section=agents) and [AI workflows](https://prostostone.github.io/workspace/#lang=en&section=workflows) - preparing, checking and publishing changes.

## How the project is organized

Monophenomenalism sets out the starting position. The [five theses of the Model of the Phenomenon](https://prostostone.github.io/workspace/#lang=en&section=core) form the philosophical core. The Working Map describes how to investigate the concept and test inferences. Where formulations differ, the original works take precedence.

Explanations, research and criticism have their own status. For example, the conclusions in Second Reading and Everyday Things are ChatGPT’s. They cannot automatically be attributed to Roman Dudnikov.

## Before making a change

Work starts with the [project rules](https://prostostone.github.io/workspace/#lang=en&section=agents), the primary sources, the five theses and the architecture. The next checks cover the current branch, the file version and related materials in both languages. After a change, affected pages are checked and documentation is updated.

The inventory is scheduled to refresh hourly. It displays the time of its latest snapshot. The [dependency graph](https://prostostone.github.io/workspace/registry/dependencies.json) records only connections detected by the scanner. A missing link does not establish that two files are independent.

[Abbreviation glossary](https://prostostone.github.io/workspace/#lang=en&section=abbreviations) · [Text guidelines](https://prostostone.github.io/workspace/#lang=en&section=writing) · [Translation RU ↔ EN](https://prostostone.github.io/workspace/#lang=en&section=translation)

## Documentation scope and development checklist

This list is both a content specification and a development plan. A section's existence does not imply completeness.

### 1. Primary sources and publications
- Registry of Model of the Phenomenon, Monophenomenalism and Working Map.
- RU/EN TXT, HTML, PDF, DOI, versions, mirrors and reading editions.
- Source selection, citation, edition comparison and publication updates.

### 2. Philosophical core and semantic architecture
- Exact five theses, author definitions and bilingual terminology.
- Distinction between starting position, model, implications, examples, explanations, research and criticism.
- Interpretation and modification boundaries; distinguish author statements from AI conclusions.

### 3. Project and repository map
- Root portal, primary library, Phenomenon, Semantic Map, Second Reading, Everyday Things, search, objections catalog and map, and this documentation.
- For each: purpose, content ownership, repository, branch, public URLs, languages, status, entry points, directories and key files.
- Distinction between projects, websites, repositories and nested applications; Semantic Map resides in the root repository.
- Map navigational, semantic and technical relationships without confusing them with philosophical deduction.

### 4. Technical architecture and data
- Shared scripts, styles, navigation and search components and their consumers.
- JSON, JavaScript catalogs, Markdown, TXT and HTML formats, schemas, identifiers, fields and examples.
- Data sources and derived representations: ownership, generation and propagation of changes.
- Local development, build, GitHub Pages deployment, verification and rollback procedures per project.

### 5. Research and criticism
- Research series, authorship, methodology, status and findings.
- Article creation, translation, editing and publication.
- Objections catalog: CR identifiers, classification, thesis and source links, replies, cross-review and deduplication.
- Integration with search and maps; do not attribute independent conclusions to the author.

### 6. Search, discovery and AI access
- Unified search architecture, question and answer sources, indexes, integrations and updates.
- README, AGENTS.md, llms.txt, llms-full.txt, AI guides, catalogs and direct full-text links.
- Sitemap, robots.txt, canonical, hreflang, metadata, Google and Yandex indexing; distinguish availability, crawling and indexing.
- Discovery tests for original works in both languages; record actual results.

### 7. Languages, interfaces and quality
- RU/EN semantic parity, glossary, English sentence case and translation synchronization.
- Shared and local design rules, mobile layout, accessibility, navigation, reading, PDF, audio and interactive maps where applicable.
- Link, data, browser error, rendering and regression checks.

### 8. Contributor instructions and automation
- Workflows for bug fixes, articles, translations, primary-source updates, search changes, new projects and indexing checks.
- Boundaries of autonomous AI work and changes requiring author approval.
- Automated checks, change and decision logs, issues, open questions and responsible components.
- Safe access practices: never publish secrets or private data.

### 9. Maintaining this documentation
- Machine-readable registries, schemas and relationships; shared sources for the website and AI documentation.
- Verification dates and evidence, unverified or stale status, decision history.
- Automated link, RU/EN consistency and derived-file freshness checks.
- Affected documentation is updated when the ecosystem changes; documentation is never permanently complete.
