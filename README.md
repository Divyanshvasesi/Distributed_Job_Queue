# Distributed Job Queue

A lightweight background job queue built with **FastAPI**, **Redis**, and **RQ (Redis Queue)**.

Instead of making an HTTP request wait for slow work (like sending emails or calling flaky external APIs), the API pushes the job to Redis and responds immediately with a job ID. Separate worker processes pick up jobs in the background, retry them automatically on failure, and move permanently failed jobs to a Dead Letter Queue (DLQ) so nothing gets lost silently.

---

## How It Works

```text
  Browser / Client
         │
         │  POST /submit-job
         ▼
    FastAPI (main.py)  ──►  returns job_id right away
         │
         │  enqueues job
         ▼
   Redis Queue ("default")
         │
         │  BLPOP (blocking pop)
         ▼
   RQ Worker (run_worker.py)
         │
         ├── Success ──────────────────────► FinishedJobRegistry
         │
         └── Error ──► Retry (max 3x, 5s)
                          │
                          └── Still failing ► FailedJobRegistry (DLQ)
```

---

## Project Structure

- `main.py` — FastAPI server exposing the dashboard (`/`), live queue metrics (`/stats`), and job submission endpoint (`/submit-job`).
- `tasks.py` — The background task (`process_task`). Sleeps for 2 seconds to simulate I/O work and intentionally raises a `ValueError` ~50% of the time so you can actually see retries and the DLQ in action.
- `run_worker.py` — Starts an RQ `SimpleWorker` with the scheduler enabled. (`SimpleWorker` is used so it runs cleanly on Windows, where `os.fork()` isn't available.)
- `inspect_dlq.py` — CLI script to inspect jobs that exhausted all retries and landed in the `FailedJobRegistry` (shows job ID, timestamp, payload, and full traceback).
- `dashboard.html` — Single-file monitoring UI that polls `/stats` every 2 seconds and lets you submit test jobs directly from the browser.
- `requirements.txt` — Python dependencies.

---

## Getting Started

### 1. Start Redis

You need a Redis server running on `localhost:6379`. Using Docker is the quickest way:

```bash
docker run -d --name redis-queue -p 6379:6379 redis
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the API Server

```bash
python main.py
```

The dashboard will be available at `http://localhost:8000`, and the interactive API docs at `http://localhost:8000/docs`.

### 4. Start a Worker (in a new terminal)

```bash
python run_worker.py
```

You can start multiple workers in separate terminals to process jobs concurrently.

---

## Testing Retries & the Dead Letter Queue

1. Open `http://localhost:8000` and submit a few jobs using the form (or hit `POST /submit-job`).
2. Watch the worker terminal — each job takes ~2 seconds. Roughly half will fail on purpose with `Simulated Network Error`.
3. Failed jobs are retried up to **3 times** with a **5-second** wait between attempts (`Retry(max=3, interval=5)`).
4. If a job fails all 4 total attempts, it moves into the DLQ and the **Failed (DLQ)** counter on the dashboard increments.
5. Inspect the failed jobs and their tracebacks from the terminal:

```bash
python inspect_dlq.py
```

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the monitoring dashboard |
| `GET` | `/stats` | Returns live counts (`queued`, `finished`, `failed`) |
| `POST` | `/submit-job` | Enqueues a job with `{"email": "...", "message": "..."}` |

Example request:

```bash
curl -X POST http://localhost:8000/submit-job \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "message": "Welcome!"}'
```

---

## Notes & Next Steps

- **Why `SimpleWorker`?** Standard RQ workers fork a child process per job, which only works on Unix. On Linux/Docker in production, you can swap `SimpleWorker` for `rq.Worker` for per-job process isolation.
- **Simulated task logic:** `process_task` mocks work instead of sending real emails so anyone can run the queue locally without setting up SMTP credentials.
- **Future improvements:** Per-job status endpoint (`GET /job/{job_id}`), exponential backoff retries, Redis AOF persistence, and API key authentication.
