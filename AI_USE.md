# Generative AI use record

Updated 9 December 2026.

## Report and project disclosure

### Report writing

Yiqing Yang wrote an earlier draft of the abstract and reviewed the report. OpenAI Codex drafted the English report from the project records, translated it into Chinese and later edited the English prose. Codex also prepared the review notes in the Word file.

### Code, dashboard and documentation

Yang checked dashboard results against the source data, identified the missing video on the frame-by-frame page and requested publication of the database documentation on dbdocs. OpenAI Codex and Anthropic Claude assisted with the data pipeline, dashboard queries and interface text, deployment, database documentation and validation tests.

## Assistance by task

| Part | Assistance actually provided |
|---|---|
| Pipeline and repository | OpenAI Codex assisted with locating the instructor’s code, adapting the workflows and loaders, parsing the annotations, checking taxonomy matches, building the sample, tests, and debugging. |
| Dashboard | Codex, and later Claude, assisted with adapting the instructor’s Dash callbacks and deployment settings, writing the interface text and queries, and testing a public Render deployment. |
| Database and documentation | Codex assisted with the schema, field dictionary, ER diagram, SQL examples, technical README, code provenance and verification records. Source data and third-party annotations are credited separately. |
| Report preparation | In addition to drafting, translating and editing the report as described above, Codex obtained the Data in Brief template, generated a figure from checked counts and prepared a checklist of questions and source material. |

Codex also audited file origins and switched the table display to the instructor’s Bootstrap component. The wildlife-specific queries and independent verification scripts are attributed to the project in the [teaching-code map](TEACHING_CODE.md).

On December 6–7, 2026, Anthropic's Claude independently re-checked the release against the source files, then switched the page theme, download retries and DBML writer to the instructor's code, rewrote the dashboard text in plain language, added the three-step guide and the pair heatmap, added the hand-copied record, label-count and DuckDB dashboard-SQL tests with the planted-bug check, reorganised the README under the template headings and documented each sample file. It then loaded every published annotation file, added the findings box, the exception list and CSV downloads, and linked PanAf500 videos to byte-identical PanAf20K videos by SHA-256. The corresponding commits credit Claude. Claude did not draft the report.

[Instructor code mapping](TEACHING_CODE.md) · [data credits](https://y-yiqing.github.io/ds6600-wildlife-atlas/sources.html).

OpenAI Codex adapted the video player and recording selector, linked the dashboard to dbdocs and checked playback against the source recordings. Commit [ea364db](https://github.com/Y-Yiqing/ds6600-wildlife-atlas/commit/ea364db) omitted the `Assisted-by:` trailer. Follow-up commit [6f5845b](https://github.com/Y-Yiqing/ds6600-wildlife-atlas/commit/6f5845b) credits Codex for both changes.
