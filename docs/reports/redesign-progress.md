# Four-week research guide

Prior redesign merged in ea5b9dd75a062d0e85387935baa5b002a1bf5e5c after hosted checks passed. Current update approved for merge after checks. No site deployment. README, experiment index, gallery, workplan and QA updated. Local check passed 460 relative targets and 28 chart records. Next action is to review the hosted run in the associated pull request. Missing original E identifiers and public video remain open.

## Original checkpoint at review time


Base 21fee112d4f858f1cd9aae4c25dff69f3c5f8e15 · review branch only. Merge and deployment unapproved.

Current phase 7. Next action — handoff. Open issues include legacy media coverage, external links and missing original E identifiers. Latest SHA is the branch tip.

### 0 · docs(audit): reconcile experiment inventory and offline baseline

343 passed across 38 directories. Full tree and original E mapping unverified.

Files plus this checkpoint — docs/reports/audit-inventory.md

644615f6b5dd20286a58efd3102c0dad3ed1636d

### 1 · chore(branding): add visual tokens, hero SVG, and pipeline animation

SVG XML checked. Static pipeline included.

Files plus this checkpoint — assets/branding/hero-banner.svg, assets/animations/pipeline-flow.svg, assets/diagrams/pipeline.svg

2878f5b088d54f75f960c768767d42d8d8a2e5e6

### 2 · docs(readme): redesign root README with 29-section hierarchy

Compared headline counts with EXP029. Linked pages and chart pending subsequent phases.

Files plus this checkpoint — README.md

e43dc1f098121f189f732db0c6aeace8f3fb513e

### 3 · feat(figures): add reproducible plotting script and CSV-backed figures

28 SVG comparisons regenerated twice. Secondary sweeps and voltage traces outside this chart set.

Files plus this checkpoint — tools/generate_figures.py, docs/architecture.md, assets/figures/028-gated_inputs.svg, assets/figures/023-lost_fixed.svg, assets/figures/029-timeout.svg, assets/figures/manifest.json, assets/figures/016-detected.svg, assets/figures/019-false_frames.svg, assets/figures/017-false_frames.svg, assets/figures/022-lost.svg, assets/figures/005-contacts.svg, assets/figures/029-inputs.svg, assets/figures/021-false.svg, assets/figures/017-detected.svg, assets/figures/011-finished.svg, assets/figures/018-detected.svg, assets/figures/001-interval_rate_Hz.svg, assets/figures/029-finish.svg, assets/figures/029-motor.svg, assets/figures/020-hits.svg, assets/figures/007-inputs.svg, assets/figures/016-false_frames.svg, assets/figures/020-false.svg, assets/figures/024-hits.svg, assets/figures/018-false_frames.svg, assets/figures/003-mae_cm.svg, assets/figures/019-detected.svg, assets/figures/021-hits.svg, assets/figures/024-false.svg, assets/figures/001-theory_Hz.svg, assets/figures/027-identical.svg

c24c450e2b91d04e41028414a7eb9ff23267df71

### 4 · docs(atlas): add Phases I-VII experiment atlas and intermediate variants

All 38 scoped directories indexed plus EXP004B. Public media restricted to linked material.

Files plus this checkpoint — docs/gallery.md, docs/experiment-index.md

e05eef2b3f00c168ae8d84220e45146e386c683b

### 5 · docs(evidence): add source registry, workplan, limitations, and CITATION.cff

Partial reconciliation. E001–E235 source export and exact week assignments missing. Direct evidence links supplied.

Files plus this checkpoint — CITATION.cff, docs/workplan.md, docs/roadmap.md, docs/results.md, docs/limitations.md, docs/evidence-registry.md, docs/methodology.md, docs/research-overview.md, docs/related-work.md

c436a76aa5a8611c393be461a6e64dfef629caf8

### 6 · ci(repro): add non-destructive test runner, guides, and offline workflow

343/343 offline tests passed again. EXP028 and EXP029 matched reference summaries. Remote workflow not executed. QA report link pending.

Files plus this checkpoint — requirements.txt, CONTRIBUTING.md, CHANGELOG.md, tools/verify_documentation.py, tools/offline.py, docs/reproducibility.md, .github/workflows/research-offline.yml

7ac20d704d428e186bdab1f7fb89638a2aa29f12

### 7 · chore(qa): add QA verification report and change summary

Review candidate only. Local checks passed. Original E registry, exact schedule, remote tree coverage, hosted CI and GitHub theme checks pending. Inspect docs/reports/qa.md next.

Files plus this checkpoint — assets/branding/hero-banner.svg, docs/reports/qa.md
