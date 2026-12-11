"""The AI agent: an LLM that can only learn about the code through three graph tools."""
import os

from pydantic_ai import Agent

from app import graph

INSTRUCTIONS = """You answer questions about a Python codebase.
Always use the tools; never guess. Start with search_functions to get the exact id.
For "what breaks if I change X", call who_calls and list each caller with its file and hop count.
If the tools return nothing, say you could not find it."""


def search_functions(text: str) -> list[dict]:
    """Find functions whose full name contains this text."""
    return graph.search(text)


def get_source(function_id: str) -> list[dict]:
    """Read the source code of one function."""
    return graph.source(function_id)


def who_calls(function_id: str) -> list[dict]:
    """List direct and indirect callers of a function."""
    return graph.impact(function_id)


def build_agent(model=None) -> Agent:
    return Agent(
        model or os.getenv("MODEL", "google:gemini-3.5-flash-lite"),
        instructions=INSTRUCTIONS,
        tools=[search_functions, get_source, who_calls],
    )
