import uuid
from flask import Flask, request, jsonify, render_template, session, Response, stream_with_context
# IMPORT THE NEW GRAPH STREAMER
from agent_graph import stream_graph
from langchain_core.messages import HumanMessage, AIMessage

app = Flask(__name__)
app.secret_key = "SUPER_SECRET_GRAPH_KEY"

# Simple in-memory history for this demo
# In production, use a real database (PostgreSQL/MongoDB)
SERVER_MEMORY = {}

@app.route('/')
def index():
    if 'uid' not in session:
        session['uid'] = str(uuid.uuid4())
    return render_template('index.html')

@app.route('/api/stream', methods=['POST'])
def stream_response():
    data = request.get_json()
    query = data.get('query')
    uid = session.get('uid')

    if not query:
        return jsonify({"error": "No query"}), 400

    # Get user history
    history = SERVER_MEMORY.get(uid, [])

    def generate():
        full_response = ""
        # Stream from the LangGraph
        for chunk in stream_graph(query, history):
            full_response += chunk
            yield chunk
        
        # Update history after finishing
        history.append(HumanMessage(content=query))
        history.append(AIMessage(content=full_response))
        SERVER_MEMORY[uid] = history

    return Response(stream_with_context(generate()), mimetype='text/plain')

if __name__ == '__main__':
    app.run(debug=True, port=5000)