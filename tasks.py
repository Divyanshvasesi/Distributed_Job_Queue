import time
import random


def process_task(payload: dict):
    """
    A dummy task function that simulates processing work.

    Deliberately raises a ValueError 50% of the time to simulate
    a flaky network or API failure, enabling retry and DLQ testing.

    Args:
        payload (dict): A dictionary containing job data, e.g.:
                        {"email": "user@example.com", "message": "Hello!"}
    """
    email = payload.get("email", "unknown")
    message = payload.get("message", "")

    print(f"[Worker] Starting task for: {email}")
    print(f"[Worker] Message: {message}")

    # Simulate work
    time.sleep(2)

    # 50% chance of simulated failure
    if random.random() < 0.5:
        print(f"[Worker] ❌ Simulated failure for: {email}")
        raise ValueError("Simulated Network Error")

    print(f"[Worker] ✅ Task completed successfully for: {email}")
    return {"status": "success", "email": email}
