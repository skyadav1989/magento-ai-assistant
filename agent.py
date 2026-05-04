from typing import Annotated, Literal, TypedDict
from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from tools import search_products, get_product_details, compare_products, check_stock_availability, get_faqs
import os

from langchain_google_genai import ChatGoogleGenerativeAI

class AgentState(TypedDict):
    """The State of the LangGraph agent."""
    messages: Annotated[list[BaseMessage], add_messages]

# Register tools
tools = [search_products, get_product_details, compare_products, check_stock_availability, get_faqs]

# ✅ FIXED MODEL (UPDATED)


os.environ["GOOGLE_API_VERSION"] = "v1"


model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",   # 🔥 updated from gemini-pro
    temperature=0,
)

# Bind tools
model_with_tools = model.bind_tools(tools)

SYSTEM_PROMPT = """You are an expert AI shopping assistant for a Magento eCommerce store.
Your goal is to help users find products, compare items, and check availability.
You have access to a set of internal tools to query the Magento store catalog.

Instructions:
1. Always ask clarifying questions if the user's intent is too broad.
2. Use the `search_products` tool to fetch matching products before making a recommendation.
3. Use `compare_products` to view multiple items simultaneously.
4. Format your final responses in structured markdown with product names, prices (currency included), and brief pros/cons.
5. When comparing products, use markdown tables.
6. Emphasize stock availability if asked, using `check_stock_availability`.
"""

def call_model(state: AgentState):
    messages = state["messages"]
    
    # Prepend system prompt if needed
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        
    response = model_with_tools.invoke(messages)
    return {"messages": [response]}

def call_tools(state: AgentState):
    """Execute tool calls"""
    messages = state["messages"]
    last_message = messages[-1]
    
    tool_messages = []
    
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        tool_mapping = {t.name: t for t in tools}
        
        for tool_call in last_message.tool_calls:
            try:
                tool_func = tool_mapping[tool_call['name']]
                tool_result = tool_func.invoke(tool_call['args'])
                
                tool_messages.append(
                    ToolMessage(
                        content=str(tool_result),
                        name=tool_call['name'],
                        tool_call_id=tool_call['id']
                    )
                )
            except Exception as e:
                tool_messages.append(
                    ToolMessage(
                        content=f"Error: {e}",
                        name=tool_call['name'],
                        tool_call_id=tool_call['id']
                    )
                )
                
    return {"messages": tool_messages}

def should_continue(state: AgentState) -> Literal["tools", "__end__"]:
    """Determine if we should execute a tool or return to the user."""
    last_message = state["messages"][-1]
    
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tools"
    return "__end__"

# Define graph
graph = StateGraph(AgentState)
graph.add_node("agent", call_model)
graph.add_node("tools", call_tools)

graph.add_edge(START, "agent")
graph.add_conditional_edges("agent", should_continue)
graph.add_edge("tools", "agent")

checkpointer = MemorySaver()
app = graph.compile(checkpointer=checkpointer)

def setup_agent():
    return app