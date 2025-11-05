import json
import httpx
import operator
from typing import TypedDict, Annotated
from dotenv import load_dotenv

from langchain_core.messages import ToolMessage, SystemMessage
from langchain_core.tools import StructuredTool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.tools.ddg_search import DuckDuckGoSearchRun
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
# --- FIX: New Imports ---
from pydantic import BaseModel, Field

load_dotenv()

# --- 1. REAL API TOOL (Open-Meteo Weather) ---
def get_weather_func(city: str) -> str:
    """Gets real-time weather for a city using Open-Meteo."""
    print(f"  --> 🌍 REAL API CALL: Getting coordinates for {city}...")
    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json"
        geo_res = httpx.get(geo_url).json()
        if not geo_res.get("results"):
            return f"Could not find coordinates for {city}."
        
        location = geo_res["results"][0]
        lat, lon = location["latitude"], location["longitude"]
        
        print(f"  --> 🌤️ REAL API CALL: Checking weather at {lat}, {lon}...")
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,weather_code"
        weather_res = httpx.get(weather_url).json()
        
        current = weather_res["current"]
        temp = current["temperature_2m"]
        unit = weather_res["current_units"]["temperature_2m"]
        code = current["weather_code"]
        condition = "Clear" if code == 0 else "Cloudy/Rainy" if code > 50 else "Partly Cloudy"
        
        return json.dumps({"temp": f"{temp}{unit}", "condition": condition, "location": location["name"]})
    except Exception as e:
        return f"Weather API Error: {e}"

# --- 2. MOCK BOOKING TOOLS ---
def book_flight_func(origin: str, destination: str, date: str) -> str:
    return json.dumps({"status": "success", "confirmation": "FLT-REAL-GRP"})

def book_hotel_func(location: str, date: str) -> str:
    return json.dumps({"status": "success", "confirmation": "HTL-REAL-GRP"})

# --- FIX: Explicit Input Schema for Search ---
class SearchInput(BaseModel):
    query: str = Field(description="The search query to run.")

ddg = DuckDuckGoSearchRun()
# Wrap tools with schemas
weather_tool = StructuredTool.from_function(func=get_weather_func, name="get_weather", description="Get real-time current weather.")
flight_tool = StructuredTool.from_function(func=book_flight_func, name="book_flight", description="Book flights.")
hotel_tool = StructuredTool.from_function(func=book_hotel_func, name="book_hotel", description="Book hotels.")

search_tool = StructuredTool.from_function(
    func=ddg.run,
    name="web_search",
    description="Search web for information.",
    args_schema=SearchInput # <--- Fix applied here
)

tools = [weather_tool, flight_tool, hotel_tool, search_tool]

# --- 3. LANGGRAPH SETUP ---
class AgentState(TypedDict):
    messages: Annotated[list, operator.add]

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
llm_with_tools = llm.bind_tools(tools)

def call_model(state: AgentState):
    messages = state["messages"]
    if not messages or not isinstance(messages[0], SystemMessage):
         messages.insert(0, SystemMessage(content="You are a helpful travel assistant. Use 'get_weather' before recommending outfits."))
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

tool_node = ToolNode(tools)

def should_continue(state: AgentState):
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "tools"
    return END

workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)
workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", should_continue, ["tools", END])
workflow.add_edge("tools", "agent")

graph_app = workflow.compile()

def stream_graph(user_query: str, history: list = []):
    inputs = {"messages": history + [("human", user_query)]}
    for event in graph_app.stream(inputs, stream_mode="updates"):
        for node_name, update in event.items():
            if node_name == "agent":
                last_msg = update["messages"][-1]
                if last_msg.content:
                    yield last_msg.content
                if last_msg.tool_calls:
                    for tc in last_msg.tool_calls:
                        yield f"\n🤖 *Calling: {tc['name']}...*\n"