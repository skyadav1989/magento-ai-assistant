from agent import setup_agent
import asyncio

app = setup_agent()

async def main():
    inputs = {"messages": [("user", "search for window AC")]}
    config = {"configurable": {"thread_id": "123"}}
    
    print("Starting stream...")
    async for msg, metadata in app.astream(inputs, config=config, stream_mode="messages"):
        print(f"Type: {msg.type}, Content Type: {type(msg.content)}, Content: {msg.content!r}")

asyncio.run(main())
