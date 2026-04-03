import uvicorn
from fastapi import FastAPI
from google.adk.runners import InMemoryRunner
from pydantic import BaseModel

from monitor import app

api = FastAPI()
runner = InMemoryRunner(app=app)


class SchedulerRequest(BaseModel):
    prompt: str


@api.get("/health")
async def health_check():
    return {"status": "ok"}


@api.post("/run-monitor")
async def run_monitor(request: SchedulerRequest):
    try:
        # Run the agent with the prompt provided by Cloud Scheduler
        response = await runner.run_debug(request.prompt)
        return {"status": "success", "response": response}
    except Exception as e:
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    uvicorn.run(api, host="0.0.0.0", port=8080)
