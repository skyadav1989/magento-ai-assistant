import os
import uuid
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from agent import setup_agent

def main():
    print("=====================================================")
    print("Welcome to the AI eCommerce Shopping Assistant (Magento Wrapper)!")
    print("Type 'exit' or 'quit' to end the conversation.\n")
    
    if not os.getenv("GOOGLE_API_KEY"):
        print("WARNING: GOOGLE_API_KEY is not set. The LLM will fail unless configured.")
        print("Please configure your .env file with GOOGLE_API_KEY=your_key")
        print("Or if using OpenAI, adjust agent.py accordingly.")
        print("=====================================================")
    
    app = setup_agent()
    
    # Generate a unique thread ID for this session
    # This allows LangGraph to maintain memory across the interaction loop
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    while True:
        try:
            user_input = input("You: ")
        except (KeyboardInterrupt, EOFError):
            break
            
        if user_input.lower() in ['exit', 'quit']:
            print("Goodbye!")
            break
            
        if not user_input.strip():
            continue
            
        # The user's input is added into the graph's state
        inputs = {"messages": [("user", user_input)]}
        
        try:
            print("\nThinking...")
            
            # Run the agent tracking state
            for event in app.stream(inputs, config=config, stream_mode="values"):
                pass
                
            # After streaming is done, fetch the final state message
            state = app.get_state(config)
            agent_response = state.values["messages"][-1]
            
            print(f"\nAssistant:\n{agent_response.content}\n")
            print("-" * 50)
            
        except Exception as e:
            print(f"\n[Error during execution]: {e}")
            print("Did you configure your API keys properly?\n")

if __name__ == "__main__":
    main()
