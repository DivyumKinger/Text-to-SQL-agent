# Self-Correcting Text-to-SQL Agent (Evaluator-Optimizer)

A minimal, interview-ready Text-to-SQL agent built with **plain Python**, **lightweight LangChain** (`ChatOpenAI`, `ChatPromptTemplate`, `.with_structured_output()`), **SQLite**, and **Streamlit**—with no heavy agent frameworks (`LangGraph`, `CrewAI`, or `AgentExecutor`).

## Architecture

The agent implements an explicit **Evaluator-Optimizer** loop in [`agent.py`](agent.py):

1. **Plan & Generate (`SQLPlan`)**: Uses `ChatOpenAI.with_structured_output(SQLPlan)` to produce `reasoning`, `sql`, and `is_answerable` from the live SQLite schema (`get_schema()`), the user question, and any prior SQLite error messages.
2. **Answerability Check**: If `is_answerable` is `False`, the loop stops immediately and explains why.
3. **Deterministic Guardrails (`guardrails.py`)**: Validates that the SQL is a single `SELECT` (or `WITH ... SELECT`) statement with no forbidden keywords or stacked queries. Blocked queries are refused immediately without retrying.
4. **Read-Only Execution & Self-Correction**: Executes the query against `store.db` using SQLite's read-only URI mode (`file:store.db?mode=ro`) capped at 50 rows. If SQLite raises an error, the exact error message is appended to the conversation history and the loop retries (up to `max_retries = 3`).
5. **Answer Synthesis**: Once rows are returned, a final `ChatOpenAI` call summarizes the results into a concise natural-language answer.

## Project Structure

- `db.py` — Idempotently creates and seeds `store.db` (`customers`, `products`, `orders`, `order_items`) and provides `get_schema()`.
- `guardrails.py` — Deterministic SQL validator and read-only SQLite executor.
- `agent.py` — Explicit Evaluator-Optimizer loop returning `AgentResult`.
- `app.py` — Streamlit UI with live schema viewer, sample demo buttons, step-by-step execution trace, and results table.
- `eval.py` — 15-case CLI evaluation suite (5 simple, 5 medium `JOIN`/aggregation, 3 unanswerable, 2 prompt injection/security).
- `requirements.txt` & `.env.example` — Dependencies and OpenAI/OpenRouter configuration template.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set your `OPENAI_API_KEY`, `OPENAI_BASE_URL` (OpenAI or OpenRouter), and `MODEL_NAME`.

Initialize the database (also happens automatically on app/eval startup):

```bash
python3 db.py
```

## Running the App & Evaluations

Start the Streamlit UI:

```bash
streamlit run app.py
```

Run the 15-case CLI evaluation suite:

```bash
python3 eval.py
```

## Safety Guardrails

[`guardrails.py`](guardrails.py) enforces defense-in-depth before any query touches SQLite:

- **Statement allowlist**: Only single `SELECT` or `WITH ... SELECT` queries are permitted.
- **Keyword & stacking blocklist**: Rejects `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `ATTACH`, `PRAGMA`, `VACUUM`, `REPLACE`, `CREATE`, `DETACH`, `REINDEX`, SQL comments (`--`, `/* */`), and stacked queries (`;`).
- **Read-only URI connection**: Opens SQLite with `file:store.db?mode=ro` (`uri=True`) so writes are impossible even at the database driver level.
- **Row cap**: Limits fetched results to 50 rows (`fetchmany(50)`).
