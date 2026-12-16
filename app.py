import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = {name: os.getenv(name, "").strip() for name in ("API_KEY", "BASE_URL", "MODEL")}
    missing = [name for name, value in settings.items() if not value]
    if missing:
        raise RuntimeError("Missing environment variables: " + ", ".join(missing))

    app.state.model = settings["MODEL"]
    async with httpx.AsyncClient(
        base_url=settings["BASE_URL"].rstrip("/") + "/",
        headers={"Authorization": f"Bearer {settings['API_KEY']}"},
        timeout=httpx.Timeout(120, connect=10),
    ) as client:
        app.state.client = client
        yield


app = FastAPI(title="LLM Ask Proxy", lifespan=lifespan)


class Question(BaseModel):
    query: str = Field(pattern=r"\S")


class Answer(BaseModel):
    answer: str


@app.post("/ask")
async def ask(question: Question, request: Request) -> Answer:
    state = request.app.state
    try:
        response = await state.client.post(
            "chat/completions",
            json={
                "model": state.model,
                "messages": [{"role": "user", "content": question.query}],
            },
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Empty model response")
    except httpx.TimeoutException:
        raise HTTPException(504, "LLM request timed out") from None
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        raise HTTPException(502, "LLM request failed or returned an invalid answer") from None
    return Answer(answer=content)
