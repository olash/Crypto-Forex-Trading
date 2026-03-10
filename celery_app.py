import os
from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv

load_dotenv()

# We configure Celery to use Redis as the message broker.
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    'trading_worker',
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['tasks']
)

# Optional configuration, e.g., rate limits
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='America/New_York',
    enable_utc=True,
    # Configure Celery Beat Schedule
    beat_schedule={
        'friday_kill_switch': {
            'task': 'tasks.friday_kill_switch',
            # Every Friday at 4:00 PM EST (16:00)
            'schedule': crontab(hour=16, minute=0, day_of_week='friday'),
        },
        'detect_market_regime': {
            'task': 'tasks.run_ai_regime',
            # Every 5 minutes
            'schedule': crontab(minute='*/5'),
        },
    }
)

if __name__ == '__main__':
    celery_app.start()
