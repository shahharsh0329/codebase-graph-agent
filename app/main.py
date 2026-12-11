"""HTTP API. Open http://localhost:8000/docs to try it."""
import logging
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pydantic_ai.messages import ToolCallPart

from app import graph
from app.agent import build_agent
from app.parser import parse_repo

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("codegraph")
app = FastAPI(title="Codebase graph agent")
REPOS = Path("repos").resolve()


class IndexRequest(BaseModel):
    repo: str  # folder name inside ./repos


class AskRequest(BaseModel):
    question: str


@app.post("/index")
def index(body: IndexRequest):
    path = (REPOS / body.repo).resolve()
    if not path.is_relative_to(REPOS) or not path.is_dir():
        raise HTTPException(404, f"No folder named {body.repo} inside ./repos")
    functions, calls = parse_repo(str(path))
    graph.load(functions, calls)
    return {"functions": len(functions), "calls": len(calls)}


@app.get("/functions")
def functions(q: str):
    return graph.search(q)


@app.get("/impact/{function_id}")
def impact(function_id: str):
    return graph.impact(function_id)


@app.post("/ask")
async def ask(body: AskRequest):
    start = time.perf_counter()
    try:
        result = await build_agent().run(body.question)
    except Exception as exc:
        log.exception("agent failed")
        raise HTTPException(502, f"Agent failed: {exc}")
    tools = [
        part.tool_name
        for message in result.all_messages()
        for part in message.parts
        if isinstance(part, ToolCallPart)
    ]
    seconds = round(time.perf_counter() - start, 2)
    log.info("question=%r tools=%s seconds=%s", body.question, tools, seconds)
    return {"answer": result.output, "tools_used": tools, "seconds": seconds}
