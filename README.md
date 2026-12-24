# JobMatch AI · Version 1

A local, rule-based Python and Streamlit dashboard for comparing a list of technical skills with a job description.

**398 skills** across **8 categories** · **189 aliases** · **36 automated tests**

[Run locally](#run-locally) · [Try the sample](#try-the-sample) · [How matching works](#how-matching-works) · [Testing](#testing) · [Roadmap](#roadmap)

## The problem

Job seekers often have to compare a long posting with their own experience. The language varies across employers. One posting might say “AWS” and another “Amazon Web Services”. A literal keyword count can miss that equivalence or count the same technology twice.

JobMatch AI turns a posting into two short lists of recognized technologies. Use the matches to review relevant experience and the missing skills to decide what to investigate or learn. A missing skill means the tool did not find it in the supplied list. It says nothing about the person's actual ability.

**The percentage measures technical skill overlap.** Version 1 uses deterministic rules and a local dictionary. It does not use an AI model, simulate an applicant tracking system (ATS), rank candidates or predict hiring outcomes.

## Dashboard

- Enter comma-separated skills and paste a job description. **Load sample** fills both fields, and **Clear and reset** clears the comparison.
- Select **Analyze Match** to see the percentage, a progress bar and counts for identified, matching and missing skills.
- Review labeled skill badges in a responsive dashboard. Editing either input clears the prior result.
- Empty fields prompt a warning. A posting with no recognized skills produces no percentage. With recognized job skills and an entirely unrecognized user list, the dashboard warns and reports 0%.

## Run locally

Start in the project folder containing `app.py` and `requirements.txt`. Download and extract the source or use an existing working copy. Install Python 3.12 with `pip` and `venv` support. On some Linux distributions, the matching Python venv package is installed separately.

The tested environment is Windows, Python 3.12.2 and Streamlit 1.69.0. The macOS and Linux commands are provided for convenience and have not been tested on those platforms. Use the interpreter inside `.venv` directly so activation is optional. Skip environment creation if a working project environment already exists.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost --server.port 8501 --browser.gatherUsageStats false
```

If the Windows Python launcher is unavailable, use `python` in place of `py -3.12` after checking `python --version`.

### macOS and Linux

Run these commands in Terminal on macOS or a shell on Linux. If your Python 3.12 interpreter is named `python3`, substitute it for `python3.12`.

```bash
python3.12 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m streamlit run app.py --server.address localhost --server.port 8501 --browser.gatherUsageStats false
```

Open [http://localhost:8501](http://localhost:8501). Keep the terminal open while using the dashboard. Press **Ctrl+C** in that terminal to stop it. For subsequent launches, only the Streamlit command is needed. If port 8501 is occupied, choose another free port in the command and URL.

## Try the sample

Select **Load sample** followed by **Analyze Match**.

**Technical skills**

```text
Python, SQL, PySpark, AWS, Airflow, Git
```

**Job description**

> We are looking for a Data Engineer with experience in Python, SQL, PySpark, Amazon Web Services, Apache Airflow, Snowflake, Databricks and Kafka.

| Output | Expected result |
| --- | --- |
| Skill match | **62.5%** |
| Identified in the posting | 8 |
| Matching (5) | Amazon Web Services, Apache Airflow, PySpark, Python, SQL |
| Missing (3) | Apache Kafka, Databricks, Snowflake |

AWS and Airflow resolve to their full names. Git is an extra user skill and has no effect on the score. Five of eight recognized job skills match, giving **5 ÷ 8 × 100 = 62.5%**.

For a second example, enter `Java, SQL` and use `Experience with JavaScript and MySQL` as the posting. The expected result is **0%**. Both job skills appear in the missing list.

## Architecture

```mermaid
flowchart TD
    A["Browser · skills and job description"] --> B["Streamlit dashboard · app.py"]
    B --> C{"Both fields filled?"}
    C -->|No| D["Show input warnings"]
    C -->|Yes| E["match_skills · utils/skill_matcher.py"]
    F["data/skills.json"] --> G["Validate names and aliases, cache search patterns"]
    G --> H["Extract unique skills from each input"]
    E --> H
    H --> I["Compare sets and count matches"]
    I --> J{"Any recognized job skills?"}
    J -->|Yes| K["Display score, counts and skill lists"]
    J -->|No| L["Show warning without a score"]
```

| Component | Technology and responsibility |
| --- | --- |
| Dashboard | Streamlit widgets, session state, TOML theme settings and a small amount of CSS |
| Matching engine | Python regular expressions, dictionaries and sets |
| Skill vocabulary | Local JSON with canonical names and aliases grouped by category |
| Verification | Python `unittest` and Streamlit `AppTest` |

### Project structure

```text
JobMatch-AI/
├── app.py                         Dashboard, sample inputs and result display
├── .streamlit/config.toml         Dashboard theme
├── data/skills.json               Categorized vocabulary
├── utils/
│   ├── __init__.py                Python package marker
│   └── skill_matcher.py           Validation, extraction and scoring
├── tests/
│   ├── test_skill_matcher.py      Library and core matching checks
│   ├── test_job_descriptions.py   Realistic cases and regression checks
│   └── test_dashboard.py          Automated Streamlit interactions
├── requirements.txt               Pinned Streamlit dependency
├── .gitignore                     Local environment, caches and secret paths
└── README.md                      Project guide
```

## How matching works

1. **Validate the vocabulary.** `load_skills()` reads the JSON and rejects malformed entries, duplicate fields and conflicting normalized spellings. Search patterns are cached in memory. Restart the server after editing the vocabulary.
2. **Normalize the text.** Capitalization and repeated whitespace are standardized. Aliases such as GCP and Google Cloud Platform map to Google Cloud.
3. **Extract skills.** `extract_skills()` uses word boundaries and prioritizes the longest phrase at each position. SQL Server is one match. A separate mention of SQL can count independently.
4. **Check context.** Ambiguous terms such as Go, R, C, Spark, ADF and CDC need nearby clues in job text. Explicit entries in a user's skill list are accepted. For example, “CDC replication” supports Change Data Capture.
5. **Compare unique names.** `match_skills()` finds the shared skills and the job skills absent from the user list. Every recognized job skill carries the same weight.

```text
match percentage = 100 × unique shared skills / unique recognized job skills
```

The engine rounds to two decimal places and returns `None` when the denominator is zero. The dashboard prevents analysis of blank fields. A direct engine call with an empty user list and recognized job skills returns 0%.

## Testing

Run the full suite from the project root. The interface tests use Streamlit's test runner and do not need a running browser or server.

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**macOS and Linux**

```bash
./.venv/bin/python -m unittest discover -s tests -v
```

### Version 1 QA results

| Suite | Passed | Coverage |
| --- | ---: | --- |
| Core matcher | 16/16 | Library validation, all 587 spellings as explicit input, overlaps, aliases and scoring |
| Job descriptions | 13/13 | Context, punctuation, C++ versions, realistic postings and repeated input |
| Dashboard | 7/7 | Sample, reset, repeated analyses, warnings, error recovery and text rendering |
| **Total** | **36/36** | **Windows virtual environment** |

Chrome viewport checks covered 320, 390, 700, 820, 961 and 1366 pixels. A tablet layout fix prevented truncated metric labels. Physical devices, other browser engines and formal accessibility conformance were outside this review. Passing these tests does not establish accuracy across all job postings.

## Limitations

- Unknown skills and unlisted aliases can be missed. Ordinary words and abbreviations can produce false matches even with context checks.
- The engine counts mentions. “Python is not required” may count Python. Required and preferred qualifications have equal weight.
- Related tools do not imply one another. PySpark alone does not earn separate credit for Python.
- The score ignores proficiency, years of experience, seniority and job fit. A high percentage can reflect a small number of recognized terms. Check the identified count.
- Version 1 accepts pasted text. It has no résumé parser, email integration or autonomous agent.

## Privacy and security

- The browser sends inputs to the local Streamlit process. The matcher uses no external AI service, API key or database. The launch commands bind to localhost and disable Streamlit usage statistics.
- Inputs live in the current session. The application does not intentionally save a history. Reset clears the form and results without guaranteeing secure erasure of browser or process memory.
- Remove personal identifiers, confidential employer information and credentials before pasting text. Unexpected errors can produce local terminal logs. Review logs and screenshots before sharing.
- Git ignores `.venv/`, Python caches, `.env` and `.streamlit/secrets.toml`. Other filenames can still be tracked. Review changes before publishing.
- The local app has no authentication or explicit input size limit. Review access controls, dependency security and resource limits before considering a hosted deployment.

## Roadmap

These are future proposals. Version 1 runs independently of them.

| Direction | Proposed next step | Evaluation or safeguard |
| --- | --- | --- |
| LLM integration | Explore contextual matching for synonyms, negation and preferred qualifications | Compare with the rule-based baseline on labeled examples and require consent before sharing text externally |
| Résumé analysis | Extract candidate skills from a document | Let users review extracted skills and remove sensitive details before comparison |
| Email automation | Draft job-specific follow-up messages | Preview recipients and message text, then require explicit approval before sending |
| AI agents | Coordinate job comparison and learning recommendations | Limit permissions, show supporting evidence and keep external actions under user control |
