# Codebase graph agent

Parses a Python repository into a Neo4j call graph, then lets an LLM agent answer
questions such as "what breaks if I change this function?"

Python (ast), FastAPI, Neo4j, PydanticAI, Gemini, Docker Compose.

## Run
    cp .env.example .env        # add your Gemini API key
    docker compose up --build
    # open http://localhost:8000/docs, POST /index with {"repo": "sample_shop"}

## How it works
parser.py -> graph.py (Neo4j) -> agent.py (3 tools) -> main.py (API)

## Limits
Calls are resolved statically: calls through variables (`invoice.total()`),
inheritance and dynamic dispatch are missed. One repo is indexed at a time.

## Evaluation
`python eval/run_eval.py`

## Results
10-question evaluation on the bundled sample repo: 8/10 before handling
`ClassName(...).method()` calls, 10/10 after (average 2.6 s per answer).