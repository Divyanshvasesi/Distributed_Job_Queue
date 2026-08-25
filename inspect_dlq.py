"""
inspect_dlq.py — Dead Letter Queue (DLQ) Inspector

Connects to Redis and reads the FailedJobRegistry for the 'default' queue.
Prints all permanently failed jobs (those that exhausted all retries),
including their Job IDs, failure timestamps, and exact exception messages.

Usage:
    python inspect_dlq.py
"""

import redis
from rq import Queue
from rq.registry import FailedJobRegistry
from rq.job import Job
from datetime import datetime, timezone


def inspect_dlq():
    # --- Connect to Redis ---
    redis_conn = redis.Redis(host="localhost", port=6379, db=0)

    # --- Access the FailedJobRegistry (the DLQ) for the 'default' queue ---
    queue = Queue("default", connection=redis_conn)
    registry = FailedJobRegistry("default", connection=redis_conn)

    job_ids = registry.get_job_ids()

    if not job_ids:
        print("✅ Dead Letter Queue is empty — no permanently failed jobs.")
        return

    print(f"💀 Dead Letter Queue — {len(job_ids)} permanently failed job(s)\n")
    print("=" * 70)

    for job_id in job_ids:
        try:
            job = Job.fetch(job_id, connection=redis_conn)

            # Convert the ended_at timestamp to a human-readable local time
            failed_at = job.ended_at
            if failed_at:
                # ended_at is a UTC datetime object
                failed_at_str = failed_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            else:
                failed_at_str = "Unknown"

            # Extract the exception details
            exc_info = job.exc_info or "No exception info available"

            print(f"  Job ID    : {job.id}")
            print(f"  Failed At : {failed_at_str}")
            print(f"  Retries   : {job.retries_left} retries left when moved to DLQ")
            print(f"  Payload   : {job.args}")
            print(f"  Exception :")
            # Indent the traceback for readability
            for line in exc_info.strip().splitlines():
                print(f"    {line}")
            print("-" * 70)

        except Exception as e:
            print(f"  ⚠️  Could not fetch job {job_id}: {e}")
            print("-" * 70)


if __name__ == "__main__":
    inspect_dlq()
