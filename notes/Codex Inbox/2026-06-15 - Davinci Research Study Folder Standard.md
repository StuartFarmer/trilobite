- Timestamp: 2026-06-15 00:00:00 CEST
- Topic title: Davinci Research Study Folder Standard
- Summary: Davinci research work should be organized as studies containing experiments. Studies hold broad questions, context, goals, and approved posits. Experiments hold the specific test context, plan, waves, tasks, reproducible notebooks, structured results, optional artifacts, final demo notebooks, and support code.
- Key details:
  - Canonical root: `research/studies/`.
  - Study IDs use `S-0001-<tag>`.
  - Experiment IDs use `E-0001-<tag>`.
  - Notebooks are the primary deliverables and must be reproducible in the project virtual environment.
  - Artifacts are optional and should not be used by demos or later notebooks unless recomputation takes more than 5 to 10 seconds.
  - Auxiliary context such as human answers, data locations, API references, assumptions, decisions, and open questions is first-class knowledge.
- Follow-ups:
  - Keep `question-to-posits` aligned with this layout.
  - Keep `research-initiative-kernel` responsible for creating studies and experiments using this structure.
  - Discuss and refine the skills so they operate within this structure.

# Davinci Research Study Folder Standard

## Canonical Layout

```text
.
└── research/
    └── studies/
        └── S-0001-<tag>/
            ├── CONTEXT.md
            ├── GOALS.md
            └── experiments/
                └── E-0001-<tag>/
                    ├── CONTEXT.md
                    ├── plan/
                    │   ├── CONTEXT.md
                    │   ├── waves/
                    │   │   ├── W-0001.md
                    │   │   └── W-0002.md
                    │   └── tasks/
                    │       ├── todo/
                    │       │   └── T-0001-W-0002.md
                    │       ├── doing/
                    │       │   └── T-0002-W-0001.md
                    │       └── done/
                    │           └── T-0001-W-0001.md
                    ├── notebooks/
                    │   └── 0001_<tag>.ipynb
                    ├── results/
                    │   └── R-0001.md
                    ├── artifacts/
                    │   ├── <anything>.json
                    │   ├── <something>.parquet
                    │   └── <plot>.png
                    ├── demo/
                    │   └── <tag>.ipynb
                    └── src/
```

## Study Semantics

A study is the container for the broad research question and its durable context.

A study should preserve:

- the original question;
- cleaned/interpreted question;
- goals;
- approved posits;
- human-provided answers;
- data/source notes;
- assumptions;
- decisions;
- open questions;
- constraints and references.

## Experiment Semantics

An experiment tests one posit or a tightly related set of posits.

The experiment `CONTEXT.md` should explain:

- what is being tested;
- why it matters;
- what it will tell us at the end;
- dependencies;
- stop/go gates.

The experiment `plan/CONTEXT.md` should explain:

- how the test will be run;
- how significance will be assessed;
- what would support the hypothesis;
- what would weaken or dismiss it;
- expected notebooks, results, demos, and artifacts.

## Notebook Rule

Notebooks are the deliverables for studies, along with structured results.

Evidence notebooks live under `notebooks/` and must be reproducible and rerunnable. Demo notebooks live under `demo/` and should demonstrate the findings, visualizations, implications, and conclusion of the experiment. Demo notebooks should also be reproducible.

Artifacts are optional outputs produced from notebooks. They are not canonical state and should not be used in demos or subsequent notebooks unless recomputation genuinely takes more than 5 to 10 seconds.

## Canonical Conversation Reference

> i prefer the following layout for the research folder
>
> ```tree
> .
> └── research/
>     └── studies/
>         └── S-0001-<tag>/
>             ├── CONTEXT.md <- can be split up into different files
>             ├── GOALS.md <- or included in single context file
>             └── experiments/
>                 └── E-0001-<tag>/
>                     ├── CONTEXT.md <- what is it that we are testing, why, and what will it tell us at the end of the experiment
>                     ├── plan/
>                     │   ├── CONTEXT.md <- how are we testing it, proving significance, supporting or dismissing the proposed hypothesis
>                     │   ├── waves/
>                     │   │   ├── W-0001.md
>                     │   │   └── W-0002.md <- waves / sprints
>                     │   └── tasks/
>                     │       ├── todo/
>                     │       │   └── T-0001-W-0002.md <- ticket for a wave that still needs to be done
>                     │       ├── doing/
>                     │       │   └── T-0002-W-0001.md <- ticket for a wave that is in progress
>                     │       └── done/
>                     │           └── T-0001-W-0001.md <- ticket for a wave that is done
>                     └── notebooks/
>                     │   └── 0001_<tag>.ipynb <- reproducable and rerunable code. notebooks are the deliverables for studies (along with results. but notebooks are 100% reproducable if run in the venv to prove the results are stable, valid, and accurate)
>                         ├── results/
>                     │   └── R-0001.md <- structured finding of the notebooks and experiments
>                     ├── artifacts/ <- optional outputs that are produced from notebooks. artifacts are NEVER used in the demo or subsequent notebooks unless processing genuinely takes a long time (more than 5 - 10 seconds).
>                     │   ├── <anything>.json
>                     │   ├── <something>.parquet
>                     │   └── <plot>.png 
>                     └── demo/
>                     │   └── <tag>.ipynb <- final deliverable notebook that demonstrates the findings and concludes the experiment, complete with visualizations and reproducable just like the 
>                     └── src/ <- common python code, libraries, scripts, etc. to support the notebooks
> ```
>
> tell me if you have questions. otherwise, incorporate this into the project, make a note via $save-note on it to solidify it, and lets discuss the skill you just made because it needs to adhere to this pattern

The project was updated to align the local skills with this layout and to add a repo-local documentation note for the standard.
