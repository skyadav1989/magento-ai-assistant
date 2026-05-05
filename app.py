import os
import uuid
from typing import Optional

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import json
import asyncio
from pydantic import BaseModel
from dotenv import load_dotenv

# Load env before agent setup
load_dotenv()




from agent import setup_agent

app = FastAPI(title="Magento AI Assistant API")

# Mount the static directory to serve HTML, CSS and JS
static_path = os.path.join(os.path.dirname(__file__), "static")
# Create static directory if missing
os.makedirs(static_path, exist_ok=True)

app.mount("/static", StaticFiles(directory=static_path), name="static")

# Initialize LangGraph
langgraph_app = setup_agent()

class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None

@app.get("/", response_class=HTMLResponse)
async def read_root():
    index_path = os.path.join(static_path, "index.html")
    try:
        with open(index_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Index missing. Please ensure index.html exists in /static.</h1>", status_code=404)

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    # Ensure thread_id exists for context persistence
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    # Check for API Key presence
    if not os.getenv("GOOGLE_API_KEY"):
        return {
            "response": "⚠️ Error: GOOGLE_API_KEY is missing from the environment.",
            "thread_id": thread_id
        }
        
    inputs = {"messages": [("user", req.message)]}
    
    try:
        # Run agent
        for event in langgraph_app.stream(inputs, config=config, stream_mode="values"):
            pass
            
        # Get final state
        state = langgraph_app.get_state(config)
        agent_response = state.values["messages"][-1].content
        
        return {
            "response": agent_response,
            "thread_id": thread_id
        }
        
    except Exception as e:
        return {
            "response": f"⚠️ An internal error occurred: {str(e)}",
            "thread_id": thread_id
        }

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            req_data = json.loads(data)
            message = req_data.get("message")
            thread_id = req_data.get("thread_id") or str(uuid.uuid4())
            
            if not os.getenv("GOOGLE_API_KEY"):
                await websocket.send_json({
                    "chunk": "⚠️ Error: GOOGLE_API_KEY is missing from the environment.",
                    "thread_id": thread_id,
                    "done": True
                })
                continue
                
            config = {"configurable": {"thread_id": thread_id}}
            inputs = {"messages": [("user", message)]}
            
            try:
                # Run the agent in a thread to avoid blocking, since agent.py uses sync .invoke()
                state = await asyncio.to_thread(langgraph_app.invoke, inputs, config)
                agent_response = state["messages"][-1].content
                if not isinstance(agent_response, str):
                    agent_response = str(agent_response)
                
                # Stream the response word by word for real-time UI effect and TTS buffering
                words = agent_response.split(" ")
                for i, word in enumerate(words):
                    chunk = word + (" " if i < len(words) - 1 else "")
                    await websocket.send_json({
                        "chunk": chunk,
                        "thread_id": thread_id,
                        "done": False
                    })
                    await asyncio.sleep(0.02)  # Slight delay to stream smoothly
                
                # Send completion signal
                await websocket.send_json({
                    "chunk": "",
                    "thread_id": thread_id,
                    "done": True
                })
            except Exception as e:
                await websocket.send_json({
                    "chunk": f"\n⚠️ An internal error occurred: {str(e)}",
                    "thread_id": thread_id,
                    "done": True
                })
    except WebSocketDisconnect:
        print("WebSocket client disconnected")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
