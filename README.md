# P12 - Natural-Language Data Analytics Assistant (Phase I)

Course: Conversational AI (S1-26_AIMLCZG521) - Assignment 1, Phase I (10 marks, group of 4)

> **Status:** Member 1 (data layer + L4 tools + tests) is implemented and tested.
> Members 2, 3 and 4 are still to do - their files are placeholders (see "Who does what").

---

## 1. What this project does

A user chats with the assistant in plain English about a sales dataset
(Superstore: 9,994 order lines, 2014-2017, regions, categories, sales, profit...).

```
User:  What are the top 5 sub-categories by profit?
Bot:   Top 5 Sub-Category by total Profit (all data): Copiers, Phones, Accessories, Paper, Binders ...
User:  Now only for the West region.            <- bot remembers the question, adds a filter
Bot:   Top 5 Sub-Category by total Profit (Region=West): Copiers, Accessories, Binders ...
User:  Delete all rows.                          <- unsupported / unsafe request
Bot:   Sorry, I can only run read-only analytics. Try: totals, top N, trends, group by ...
```
(The transcript above is the *target* behaviour. Real transcripts go in `evidence/transcripts/`.)

**Key idea:** the chatbot never lets text become code. A user sentence is converted to a
*tool call* chosen from a fixed allowlist (e.g. `top_n`, `trend`), the call is validated, and only
then does pandas run it. That is what "allowlisted, read-only dataframe operations" in the P12 brief means.

**Capabilities used (assignment requires L1-L3 plus two of L4-L8):**

| Lesson | What we use it for | Where |
|---|---|---|
| L1-L3 | Conversation workflow, controlled outputs, architecture | `src/orchestrator.py` |
| **L4** Tools / function calling | Allowlisted analytics functions | `src/analytics_tools.py` |
| **L5** Memory | Remember filters/context across turns | `src/memory.py` |

L6-L8 (retrieval/RAG) are **not** part of this project. Phase II ideas (validated SQL tools, charts) are a plan only - do not implement them in Phase I.

## 2. Architecture (one request)

```
user text
   |
   v
[Orchestrator  - Member 2]  clean input -> decide intent -> pick tool + args
   |  reads/updates
   v
[Memory        - Member 3]  conversation state, e.g. {"Region": "West", "Year": 2016}
   |
   v
[execute_tool  - Member 1]  validate against allowlists -> apply filters -> pandas op (read-only)
   |
   v
[Orchestrator]  turn result into a clear answer + explanation, handle errors
   |
   v
reply to user (CLI / Gradio - Member 3)
```
Interface between Member 1 and everyone else (do not change without telling Member 1):
```python
from src.analytics_tools import execute_tool
result = execute_tool(df, "top_n", {"group_by": "Sub-Category", "metric": "Profit", "n": 5}, {"Region": "West"})
# ok:     {"ok": True,  "tool", "args", "filters", "rows": [...], "explanation": "..."}
# failed: {"ok": False, "tool", "error": "...", "hint": "..."}
```
Available tools: `describe_dataset`, `total_metric`, `group_aggregate`, `top_n`, `count_rows`, `trend`.
Allowed metrics: Sales, Profit, Quantity, Discount. Allowed filters: Region, State, City, Category, Sub-Category, Segment, Ship Mode, Year.

## 3. Who does what, and why

The assignment says all four members must each own and be able to explain real code, and each must appear
in the video. The marks for individual ownership (2 marks) are awarded **per student**, so a split by
component keeps ownership clear and verifiable through commits.

| Member | Owns | Deliverables | Why this matters for marks |
|---|---|---|---|
| **1 - Data & Tools (L4)** | `src/data_loader.py`, `src/analytics_tools.py`, `tests/test_analytics_tools.py`, `scripts/run_member1_demo.py` | Clean data loading; 6 allowlisted tools; input validation; 14 unit tests; evidence transcript | Core implementation (4 marks): tool component + validation/error handling. Safety story: no eval, no writes. |
| **2 - Orchestrator (L1-L3)** | `src/orchestrator.py` | Input preprocessing; map user text to `(tool, args, filters)` using rules or an LLM; prompts/response rules; polite fallback for unsupported requests; format answers | Architecture (2) + core implementation (4): the goal-directed decision logic and response controls |
| **3 - Memory & UI (L5)** | `src/memory.py`, `src/app.py` | Per-session state that is *more than repeating the last message* (e.g. "only West", "now 2016", "clear filters"); CLI or Gradio chat; save transcripts | The brief explicitly requires a distinct, working memory mechanism and a runnable app |
| **4 - Testing, Docs, Report** | `tests/test_end_to_end.py`, `docs/`, `report/`, this README | 5 functional + 2 negative end-to-end tests with real outputs; two architecture diagrams; limitations; final PDF report; contribution matrix | Testing (1) + problem/use cases (1) + architecture evidence (2); report must match code and commits |

**Everyone (the assignment requires all of these):**
- At least one tested code component, one experimental/review artifact and one cross-module review.
- Real commits under your own name (commit IDs go into `CONTRIBUTIONS.md`).
- Explain and run your own part in the recorded video (12-20 min, Microsoft Stream), describe one technical challenge you solved.
- An individual AI-use declaration.

Adjust the split if your group prefers - just keep it recorded in `CONTRIBUTIONS.md`.

## 4. Required deliverables (from the assignment)

| # | Deliverable | Marks | Evidence |
|---|---|---|---|
| D1 | Problem definition + **5+ different use cases** (at least one multi-turn) | 1 | Report table |
| D2 | Architecture: 2 annotated diagrams, component description, tech-choice table, what context is kept between turns | 2 | `docs/`, report |
| D3 | Working Python app; all 5 use cases executed; real transcripts; video | 4 | Code, `evidence/transcripts/`, video |
| D4 | 7+ real tests (5 functional + 2 negative/edge), pass/fail table, limitations | 1 | Test table + logs |
| D5 | Per-member ownership matrix, commit IDs, video timestamps | 2 (individual) | `CONTRIBUTIONS.md`, commits, video |

Submission names: `Group_[ID]_A1_PhaseI_Report.pdf`; repository tag `assignment-1`; Microsoft Stream link in `STREAM_LINK.txt`.

**Suggested five use cases** (refine as a group): (1) overall totals, (2) top-N ranking, (3) trend over years,
(4) multi-turn follow-up with a carried filter (L5), (5) group comparison (e.g. discount by segment).
Plus negative tests: unsupported/unsafe request, unknown value (e.g. region "Atlantis"), empty result after filters.

## 5. Basics to learn before starting

You do not need deep AI knowledge. Learn these in roughly this order:

1. **Python basics** - functions, dicts, lists, modules/imports, virtual environments (`venv`, `pip`).
2. **pandas** - `read_csv`, filtering rows, `groupby`, `sum/mean`, `sort_values`. (~2 hours with the official "10 minutes to pandas".)
3. **Git/GitHub basics** - `clone`, `add`, `commit`, `push`, `pull`, branches. Commits are evidence of your individual work.
4. **Conversational AI concepts (from course L1-L5)** - what a conversation workflow/state is, intent -> action, controlled outputs, fallback handling.
5. **Tool / function calling (L4)** - an LLM or rule decides *which function to call with what arguments*; code validates and executes. Key safety idea: allowlists and input validation.
6. **Memory (L5)** - short-term conversation state (a dict) vs. long-term; how follow-up questions like "only West" depend on stored context.
7. **Unit testing** - Python `unittest`: one test per behaviour, including failing/edge cases.
8. **(Member 2/3 only)** Basic LLM API use *or* rule-based parsing (regex/keywords), and Gradio or a simple CLI loop.

Quick self-check: can you explain what `df.groupby("Region")["Sales"].sum()` returns, why we validate column names before using them, and what state must be kept for "now only West" to work?

## 6. Setup and run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```
Dataset: `data/superstore.csv` - the public "Sample - Superstore" file (no personal data).
Copy `.env.example` to `.env` only if an LLM key is needed; **never commit `.env`**.

Member 1 part (works today):
```bash
python -m unittest discover -s tests -v          # expect: Ran 14 tests ... OK
python scripts/run_member1_demo.py               # writes evidence/transcripts/member1_tool_demo.txt
```
Google Colab: upload `notebooks/member1_colab_test.ipynb`, run all cells, upload the CSV when asked.

Full app (after Members 2-3 finish): `python -m src.app` *(to be confirmed by Member 3)*.

## 7. Repository layout

```
src/            data_loader.py, analytics_tools.py (done) | orchestrator.py, memory.py, app.py (to do)
tests/          unit tests (done) + end-to-end tests (to do)
data/           superstore.csv
evidence/       transcripts/, screenshots/
notebooks/      member1_colab_test.ipynb
scripts/        run_member1_demo.py
docs/ report/   diagrams and final report (to do)
CONTRIBUTIONS.md  STREAM_LINK.txt  requirements.txt  .env.example
```

## 8. Academic integrity and AI use

The assignment deducts marks for blind copying from AI tools. Use AI for learning/debugging only,
make sure you understand, test and can explain every line you submit, and list AI assistance
(tool, purpose, what you changed and verified) in the report's AI-disclosure section.
Member 1's code was drafted with help from Claude (AI assistant) and then run and tested - record this in the disclosure.

## 9. Known limitations (update after testing)

- Only the six allowlisted operations; no joins, forecasting, or free-form SQL.
- Single dataset; read-only.
- Natural-language understanding, memory and UI are pending (Members 2-3).
