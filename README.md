<img src="frontend/wordmark.svg" alt="" width="280">

# Traverse

A study assistant for data structures and algorithms. It runs entirely on your own computer.

- **Ask:** questions are answered from the course notes, with the exact passages shown so you can check them.
- **Problems:** solve 44 problems in the browser. Your code runs against real test cases, and trees and linked lists are drawn so you can see what went wrong. The AI can also write new problems.

Topics: arrays, strings, linked lists, stacks and queues, binary search, sorting, recursion, graphs, dynamic programming, trees, BSTs, AVL trees and heaps.

## Run it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [Ollama](https://ollama.com/download), both running.

```
git clone https://github.com/Sumit1621/DSA_COACH_TREE.git
cd DSA_COACH_TREE
docker compose up --build
```

Open <http://localhost:8501>. The first start downloads a few GB; the top bar shows what is still loading. Stop with `Ctrl + C`.

If Ollama is not installed, `docker-compose.yml` explains how to use a bundled one instead.

### Settings

All optional, in a file named `.env` (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_MODEL` | `llama3.2:latest` | Chat model. A larger one gives better answers. |
| `OLLAMA_BASE_URL` | the Ollama on this computer | Use a different Ollama server |
| `APP_PORT` | `8501` | Port in the browser |
| `DB_PASSWORD` | a local default | Fixed when the database is first created |

## How it works

```
Browser (frontend/)
   |  JSON API, answers streamed line by line
   v
Web server (backend/server.py)
   |
   +-- Ask ------> Supervisor --> Coach agent ----> hybrid search --> PostgreSQL + BM25
   |                    |              |
   |                    |              +----------> Ollama
   |                    +--> Exercise agent
   |
   +-- Problems -> Exercise agent --> test runner (separate process)
                        |
                        +-----------> Ollama (AI-written exercises, feedback, hints)
```

**Retrieval.** Files in `knowledge_base/` are split into 200-word chunks with a 40-word overlap, embedded with `all-MiniLM-L6-v2` and stored in PostgreSQL with pgvector. A question runs a semantic search (cosine distance, HNSW index) and a BM25 keyword search. The two scores are combined with equal weight. The index is rebuilt automatically when the files change.

**Agents.** The coach is a LangGraph workflow that searches the notes and then answers. It does not rely on tool calling, because small local models often get it wrong. The supervisor routes chat messages with fixed rules. The exercise agent generates, checks and grades exercises.

**Grading.** Submitted code runs in a separate process with time and memory limits. The verdict comes from the test results, never from the model, which only explains them.

**AI-written exercises.** The model also writes a hidden reference solution. The exercise is shown only if running that solution confirms the test cases. Otherwise a built-in one is used.

## Project structure

```
backend/
  server.py        web server and API
  startup.py       prepares the notes and the model in the background
  cli.py           chat in the terminal
  agents/          supervisor, coach and exercise agents
  practice/        exercise bank and test runner
  rag/             ingestion, embeddings and hybrid search
frontend/          interface (plain HTML, CSS and JavaScript)
knowledge_base/    notes and question sets
tests/
```

To add material, put PDF, Markdown, text, Python, CSV, JSON or notebook files in `knowledge_base/` and run the start command again.

## Develop

Needs Python 3.12, a PostgreSQL server with pgvector, and Ollama. Copy `.env.example` to `.env` and set the database password.

```
pip install -r requirements.txt pytest
python -m backend.server
pytest
```

The tests need neither the database nor Ollama.

## Limits

- Chats and progress are kept in memory and are lost when the app restarts.
- There are no user accounts. The app listens on `localhost` only.
- Running code in a separate process stops hangs and crashes. It is not a complete sandbox against malicious code, so do not expose the app to the internet as it is.
