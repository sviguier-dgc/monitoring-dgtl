import os
from dotenv import load_dotenv

# Load env variables before importing anything that might instantiate ADK clients
load_dotenv(os.environ.get("DOTENV_PATH"))

from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

runner = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize ADK runner inside the FastAPI lifespan.
    This ensures that the google-genai client (created when the agents are instantiated)
    is bound to the running asyncio event loop, preventing cleanup errors like
    AttributeError: 'BaseApiClient' object has no attribute '_async_httpx_client'
    """
    global runner
    from google.adk.runners import InMemoryRunner

    from monitor import app as monitoring_app

    runner = InMemoryRunner(app=monitoring_app)
    yield
    # Explicitly close or cleanup the runner if needed
    runner = None


app = FastAPI(lifespan=lifespan)


class SchedulerRequest(BaseModel):
    prompt: str


@app.get("/health")
async def health_check():
    import os
    
    secret_content = "unknown"
    try:
        if os.path.exists("/run/secrets/.env"):
            with open("/run/secrets/.env", "r") as f:
                content = f.read()
                # just get keys to avoid printing full secret
                secret_content = ",".join([line.split("=")[0] for line in content.split("\n") if "=" in line])
    except Exception as e:
        secret_content = str(e)
        
    return {
        "status": "ok",
        "vertex_ai_enabled": os.environ.get("GOOGLE_GENAI_USE_VERTEXAI") == "1",
        "project": os.environ.get("GOOGLE_CLOUD_PROJECT"),
        "location": os.environ.get("GOOGLE_CLOUD_LOCATION"),
        "dotenv_path": os.environ.get("DOTENV_PATH"),
        "secret_exists": os.path.exists("/run/secrets/.env") if os.environ.get("DOTENV_PATH") else False,
        "secret_keys": secret_content
    }


@app.post("/run-monitor")
async def run_monitor(request: SchedulerRequest):
    try:
        # Run the agent with the prompt provided by Cloud Scheduler
        response = await runner.run_debug(request.prompt)
        return {"status": "success", "response": response}
    except Exception as e:
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
