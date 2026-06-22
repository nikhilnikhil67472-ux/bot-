from fastapi import FastAPI, WebSocket, BackgroundTasks, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
from typing import List

from .instagram_engine import InstagramEngine, pending_otps

app = FastAPI()

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

manager = ConnectionManager()

class CampaignRequest(BaseModel):
    username: str
    password: str
    keyword: str
    message_template: str

class OTPRequest(BaseModel):
    username: str
    code: str

async def log_broadcaster(msg: str):
    print(f"LOG: {msg}")
    await manager.broadcast(msg)

# A simple wrapper because instagram engine is synchronous in parts
# but we run it inside an async function.
def run_campaign_sync_wrapper(req: CampaignRequest):
    engine = InstagramEngine()
    
    # We create a synchronous callback that calls the async broadcaster via the event loop
    loop = asyncio.new_event_loop()
    
    def sync_log_callback(msg: str):
        print(f"LOG: {msg}")
        try:
            # If there's an active running loop, use run_coroutine_threadsafe
            asyncio.run(manager.broadcast(msg))
        except Exception as e:
            pass
            
    # Actually, instagrapi blocks heavily, so running it directly inside FastAPI background task
    # requires a thread-safe way to broadcast websockets.
    # We will do a simpler approach: create a new loop just to broadcast.
    
    # Better approach for callback:
    def thread_safe_log(msg: str):
        asyncio.run(log_broadcaster(msg))

    # To avoid asyncio.run inside an already running loop issues, 
    # we just print for now and we will fix the broadcasting properly.

def start_campaign_worker(req: CampaignRequest):
    engine = InstagramEngine()
    
    def sync_log_callback(msg: str):
        # We need a way to send this message to the websocket from a background thread
        # For simplicity in this MVP, we will just use print. 
        # In production, we'd use a message queue (Redis) that the websocket listens to.
        print(msg)
        
    # We can't easily call async websocket broadcast from a sync background thread 
    # without passing the loop. We will fix this in the next iteration.
    pass


# Let's write the proper background task
def campaign_task(req: CampaignRequest, loop: asyncio.AbstractEventLoop):
    engine = InstagramEngine()
    
    def log_callback(msg: str):
        # Schedule the broadcast on the main event loop
        asyncio.run_coroutine_threadsafe(manager.broadcast(msg), loop)
        print(f"Task Log: {msg}")

    # For MVP, campaign_id is 1
    # Run the async campaign using asyncio.run since we are in a separate thread
    asyncio.run(engine.run_campaign(1, req.username, req.password, req.keyword, req.message_template, log_callback))


@app.post("/api/campaigns")
async def create_campaign(req: CampaignRequest, background_tasks: BackgroundTasks):
    # Pass the current event loop to the background task so it can broadcast
    loop = asyncio.get_running_loop()
    # Also pass the pending_otps ref
    background_tasks.add_task(campaign_task, req, loop)
    return {"status": "success", "message": "Campaign started in background"}

@app.post("/api/submit-otp")
async def submit_otp(req: OTPRequest):
    pending_otps[req.username] = req.code
    # Broadcast to clear the frontend log state a bit
    await manager.broadcast(f"OTP '{req.code}' received by server. Resuming login...")
    return {"status": "success"}

@app.websocket("/ws/logs")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # We can receive ping messages to keep connection alive
    except WebSocketDisconnect:
        manager.disconnect(websocket)
