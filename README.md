# Advanced Python Assessment — Parts A and B

Complete Learn2Earn Campus Resource Management System submission, with Part A source code, demonstration output, design explanation, and Part B technical answers.

## Submission files

| Question | File |
| --- | --- |
| A1 — Complete application source | [part_a/src/A1_source_code.py](part_a/src/A1_source_code.py) |
| A2 — Captured demonstration and verification output | [part_a/A2_demonstration_output.txt](part_a/A2_demonstration_output.txt) |
| A3 — Project design explanation | [part_a/A3_project_design.md](part_a/A3_project_design.md) |
| B1–B6 — Copy-ready technical answers | [part_b/ANSWERS.txt](part_b/ANSWERS.txt) |
| All answers in one document | [docs/ALL_ANSWERS.md](docs/ALL_ANSWERS.md) |
| Assessment timing and supplied Part B questions | [ASSESSMENT.md](ASSESSMENT.md) |

Copy each answer into its matching form field. B6 contains a draft based on the code and tests; its personal-experience answers should reflect your actual experience. The supplied files document a tested bug scenario rather than a verified development history.

## Folder layout

```text
assessment/
├── README.md
├── ASSESSMENT.md
├── part_a/
│   ├── src/                    # Complete application (A1)
│   ├── tests/                  # 23 standard-library regression tests
│   ├── data/                   # Existing saved inventory and transactions
│   ├── A2_demonstration_output.txt
│   ├── A3_project_design.md
│   └── short_answers/          # Original compact A1, A2 and A3 alternatives
├── part_b/
│   ├── ANSWERS.txt             # B1–B6 explanations and requested code
│   └── checks.py               # Executable B1–B4 examples
└── docs/
    ├── ALL_ANSWERS.md           # Full A1–A3 and B1–B6 answers
    └── SUBMISSION_GUIDE.md      # Part A submission blocks and commands
```

The complete implementation in part_a/src is the primary A1 answer. The original compact alternatives are retained in part_a/short_answers and should be used with their matching A2 and A3 files.

## Run and verify

Python 3 is required. No third-party packages are needed. From the repository root:

```sh
python3 part_a/src/A1_source_code.py
python3 part_a/src/A1_source_code.py --demo
python3 -m unittest discover -s part_a/tests -t part_a -v
python3 part_b/checks.py
```

The menu supports resource listing and creation, borrowing, returns, name search, category filtering, reports and exit (option 8). Fellow IDs are F001 (Ada), F002 (John) and F003 (Grace).

The interactive application reloads the existing inventory in part_a/data/learn2earn_data.json and saves successful changes. The saved file includes previous session changes. Use --demo for the assessment's fresh starting inventory and required totals; the demo leaves saved inventory unchanged.

To check persistence separately, use a new data file:

```sh
python3 part_a/src/A1_source_code.py --data part_a/data/persistence_check.json
```

JSON storage is intended for one local operator. It has no locking, so concurrent processes can overwrite changes. Part B discusses how database transactions can address simultaneous requests.
