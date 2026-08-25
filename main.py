from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from redis import Redis
from rq import Queue
from rq.job import Retry
from rq.registry import FinishedJobRegistry, FailedJobRegistry
import uvicorn
import os

from tasks import process_task

# --- App Initialization ---
app = FastAPI(
    title="Distributed Job Queue API",
    description="A FastAPI service with real-time monitoring dashboard, retries, and DLQ support.",
    version="3.0.0",
)

# --- Redis & RQ Setup ---
redis_conn = Redis(host="localhost", port=6379, db=0)
task_queue = Queue("default", connection=redis_conn)


# --- Request Schema ---
class JobPayload(BaseModel):
    email: str
    message: str


# --- Routes ---
@app.get("/", response_class=HTMLResponse, tags=["Dashboard"])
def serve_dashboard():
    """Serves the real-time monitoring dashboard HTML page."""
    dashboard_path = os.path.join(os.path.dirname(__file__), "dashboard.html")
    with open(dashboard_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/stats", tags=["Monitoring"])
def get_stats():
    """
    Returns a live JSON snapshot of the queue state:
    - queued:   jobs currently waiting in the 'default' queue
    - finished: jobs that completed successfully (FinishedJobRegistry)
    - failed:   jobs that exhausted all retries and moved to DLQ (FailedJobRegistry)
    """
    finished_registry = FinishedJobRegistry("default", connection=redis_conn)
    failed_registry = FailedJobRegistry("default", connection=redis_conn)

    return {
        "queued": len(task_queue),
        "finished": finished_registry.count,
        "failed": failed_registry.count,
    }


@app.post("/submit-job", tags=["Jobs"])
def submit_job(payload: JobPayload):
    """
    Accepts a JSON payload and enqueues a background job into the RQ 'default' queue.

    Returns the Job ID which can be used to track the job's status.
    """
    try:
        job = task_queue.enqueue(
            process_task,
            payload.model_dump(),
            retry=Retry(max=3, interval=5),  # Retry up to 3x with 5s delay; exhausted jobs → DLQ
        )
        return {
            "status": "queued",
            "job_id": job.id,
            "queue": "default",
            "retry_policy": {"max_retries": 3, "interval_seconds": 5},
            "payload": payload.model_dump(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to enqueue job: {str(e)}")


# --- Entry Point ---
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
