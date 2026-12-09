# Generative AI use record

Technical record as of December 6, 2026. The project author should review this record before the final submission and update it for any subsequent help.

| Part | Assistance actually provided |
|---|---|
| Pipeline and repository | OpenAI Codex assisted with locating the instructor’s code, adapting the workflows and loaders, parsing the annotations, checking taxonomy matches, building the sample, tests, and debugging. Assisted implementation commits use the course trailer. |
| Dashboard | Codex, and later Claude, assisted with adapting the instructor’s Dash callbacks and deployment settings, writing the interface text and queries, and testing a public Render deployment. |
| Database and documentation | Codex assisted with the schema, field dictionary, ER diagram, SQL examples, technical README, code provenance and verification records. Source data and third-party annotations are credited separately. |
| Report preparation | Codex obtained Elsevier’s existing template, generated a figure from checked counts and prepared a private checklist of questions and source material. No original student report narrative, personal contribution or ethics declaration was drafted by Codex. |
| Final author review | Before submission, the author must verify the above, record any assistance subsequently used on the report text or other parts, and describe their own review accurately. |

Codex also audited file origins and switched the table display to the instructor’s Bootstrap component. The wildlife-specific queries and independent verification scripts are attributed to the project in the [teaching-code map](TEACHING_CODE.md).

On December 6–7, 2026, Anthropic's Claude independently re-checked the release against the source files, then switched the page theme, download retries and DBML writer to the instructor's code, rewrote the dashboard text in plain language, added the three-step guide and the pair heatmap, added the hand-copied record, label-count and DuckDB dashboard-SQL tests with the planted-bug check, reorganised the README under the template headings and documented each sample file. It then loaded every published annotation file, added the findings box, the exception list and CSV downloads, and linked PanAf500 videos to byte-identical PanAf20K videos by SHA-256. Its commits carry an `Assisted-by: Claude` trailer. It drafted no report text.

[Instructor code mapping](TEACHING_CODE.md) · [data credits](https://y-yiqing.github.io/ds6600-wildlife-atlas/sources.html).

OpenAI Codex assisted with commit ea364db and the follow-up playback improvements. It adapted the source-video player and recording selector, linked the dashboard to dbdocs, and checked playback against the source recordings.
