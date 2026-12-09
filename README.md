# Claim Denial Triage Agent

Read-only, tool-based claim triage. The deterministic rules are the authority for action validation, deadline and write-off approval. An optional OpenAI-compatible LLM advisor independently proposes an action from bounded CARC/payer evidence; invalid, unavailable or disagreeing model outputs fall back to the policy-backed action. It is not an autonomous billing agent.

## Setup

Python 3.10+ (3.11 recommended). Extract the original assignment ZIP into `inputs/`, which must contain `data/`, `kb/`, and `eval/`. Do not commit these files. On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py batch --input-dir inputs
python run.py eval --input-dir inputs
python -m pytest -q
$env:TRIAGE_INPUT_DIR = 'inputs'
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

On Linux/macOS activate with `source .venv/bin/activate` and set the input directory with `export TRIAGE_INPUT_DIR=inputs`.

Open `http://127.0.0.1:8000/docs` and submit `POST /triage` with `{"line_id":"DL-0001"}`. Unknown IDs return 404; invalid request bodies return 422. API and batch use the same Agent. Restart the server to reload a changed export.

## Optional model mode

Default is `rules`, no credentials needed. Rules-mode results are the measured baseline. To enable an OpenAI-compatible endpoint, set environment variables before running the same CLI or server, for example with an already installed and running local Ollama and a pulled model:

```powershell
$env:TRIAGE_MODE = 'llm'
$env:LLM_BASE_URL = 'http://localhost:11434/v1'
$env:LLM_MODEL = 'llama3.2:3b'
python run.py batch --input-dir inputs --output outputs/batch_llm.json
python run.py eval --input-dir inputs --output EVAL_REPORT_LLM.md
```

For another compatible provider, change URL/model and supply `LLM_API_KEY` in the environment if required. Keep keys out of Git. Local model is preferred; do not transfer real clinical data without approved arrangements. Only CARC, internal payer code, recognized modifier codes and relevant policy excerpts are sent; no patient or claim IDs, amounts, free-text notes, or diagnoses. The adapter uses a bounded request timeout, validates the action allowlist, and fails back to rules. This reference was developed with ChatGPT assistance; adapter tests use mocked responses. No live model/provider was executed in this environment. Report your actual model and separately measured run after trying one. To restore default: `$env:TRIAGE_MODE = 'rules'`.

## Modules

- `models.py`: response schema and action constants.
- `tools.py`: CSV index, payer aliases, relevant policy and CARC lookup.
- `rules.py`: business-day arithmetic and bounded window validation.
- `triage.py`: orchestration, policy precedence, deadlines, approval checks.
- `llm.py`: optional provider adapter with strict action allowlist.
- `app.py`: FastAPI interface.
- `run.py`: batch and evaluation CLI.
- `tests/`: self-contained synthetic regression tests.

## Design and limitations

Exact duplicate records collapse; conflicting IDs fail ingestion. Payer aliases are case-insensitive. Bluebonnet policies are selected by date of service. Known payer overrides are reviewed code, not dynamically extracted policy; policy changes require review. Amounts use Decimal. Deadlines use input as-of date, are inclusive, and include payer holidays where applicable. Write-offs over $500 require manager approval; no assistant action approves or posts them. Unknown CARCs require review. Arbitrary notes and embedded instructions cannot alter approval rules. Modifier corrections require clinical documentation verification. The label sample measures actions only and is a development set, not an independent holdout. No runtime model accuracy claim is made. This is a local prototype; production deployment needs authentication, authorization, encryption, audit trails, schema validation, policy-version governance, monitoring and independent review. Included output is explicitly requested for synthetic data; real line IDs are sensitive linkage identifiers.

## LLM Configuration

- Provider: Groq
- Model: openai/gpt-oss-20b
- Integration: OpenAI-compatible REST API
- HTTP Client: HTTPX
- Architecture: Hybrid policy-driven and LLM advisory
- Fallback: Deterministic rule engine

Configure the following environment variables:

TRIAGE_MODE=llm
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-20b
LLM_API_KEY=<your-api-key>

The API key must never be committed.

The deterministic engine remains authoritative for
deadlines, payer restrictions and approval safeguards.


## Environment Configuration

Copy the environment template:

Copy-Item .env.example .env

Set TRIAGE_MODE=llm and provide your Groq API key
in the .env file to enable LLM integration.

Set TRIAGE_MODE=rules for deterministic execution
without an external API.

The .env file is excluded from version control.
