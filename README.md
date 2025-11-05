# ✈️ AI Travel Planning Agent

This is an advanced, web-based AI travel agent built with **Python**, **Flask**, and Google's **Gemini** models. It uses a modern **LangGraph** architecture to create a stateful, tool-using agent that can hold conversations, stream responses, and interact with real-world APIs.

This project serves as an intermediate-level blueprint for building sophisticated AI agents that go beyond simple "prompt-and-response" chatbots.

## 🎥 Live Demo (How it Looks)

The user interacts with a clean chat interface. When they send a message:

1. The message appears instantly on the right.
2. The bot streams its response in real-time, just like ChatGPT.
3. If the bot needs to use a tool (like checking the weather), a status message 🤖 *Calling: get_weather...* appears first, letting the user know what it's doing.
4. The bot remembers the conversation, allowing for follow-up questions like "Okay, book a hotel there."

<img src="demo.jpg" alt="Travel Agent" width="500"/>



## ✨ Key Features

- **Real-time Streaming**: Responses are streamed token-by-token using Flask Response objects, providing an instant, "live" feel.
- **Conversational Memory**: The agent remembers previous messages in the session. You can ask follow-up questions, and it will understand the context.
- **Stateful Agent Architecture (LangGraph)**: We use LangGraph instead of a simple loop. This creates a robust "graph" where the AI can think, act, and loop back to its thoughts, just like a human.
- **Real API Integration**: The agent is connected to the **Open-Meteo API** to fetch actual, real-time weather data for any city in the world (with no API key needed).
- **Multi-Tool Use**: The agent has access to multiple tools (weather, flight booking, hotel booking) and can intelligently decide which one to use (or use none at all) based on the user's request.
- **Web-Based Interface**: A clean, single-page web app built with Flask serves the HTML, CSS, and JavaScript frontend.

## 🔧 How It Works: The LangGraph Architecture

The "brain" of this project is `agent_graph.py`. It defines a stateful graph that controls the flow of logic.

### The Graph Structure:

1. **Agent Node**: 
   - This is the "brain." It receives the full conversation history.
   - It calls the Google Gemini model and asks: "Based on this history, what do you do next?"
     - A) Provides a final answer (e.g., "Hello, how can I help?").
     - B) Requests to use a tool (e.g., "I need to call get_weather for Tokyo").
   
2. **should_continue (Conditional Edge)**: 
   - This is the "router." It looks at the output from the agent node.
     - If the agent provided a final answer, it routes the graph to `END`.
     - If the agent requested a tool, it routes the graph to the tools node.

3. **Tools Node**:
   - This is the "hands." It takes the tool request (e.g., `get_weather(city="Tokyo")`).
   - It executes the actual Python function (like `get_weather_func`).
   - It gets the real-world result (e.g., `{"temp": "15°C", "condition": "Clear"}`).
   - It then routes the graph back to the agent node so the "brain" can think about this new information.

This loop (agent → tools → agent) allows the bot to be truly autonomous. It can think, act, and then think about the results of its actions before talking back to you.

## 📁 Project Files

Here is a breakdown of what each file does:


#### `agent_graph.py`

- **This is the heart of the agent.**
  - **Tool Definitions**: Defines functions like `get_weather_func`, `book_flight_func`, etc.
  - **API Calls**: Contains the `httpx` logic to call the Open-Meteo weather API.
  - **LangGraph State**: Defines the `AgentState` (a list of messages).
  - **Graph Nodes**: Defines the `call_model` (agent) and `tool_node` (tools) functions.
  - **Graph Compilation**: Wires all the nodes and edges together into `graph_app = workflow.compile()`.
  - **`stream_graph` function**: The main interface for `app.py`. It takes a query and history, runs them through the graph, and yields the streaming output.

#### `app.py`

- **This is the web server that connects the user to the agent.**
  - **Flask Setup**: Initializes the Flask app and sets a secret_key for user sessions.
  - **SERVER_MEMORY**: A simple Python dictionary that acts as our database to store chat histories for different users.
  - **`@app.route('/')`**: Serves the `index.html` file to the user's browser.
  - **`@app.route('/api/stream')`**: The streaming endpoint.
    - It gets the user's query and their `session_id`.
    - It retrieves their chat history from `SERVER_MEMORY`.
    - It calls `stream_graph`, passing the query and history.
    - It returns a `Response` object that streams the output of `stream_graph` directly to the user's browser, chunk by chunk.
    - Finally, it updates the `SERVER_MEMORY` with the new messages.

#### `templates/index.html`

- **This is the entire frontend.**
  - **HTML Structure**: Lays out the chat window (`<div id="chat-history">`) and the input box.
  - **CSS Styling**: Uses Pico.css for a clean, modern look with no effort.
  - **JavaScript Logic**:
    - Listens for the "Send" button click.
    - Appends the user's message to the chat window.
    - Creates a placeholder `<div>` for the AI's response.
    - Uses the `fetch` API to call our `/api/stream` endpoint.
    - Crucially, it uses `response.body.getReader()` to read the streaming response. As each chunk of text arrives, it's decoded and appended to the AI's message `<div>`, creating the "live typing" effect.

## 🚀 Setup & Installation

Follow these steps to run the project on your local machine.

### 1. Create Project Files

Ensure you have all the files from our chat: `agent_graph.py`, `app.py`, and `templates/index.html`.

### 2. Set Up Virtual Environment

It's highly recommended to use a virtual environment to avoid package conflicts.

```bash
# Navigate to the project folder
cd my_travel_agent

# Create a virtual environment named 'venv'
python -m venv venv

# Activate the environment
# On Windows (PowerShell):
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

Install all the required Python packages from the requirements.txt file.

```bash
pip install -r requirements.txt
```

### 4. Create .env File

This project needs your Google Gemini API Key.

- Create a new file in the root folder named .env.

Get your key from [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
```bash
GOOGLE_API_KEY="your_key_here"
```

### 5. Running the Application

With your environment active ((venv) should be in your terminal prompt) and dependencies installed, you are ready to start.

- Run the Flask Server:
```bash
python app.py
```

- Open your web browser and go to: http://127.0.0.1:5000

You can now chat with your agent!

### Example Prompts to Try:

"Hello, who are you?"

"What's the current weather in London?" (Watch the terminal to see the real API call!)

"Sounds cold. Book me a flight there for next Tuesday from New York."

"Also book a hotel for me." (It will remember you're talking about London)


