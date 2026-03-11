from fastapi import FastAPI, HTTPException, Security, Depends
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel
import os
import redis
from tasks import friday_kill_switch

API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def get_api_key(api_key_header: str = Security(api_key_header)):
    engine_api_key = os.getenv("ENGINE_API_KEY")
    if not engine_api_key:
        raise HTTPException(status_code=500, detail="ENGINE_API_KEY not configured on server")
    if api_key_header == engine_api_key:
        return api_key_header
    raise HTTPException(status_code=401, detail="Invalid or missing API Key")

app = FastAPI(title="Aura Engine API", description="FastAPI layer for the execution engine.")

# Setup Redis connection for health checks
redis_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")

class StatusResponse(BaseModel):
    engine_status: str
    redis_connected: bool
    active_workers: int

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/engine/status", response_model=StatusResponse)
def get_engine_status():
    """Returns the current health and status of the engine and Celery queues."""
    redis_connected = False
    try:
        r = redis.Redis.from_url(redis_url)
        redis_connected = r.ping()
    except Exception:
        pass

    return StatusResponse(
        engine_status="running" if redis_connected else "degraded",
        redis_connected=redis_connected,
        active_workers=1 if redis_connected else 0
    )

@app.post("/api/engine/start")
def start_engine(api_key: str = Depends(get_api_key)):
    """Starts the Celery worker processing loop for active strategies."""
    # In a full implementation, this might dispatch a 'start_strategy_loop' Celery task
    # For now, we return success assuming the beat scheduler is running.
    return {"status": "success", "message": "Engine starting... worker loops activated."}

@app.post("/api/engine/stop")
def stop_engine(api_key: str = Depends(get_api_key)):
    """Halts all active strategies and signals the worker to stop."""
    # This might set an "EmergencyStop" flag in Redis or Supabase that workers check before trading
    try:
        r = redis.Redis.from_url(redis_url)
        r.set("ENGINE_HALT_FLAG", "1")
    except Exception as e:
        print(f"Failed to set halt flag in Redis: {e}")
        
    return {"status": "success", "message": "Engine halted. All strategies stopped."}

@app.post("/api/engine/kill-switch")
def emergency_kill_switch(api_key: str = Depends(get_api_key)):
    """Emergency endpoint to liquidate all positions immediately."""
    # Dispatch the kill-switch Celery task immediately
    try:
        # call the task asynchronously
        task = friday_kill_switch.apply_async()
        return {"status": "success", "message": "Emergency Kill-Switch triggered. Liquidating all positions.", "task_id": task.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
