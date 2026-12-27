# Copilot Swarm - Complete Agent Roster

## Overview

The Copilot Swarm now includes **7 specialized agents** working together to provide comprehensive Frappe/ERPNext automation:

```
🎯 Orchestrator Agent (Entry Point)
    ├── 🧠 Memory Agent - Persistent user context with Mem0
    ├── 🗄️  Database Agent - SQL queries and schema introspection
    ├── 📄 Document Agent - CRUD operations on Frappe documents
    ├── ⚙️  System Agent - System stats and configuration
    ├── 📊 Analytics Agent - Data analysis and insights
    └── 📁 File Agent - File operations and bench commands (NEW!)
```

## Agent Directory

### 1. Orchestrator Agent
**Role:** Primary coordinator and entry point  
**Capabilities:**
- Analyzes user requests
- Routes to specialist agents
- Coordinates multi-agent workflows
- Provides unified responses

**Tools:**
- `search_across_tables` - Multi-table search
- `get_database_statistics` - DB stats
- `retrieve_memories` - Get user context
- `store_memory` - Save user preferences

---

### 2. Memory Agent 🧠
**Role:** Persistent memory and personalization  
**Capabilities:**
- Store user preferences and context
- Retrieve relevant memories per query
- Generate contextual responses
- Long-term learning across sessions

**Tools:**
- `store_memory` - Save information with categories
- `retrieve_memories` - Semantic search with scoring
- `list_all_memories` - View all stored memories
- `generate_contextual_response` - LLM with memory context

**Memory Categories:**
- `preferences` - User settings
- `workflow` - Custom processes
- `data` - Data references
- `context` - Business context

**Technology:** Mem0 v1.0.1 + OpenAI embeddings

---

### 3. Database Agent 🗄️
**Role:** Database specialist  
**Capabilities:**
- Schema introspection with caching
- SQL query execution (read-only)
- Table relationships analysis
- Query optimization insights

**Tools:**
- `get_all_tables` - List all database tables
- `describe_table` - Get schema details (cached)
- `query_table_data` - Query with filters
- `execute_sql_query` - Run custom SQL

**Features:**
- Connection pooling
- Query result caching
- Shared state with analytics agent

---

### 4. Document Agent 📄
**Role:** Document management specialist  
**Capabilities:**
- Create Frappe documents
- Read document data (with caching)
- Update documents (tracked)
- Delete documents (with caution)
- DocType relationship understanding

**Tools:**
- `get_document` - Retrieve specific document
- `list_documents` - List with filters
- `create_document` - Create new document
- `update_document` - Modify existing
- `delete_document` - Remove document

**Features:**
- Transaction history tracking
- Document caching
- Permission validation

---

### 5. System Agent ⚙️
**Role:** System management specialist  
**Capabilities:**
- System statistics monitoring
- DocType discovery
- Configuration management
- Performance metrics

**Tools:**
- `get_database_statistics` - DB size and stats (cached 5min)
- `get_all_doctypes` - List all DocTypes (cached 5min)
- `search_across_tables` - Multi-table search

**Features:**
- TTL-based caching
- Performance optimization
- Shared state with other agents

---

### 6. Analytics Agent 📊
**Role:** Data analysis specialist  
**Capabilities:**
- Data analysis and insights
- Report generation
- Trend identification
- Business intelligence

**Tools:**
- `query_table_data` - Get data for analysis (shared)
- `execute_sql_query` - Run analytical queries (shared)
- `get_database_statistics` - System metrics (shared)

**Features:**
- Shared tools with database/system agents
- Data visualization support
- Pattern recognition

---

### 7. File Agent 📁 **NEW!**
**Role:** File operations and development specialist  
**Capabilities:**
- Find and locate DocTypes across apps
- Read and analyze code files
- Modify files with precision
- Execute bench commands
- Navigate Frappe app structure

**Tools:**
- `find_doctype` - Locate DocType files (JSON, Python, JS)
- `find_files` - Search files by pattern
- `read_file` - Read with modes (full, lines, search, stats)
- `write_file` - Create, append, overwrite
- `edit_file` - Precise editing (replace, insert, delete)
- `bench_command` - Execute bench operations
- `list_directory` - Browse directories

**Bench Commands:**
- `restart` - Restart Frappe server
- `build` - Build frontend assets
- `migrate` - Run database migrations
- `clear-cache` - Clear site cache

**File Types:**
- Python (.py)
- JavaScript (.js)
- JSON (.json)
- HTML (.html)
- CSS (.css)
- Markdown (.md)

---

## Agent Coordination

### Request Routing

```
User: "Find the AI Credentials DocType and show its schema"
    ↓
Orchestrator: Analyze request
    ↓
File Agent: find_doctype("AI Credentials", "copilot")
    → Returns: {found: true, files: {...}}
    ↓
File Agent: read_file(json_path, mode="full")
    → Returns: Schema content
    ↓
Orchestrator: Format and return to user
```

### Multi-Agent Workflows

**Example: "Create a document and remember my preference"**

1. **Memory Agent**: Check for user preferences
2. **Document Agent**: Create document with preferences
3. **Memory Agent**: Store the new preference
4. **Orchestrator**: Confirm to user

**Example: "Modify DocType code and restart"**

1. **File Agent**: Find DocType files
2. **File Agent**: Read current code
3. **File Agent**: Edit files
4. **File Agent**: bench migrate
5. **File Agent**: bench restart
6. **Orchestrator**: Report success

## Tool Sharing

Agents share tool instances for efficiency:

| Tool | Orchestrator | Memory | Database | Document | System | Analytics | File |
|------|-------------|--------|----------|----------|--------|-----------|------|
| Memory Tools | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Database Tools | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ | ❌ |
| System Tools | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ |
| Document Tools | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| File Tools | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

**Benefits:**
- Shared connection pools
- Unified caching
- Consistent state
- Performance optimization

## Usage Examples

### Initialize Swarm

```python
from copilot.api.chat_strands import CopilotSwarm

swarm = CopilotSwarm(
    config={"ai_model": "gpt-4o-mini"},
    user_id="user@example.com"
)
```

### Simple Query

```python
response = swarm.chat("How many users are in the system?")
# Orchestrator → System Agent → Database Agent → Response
```

### File Operations

```python
response = swarm.chat("Find the User DocType and show me its Python file")
# Orchestrator → File Agent → Response
```

### Memory + Operations

```python
response = swarm.chat("Create a customer using my preferred template")
# Orchestrator → Memory Agent → Document Agent → Response
```

### Complex Workflow

```python
response = swarm.chat("Analyze sales data, create a report document, and remember my preferences")
# Orchestrator → Memory Agent → Analytics Agent → Document Agent → Memory Agent → Response
```

### Development Tasks

```python
# Find DocType
response = swarm.chat("Find the AI Credentials DocType")

# Read code
response = swarm.chat("Show me the first 50 lines of chat_strands.py")

# Modify code (careful!)
response = swarm.chat("Add a comment to the top of file_agent.py")

# Build and restart
response = swarm.chat("Build the copilot app and restart the server")
```

## Agent Performance

### Caching Strategy

| Agent | Cache Type | TTL | Purpose |
|-------|-----------|-----|---------|
| Memory | Session | Session | Recent memories |
| Database | Query | Session | Query results |
| System | TTL | 5 min | DB stats, DocTypes |
| Document | LRU | Session | Document cache |
| File | None | - | Always fresh |

### Shared State

- **Database Agent** + **Analytics Agent**: Share DB connection and query cache
- **System Agent** + **Analytics Agent**: Share system statistics cache
- **All Agents**: Access shared Memory Agent for user context

## Testing

### Test All Agents

```bash
cd /home/frappe/frappe-bench

# Test memory agent
bench --site api.boror.shop console < apps/copilot/copilot/api/test_memory_agent.py

# Test file agent
bench --site api.boror.shop console < apps/copilot/copilot/api/test_file_tools.py

# Test full swarm (interactive)
bench --site api.boror.shop console
>>> from copilot.api.chat_strands import CopilotSwarm
>>> swarm = CopilotSwarm(config={}, user_id="Administrator")
>>> swarm.chat("Test query")
```

## Agent Statistics

**Total Agents:** 7  
**Total Tools:** 28+  
**Supported Operations:**
- ✅ Database queries
- ✅ Document CRUD
- ✅ System monitoring
- ✅ Data analytics
- ✅ Persistent memory
- ✅ File operations
- ✅ Bench commands

## Architecture Benefits

### 1. Separation of Concerns
Each agent has clear responsibilities and expertise.

### 2. Scalability
Easy to add new specialized agents without modifying existing ones.

### 3. Maintainability
Tools organized in classes, easy to update and test.

### 4. Performance
Shared state and caching reduce redundant operations.

### 5. User Experience
Natural language interface to complex Frappe operations.

### 6. Development Automation
File Agent enables code modification and deployment workflows.

## Documentation

- **Memory Agent**: `/apps/copilot/copilot/api/MEMORY_AGENT_README.md`
- **File Agent**: `/apps/copilot/copilot/api/FILE_AGENT_README.md`
- **AI Credentials**: `/apps/copilot/copilot/api/AI_CREDENTIALS_README.md`
- **Swarm Overview**: `/apps/copilot/copilot/api/CHAT_STRANDS_README.md`

## Summary

The Copilot Swarm provides:

🎯 **7 Specialized Agents** working in harmony  
🧠 **Persistent Memory** with Mem0  
🗄️ **Comprehensive Database** access  
📄 **Document Management** with transaction tracking  
⚙️ **System Monitoring** with intelligent caching  
📊 **Data Analytics** and insights  
📁 **File Operations** and bench commands ← NEW!  

**Total: 28+ tools across 7 agents for complete Frappe automation! 🚀**

---

**Created:** November 25, 2025  
**Version:** 1.0 with File Agent Integration  
**Status:** Production Ready ✅
