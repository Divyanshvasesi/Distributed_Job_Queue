import redis
from rq.worker import SimpleWorker

# Connect to the Redis container
redis_conn = redis.Redis(host='localhost', port=6379)

if __name__ == '__main__':
    # Pass the connection directly as an argument
    worker = SimpleWorker(['default'], connection=redis_conn)
    print("Starting Windows-friendly RQ worker with Scheduler...")
    
    # Turn on the scheduler here!
    worker.work(with_scheduler=True)