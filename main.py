import logging
import traceback
from datetime import datetime

import uvicorn
from fastapi import FastAPI, Request
from fastapi.concurrency import asynccontextmanager
from fastapi.responses import JSONResponse
from google.adk.runners import InMemoryRunner
from google.cloud.logging import Client as LoggingClient
from google.genai.types import Content, Part
from pydantic import BaseModel

from monitor.agent import app as monitor_app
from monitor.settings import settings

runner = InMemoryRunner(app=monitor_app)
runner.auto_create_session = True

if settings.env == "dev":
    logging.getLogger().setLevel(logging.DEBUG)
else:
    client = LoggingClient()
    client.setup_logging()
    logging.getLogger().setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # Safely close runner and free up ADK/MCP resources on shutdown
    if runner:
        await runner.close()


app = FastAPI(lifespan=lifespan)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": str(exc), "type": type(exc).__name__, "traceback": traceback.format_exc()},
    )


@app.get("/health")
async def health_check():
    return {"status": "ok"}


class SchedulerRequest(BaseModel):
    prompt: str


@app.post("/run-monitor")
async def run_monitor(request: SchedulerRequest):
    if settings.env == "dev":
        response = ""
        for event in await runner.run_debug(request.prompt):
            if event.is_final_response() and event.content and event.content.parts:
                response = event.content.parts[0].text
                break
    else:
        session_id = f"utb-monitor-{int(datetime.now().timestamp())}"
        user_id = "utb-monitor"
        message = Content(
            role="user",
            parts=[Part(text=request.prompt)],
        )

        response = ""
        async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=message):
            if event.is_final_response() and event.content and event.content.parts:
                response = event.content.parts[0].text

    return {"status": "success", "response": response}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
