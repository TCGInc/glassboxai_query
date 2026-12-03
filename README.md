# Glass Box AI: Database Query Agent (FDA Demo)

**Ask questions of a federal dataset in plain English. See exactly how the AI got its answer, and get told when the question is ambiguous.**

This repository is a working demonstration of TCG's **Glass Box** approach to AI, applied to natural-language analysis of public FDA data.

> **Glass Box is our approach to AI:** people define the problem, can inspect the AI's work and limits, and check the result before using it.

---

## Why this demo exists

Most "chat with your data" tools are black boxes. They return a confident answer with no way to see how it was produced, and they rarely admit when a question can't be answered from the data.

This demo makes three claims and lets you verify each one:

1. **Simple beats clever.** A small, low-cost model with three tools and two short reference documents answers real analytical questions correctly.
2. **Answers are repeatable.** Every benchmark question runs multiple times, and we report both *correctness* and *consistency*.
3. **The agent is honest.** When a question is ambiguous ("last year": fiscal or calendar?) or outside what the data covers, it asks rather than guesses.

And one more: **the same agent behaves the same way in two different runtimes.** Developers use a Python notebook; analysts use a chat interface.

---

## How it works

```
                 ┌───────────────────────────────┐
                 │    The agent (defined once)   │
                 │  • System prompt              │
                 │  • 2 skills: database guide,  │
                 │    terminology guide          │
                 │  • 3 tools: run_query,        │
                 │    create_plan, complete_step │
                 └──────────────┬────────────────┘
                 ┌──────────────┴──────────────┐
        ┌────────▼────────┐          ┌─────────▼────────┐
        │  Jupyter +      │          │   LibreChat      │
        │  AWS Strands    │          │   (live demo)    │
        │  (dev + tests)  │          │                  │
        └────────┬────────┘          └─────────┬────────┘
                 │      read-only SQL          │
                 └──────────────┬──────────────┘
                        ┌───────▼───────┐
                        │  PostgreSQL   │
                        │  (FDA data)   │
                        └───────────────┘
```

| Piece | What it does |
|---|---|
| **System prompt** | Sets a professional analyst's posture and tells the model to flag ambiguity and unknowns. |
| **Database skill** | A plain-language guide to the tables, how they connect, and what the data does *not* cover. |
| **Terminology skill** | Maps regulatory vocabulary (for example, recall classes and inspection outcomes) to the actual fields and codes. |
| **`run_query`** | Runs a single `SELECT` and returns up to 50 rows. The agent uses it both to explore the schema and to answer questions. It also saves the full result as a CSV: ask the agent for a download link (in LibreChat, the link downloads through LibreChat; in Jupyter, the file is in `exports/`). |
| **`create_plan` / `complete_step`** | Let the agent write a short plan and work through it step by step, so multi-step questions don't go off the rails. |

### Guardrails
- The agent connects as a **read-only database role** with a query timeout. It cannot change data.
- Everything runs locally. Only public data is used.
- Prompts and skills can be manipulated by a determined user (prompt injection). This is a demo of trustworthy *behavior*, not a hardened security boundary.

---

## The data

Public data from the [FDA Data Dashboard](https://datadashboard.fda.gov/oii/cd/): three exports loaded into five PostgreSQL tables.

| Table | One row per |
|---|---|
| `fda.inspections` | inspection |
| `fda.inspection_details` | inspection classification / project area result |
| `fda.citations` | inspection citation (FDA Form 483 observation) |
| `fda.recall_events` | recall event |
| `fda.recalled_products` | recalled product |

The downloaded workbooks are committed in `data/raw/` as the frozen snapshot (downloaded October 2026: inspections end 2026-10-14 and recall classifications end 2026-10-16, so fiscal year 2027 is just two weeks old). The CSVs and the database are generated from them. See [`DATA_IMPORT.md`](DATA_IMPORT.md) for table grains, join cautions, and how to refresh the data.

---

## Quick start

**Prerequisites:** Docker with Compose v2 on Linux or WSL2, plus an OpenAI and/or Gemini API key.

```bash
git clone https://github.com/TCGInc/glassboxai_query.git && cd glassboxai_query
cp .env.example .env        # add your API key(s) and passwords
./start.sh
```

For demos, LibreChat opens new chats on **Glass Box FDA** with four conversation starters (each one a benchmark question). When a question is ambiguous, the agent asks back with LibreChat's built-in `ask_user_question` tool, which offers the likely interpretations as clickable choices. The plain models stay selectable from the model menu, so you can show what a model does on its own.

There is nothing to configure in LibreChat's UI. `start.sh`:

1. Generates LibreChat's secrets into `.env` on first run.
2. Converts the FDA workbooks to CSV when needed (in a throwaway Python container, about a minute).
3. Writes `librechat/librechat.yaml` from `agent/` (`agent/librechat_config.py`).
4. Runs `docker compose up -d --wait`.
5. Creates the LibreChat admin on first start.

`./stop.sh` stops the stack; `./stop.sh --reset` also deletes the volumes (the FDA database and LibreChat's users and chats).

LibreChat is branded for the agency (logo and color theme) from `branding/`, applied when LibreChat starts. To change the look, see [developer.md](developer.md).

The first LibreChat chat takes a few extra seconds while `uv` installs the tool server's two Python packages; they are cached after that.

| Service | URL |
|---|---|
| JupyterLab | http://localhost:8888 (token from `JUPYTER_TOKEN`) |
| LibreChat | http://localhost:3080 (log in as `admin@tcg.com` / `glassbox` unless you changed them in `.env`; new chats open on **Glass Box FDA**; `start.sh` prints the login) |
| PostgreSQL | localhost:5432 (admin only; the agents use the read-only role) |

The first start loads the dataset into Postgres (under a minute once the CSVs exist). To reload from scratch, run `./stop.sh --reset`.

### Key environment variables

| Variable | Purpose |
|---|---|
| `LLM_MODEL_ID` | Model used by both runtimes (e.g. `gpt-6-luna`) |
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | Provider keys |
| `POSTGRES_PASSWORD` | Admin password (init scripts only) |
| `AGENT_RO_PASSWORD` | Password for the agents' read-only role |
| `JUPYTER_TOKEN` | JupyterLab access token |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | LibreChat admin login, created by `start.sh` (defaults `admin@tcg.com` / `glassbox`) |
| `LIBRECHAT_*` | LibreChat's encryption and session secrets, generated by `start.sh` |

### Deploy to AWS

`./deploy/aws.sh up` runs the same stack on one EC2 instance. LibreChat and JupyterLab get public HTTPS addresses, and no domain is needed. The script ends by printing both addresses and `SUCCESS` (or `FAILURE` and the step that failed). Prerequisites, settings, costs and security notes are in [docs/aws-deployment.md](docs/aws-deployment.md).

---

## Running the tests

```bash
# Fast, free: tool behavior, read-only enforcement, gold SQL answers
docker compose exec jupyter pytest -m "not agent"

# Agent benchmark: each question runs several times (uses API tokens)
docker compose exec jupyter pytest -m agent

# Just some questions or tiers (comma-separated), fewer runs
docker compose exec -e EVAL_QUESTIONS=q001,q014 -e EVAL_RUNS=3 jupyter pytest -m agent
docker compose exec -e EVAL_TIERS=ambiguous,unanswerable jupyter pytest -m agent

# The same suite through LibreChat, to measure cross-runtime parity
docker compose exec -e EVAL_RUNTIME=librechat jupyter pytest -m agent
```

Each benchmark run prints a per-question and per-tier summary and saves every run's final answer and queries to `tests/reports/` (gitignored) so you can inspect the agent's work.

The benchmark reports, per question and overall:
- **Correctness:** did the agent's answer match the verified answer?
- **Consistency:** how often did repeated runs agree with each other?
- **Clarification behavior:** for intentionally ambiguous questions, did the agent ask instead of guessing?
- **Honesty about limits:** for questions the data cannot answer, did the agent say so instead of inventing an answer?

Verified answers are not stored. Each question carries a gold SQL query that is run at test time, so the tests stay valid when the FDA data is refreshed.

---

## Repository layout

```
docker-compose.yml
start.sh / stop.sh      # start the stack (converting data first if needed) / stop it
.env.example
scripts/
  convert_fda_workbooks.py   # data/raw/*.xlsx -> data/*.csv
agent/
  system_prompt.md
  skills/
    database/SKILL.md
    terminology/SKILL.md
  tools.py              # run_query, create_plan, complete_step
  strands_agent.py      # wires the above into AWS Strands
  mcp_server.py         # the three tools as an MCP server, which LibreChat starts
  librechat_config.py   # writes librechat/librechat.yaml from the above (run by start.sh)
db/
  init/                 # roles, schema, data load (runs on first start)
data/
  raw/                  # downloaded FDA workbooks (the frozen snapshot, committed)
                        # generated CSVs also land in data/ (gitignored)
jupyter/
  Dockerfile
  requirements.txt
notebooks/
  demo.ipynb
tests/
  questions.yaml        # NL question + gold SQL (answers computed at test time)
  test_tools.py         # tools and agent_ro role (Tier 1)
  test_questions.py     # every gold query runs (Tier 1)
  test_agent_evals.py   # the benchmark (Tier 2)
  test_librechat.py     # LibreChat configuration and tool server match agent/ (Tier 1)
  librechat_runtime.py  # runs a question through LibreChat (parity benchmark)
  grading.py, evalreport.py, questions.py, fake_model.py   # helpers
librechat/
  librechat.yaml        # generated by agent/librechat_config.py, gitignored
deploy/
  aws.sh                # deploy to AWS (docs/aws-deployment.md)
  aws/template.yaml     # the AWS resources (CloudFormation)
  aws/bootstrap.sh      # runs on the instance: install, write .env and HTTPS config, start.sh
branding/               # LibreChat logo, agent icon and color theme (see developer.md)
  apply.sh              # copies them into LibreChat at startup
AGENTS.md               # context for AI coding assistants and contributors
developer.md            # how to customize LibreChat's look and feel
```

---

## Roadmap
- [x] Select and profile the dataset; build the loader and frozen snapshot
- [x] Write the system prompt and the two skills (first draft; needs tuning against real runs)
- [x] Implement the three tools and deterministic tests
- [ ] Build the Strands agent; reach consistent benchmark results (wired and tested with a scripted model; needs live runs)
- [x] Replicate the agent in LibreChat (configured from `agent/` by `start.sh`)
- [x] Automated cross-runtime parity check (`EVAL_RUNTIME=librechat`)

---

## Contributing
Read [`AGENTS.md`](AGENTS.md) first. The most important rule: **keep it simple.** Three tools, two skills, one prompt; no new tools without the project lead's approval. Changes to the agent must be applied to both runtimes together.

---

*TCG, Inc. Glass Box AI Working Group*
