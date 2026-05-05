import asyncio
import websockets
import json
import uuid

async def test_ws():
    uri = "ws://localhost:8000/ws/chat"
    async with websockets.connect(uri) as websocket:
        req = {
            "message": "search for window AC",
            "thread_id": str(uuid.uuid4())
        }
        await websocket.send(json.dumps(req))
        
        while True:
            response = await websocket.recv()
            print("Received:", response)
            data = json.loads(response)
            if data.get("done"):
                break

asyncio.run(test_ws())
