# Socket.IO Bidirectional Communication

## Overview

The Copilot assistant now uses Frappe's built-in Socket.IO for real-time bidirectional communication between the server and client. This enables live updates during agent processing without polling.

## Architecture

### Server Side (`chat_strands.py`)

**Helper Function:**
```python
def emit_to_user(event: str, data: dict, room: str = None)
    """Emit Socket.IO event to user"""
    frappe.publish_realtime(
        event=event,
        message=data,
        room=room or frappe.session.user,
        after_commit=False
    )
```

**Events Emitted:**

1. **`copilot_processing_started`**
   - Triggered when message processing begins
   - Data: `{message: str, status: "processing"}`

2. **`copilot_agent_activity`**
   - Triggered when agents are working
   - Data: `{agent: str, status: str}`

3. **`copilot_processing_completed`**
   - Triggered when response is ready
   - Data: `{response: str, status: "completed"}`

4. **`copilot_processing_error`**
   - Triggered on errors
   - Data: `{error: str, status: "error"}`

### Client Side (`copilot_embedded_simple.js`)

**Socket Setup:**
```javascript
setupSocketListeners() {
    const socket = frappe.socketio.socket;
    
    socket.on('copilot_processing_started', (data) => {
        this.showTypingIndicator();
    });
    
    socket.on('copilot_agent_activity', (data) => {
        this.updateTypingIndicator(data.agent, data.status);
    });
    
    socket.on('copilot_processing_completed', (data) => {
        this.hideTypingIndicator();
        this.addMessage('assistant', data.response);
    });
    
    socket.on('copilot_processing_error', (data) => {
        this.hideTypingIndicator();
        this.addMessage('assistant', `Error: ${data.error}`);
    });
}
```

## Benefits

1. **Real-time Updates**: Users see exactly what's happening as agents process their requests
2. **No Polling**: Efficient communication without constant HTTP requests
3. **Agent Visibility**: Shows which agent (orchestrator, database, document, etc.) is currently working
4. **Error Handling**: Immediate feedback on errors
5. **Better UX**: Typing indicators update with actual agent status

## Flow

```
User sends message
    ↓
[HTTP POST] → send_message()
    ↓
CopilotSwarm.process_message()
    ↓
[Socket] → copilot_processing_started
    ↓
UI shows typing indicator
    ↓
[Socket] → copilot_agent_activity (orchestrator)
    ↓
UI updates: "Orchestrator working..."
    ↓
[Socket] → copilot_agent_activity (database_agent)
    ↓
UI updates: "Database Agent working..."
    ↓
[Socket] → copilot_processing_completed
    ↓
UI hides typing, shows response
```

## Configuration

**Socket Room**: Messages are sent to user-specific rooms using `frappe.session.user` as the room identifier. This ensures users only receive their own updates.

**No Additional Setup Required**: Uses Frappe's existing Socket.IO infrastructure (`frappe.socketio.socket`), which is already initialized in the Frappe UI.

## Testing

1. Open Copilot Assistant at `http://api.boror.shop/app/assistant`
2. Open browser console (F12)
3. Send a message
4. Watch for socket events in console:
   ```
   Copilot processing started: {message: "...", status: "processing"}
   Agent activity: {agent: "orchestrator", status: "analyzing_request"}
   Copilot processing completed: {response: "...", status: "completed"}
   ```

## Future Enhancements

- **Streaming Responses**: Stream token-by-token as LLM generates
- **Tool Call Visibility**: Show individual tool calls (SQL queries, document operations)
- **Progress Bars**: Visual progress for multi-step operations
- **Agent Handoff Visualization**: Show the full agent handoff chain
- **Retry Indicators**: Show when error recovery is happening
