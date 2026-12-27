# Memory-Enhanced Copilot Swarm with Mem0

## Overview

The Frappe Copilot multi-agent swarm now includes **persistent memory capabilities** powered by [Mem0.ai](https://mem0.ai), enabling personalized, context-aware assistance that improves over time.

### Key Features

- 🧠 **Persistent Memory**: Information stored across sessions
- 🎯 **Semantic Search**: Find relevant memories based on context
- 🏷️ **Category Organization**: Organize memories by type (preferences, workflow, data, context)
- 👤 **User Isolation**: Each user has their own private memory space
- 🔄 **Cross-Session Continuity**: Maintain context between conversations
- 🤝 **Swarm Integration**: Memory agent works seamlessly with other specialists

## Architecture

### Enhanced Agent Network

```
┌─────────────────────────────────────────────────────────────┐
│                    Orchestrator Agent                        │
│  • Analyzes user intent                                      │
│  • Routes to specialists                                     │
│  • Checks memory for context                                 │
│  • Stores important information                              │
└─────────────────┬───────────────────────────────────────────┘
                  │
      ┌───────────┼───────────┬───────────┬───────────┐
      │           │           │           │           │
┌─────▼─────┐ ┌──▼──────┐ ┌──▼──────┐ ┌──▼──────┐ ┌──▼──────┐
│  Memory   │ │Database │ │Document │ │ System  │ │Analytics│
│   Agent   │ │  Agent  │ │  Agent  │ │  Agent  │ │  Agent  │
│           │ │         │ │         │ │         │ │         │
│ • Store   │ │ • Query │ │ • CRUD  │ │ • Stats │ │ • Reports│
│ • Retrieve│ │ • Schema│ │ • Docs  │ │ • Config│ │ • Insights│
│ • Context │ │ • SQL   │ │ • Trans │ │ • Users │ │ • Trends │
└───────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘
      │
      │ Mem0.ai
      ▼
┌─────────────────────────────────────────────────────────────┐
│              Persistent Memory Storage                       │
│  • User preferences                                          │
│  • Workflow patterns                                         │
│  • Frequently accessed data                                  │
│  • Business context                                          │
└─────────────────────────────────────────────────────────────┘
```

### Memory Agent Workflow

```
User Query → Command Classification
                    │
        ┌───────────┼───────────┐
        │           │           │
    Store       Retrieve     List
        │           │           │
        ▼           ▼           ▼
    mem0_memory  mem0_memory  mem0_memory
      (add)       (search)    (get_all)
        │           │           │
        └───────────┼───────────┘
                    │
                    ▼
            use_llm (generate response)
                    │
                    ▼
            Personalized Response
```

## Installation

### Prerequisites

```bash
# 1. Install Strands (already installed)
pip install strands-agents strands-agents-tools

# 2. Install Mem0
pip install mem0ai

# 3. Set up Mem0 configuration (optional - uses defaults if not configured)
export MEM0_API_KEY="your-api-key"  # If using Mem0 cloud
```

### Verification

```python
# In Frappe console
from copilot.api.chat_strands import MEM0_AVAILABLE, STRANDS_AVAILABLE

print(f"Strands: {STRANDS_AVAILABLE}")  # Should be True
print(f"Mem0: {MEM0_AVAILABLE}")        # Should be True
```

## Memory Categories

Memories are organized into four categories for better organization:

| Category | Description | Examples |
|----------|-------------|----------|
| **preferences** | User settings and preferences | "I prefer dark mode", "Sort by date descending" |
| **workflow** | Custom processes and workflows | "3-step approval process", "Always CC manager" |
| **data** | Frequently accessed data references | "Customer: TechCorp", "Item code: PROD-001" |
| **context** | Business context and relationships | "Fiscal year starts April", "Main warehouse: WH-001" |

## Usage Examples

### 1. Basic Memory Operations

#### Storing Information

```python
from copilot.api.chat_strands import MemoryTools

# Initialize for current user
mem_tools = MemoryTools(frappe.session.user)

# Store a preference
result = mem_tools.store_memory(
    "I prefer to see Sales Orders sorted by creation date descending",
    category="preferences"
)

# Store workflow information
result = mem_tools.store_memory(
    "All quotations must be approved by Sales Manager before submission",
    category="workflow"
)
```

#### Retrieving Memories

```python
# Semantic search for relevant memories
result = mem_tools.retrieve_memories(
    query="How should I display sales orders?",
    min_score=0.3,
    max_results=5
)

memories = result.get('memories', [])
for mem in memories:
    print(f"[{mem['score']:.2f}] {mem['memory']}")
```

#### Listing All Memories

```python
# Get all stored memories
result = mem_tools.list_all_memories(limit=20)

for mem in result.get('memories', []):
    print(mem['memory'])
```

### 2. Conversational Memory Storage

Users can naturally store information through conversation:

**User Messages That Store Memories:**

```
"Remember that I prefer window seats on flights"
"Note that I usually work with customers in the Technology sector"
"I want you to know that our fiscal year starts in April"
```

The system automatically detects these patterns and stores the information.

### 3. Context-Aware Responses

The memory agent generates personalized responses based on stored context:

```python
# Generate response using memories
result = mem_tools.generate_contextual_response(
    query="What are my preferences for viewing sales data?"
)

print(result['response'])
# Output: "Based on your preferences, you like to see Sales Orders 
#          sorted by creation date in descending order..."
```

### 4. Full Swarm Integration

```python
from copilot.api.chat_strands import CopilotSwarm

# Initialize swarm with memory
config = {
    "ai_model": "gpt-4o-mini",
    "provider": "openai",
    "system_prompt": "You are a helpful assistant."
}

swarm = CopilotSwarm(config, user_id=frappe.session.user)

# The swarm automatically uses memory for personalization
response = swarm.process_message(
    "Show me sales orders for my preferred customers"
)
```

## API Endpoints

### Chat with Memory

```python
@frappe.whitelist()
def send_message(session_name, message):
    """
    Process message through memory-enhanced swarm
    
    The swarm automatically:
    1. Retrieves relevant memories for context
    2. Processes the request with specialists
    3. Stores important new information
    4. Generates personalized response
    """
```

### Memory Management

```python
@frappe.whitelist()
def get_user_memories(limit=20):
    """Get all stored memories for current user"""
    
@frappe.whitelist()
def clear_user_memories():
    """Clear memory cache for current user"""
    
@frappe.whitelist()
def get_swarm_status():
    """Get swarm status including memory availability"""
```

## Example Interactions

### Scenario 1: Learning Preferences

```
User: Remember that I prefer to see item prices in USD
Assistant: I've stored that information in my memory.

[Later in a new session]

User: Show me the price list for items
Assistant: I'll show you the price list with prices in USD, as per your preference.
```

### Scenario 2: Workflow Assistance

```
User: Note that all quotations for enterprise customers need manager approval
Assistant: I've stored that workflow requirement.

[Later]

User: Create a quotation for TechCorp
Assistant: I'll create the quotation. Since TechCorp is an enterprise customer, 
           this will need manager approval before submission, as per your workflow.
```

### Scenario 3: Contextual Data Access

```
User: I frequently work with customer CUST-001 and warehouse WH-MAIN
Assistant: I've noted your frequently accessed data.

[Later]

User: Show me recent orders
Assistant: Here are the recent orders for customer CUST-001 from warehouse WH-MAIN,
           based on your usual working context.
```

## Memory Tool API Reference

### MemoryTools Class

```python
class MemoryTools:
    def __init__(self, user_id: str):
        """Initialize memory tools for a specific user"""
    
    @tool
    def store_memory(
        self,
        content: str,
        category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Store information in persistent memory
        
        Args:
            content: Information to remember
            category: Optional category (preferences, workflow, data, context)
            
        Returns:
            {
                "success": bool,
                "message": str,
                "category": str,
                "result": dict
            }
        """
    
    @tool
    def retrieve_memories(
        self,
        query: str,
        min_score: float = 0.3,
        max_results: int = 5,
        category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Retrieve relevant memories based on query
        
        Args:
            query: Search query
            min_score: Minimum relevance score (0.0-1.0)
            max_results: Maximum number of memories to return
            category: Optional category filter
            
        Returns:
            {
                "success": bool,
                "count": int,
                "memories": List[Dict],
                "query": str
            }
        """
    
    @tool
    def list_all_memories(
        self,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        List all stored memories for the user
        
        Args:
            limit: Maximum number of memories to return
            
        Returns:
            {
                "success": bool,
                "count": int,
                "memories": List[Dict],
                "user_id": str
            }
        """
    
    @tool
    def generate_contextual_response(
        self,
        query: str,
        memories: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Generate a response using retrieved memories and LLM
        
        Args:
            query: User's question or request
            memories: Retrieved memories (if None, will retrieve automatically)
            
        Returns:
            {
                "success": bool,
                "response": str,
                "memories_used": int
            }
        """
```

## Testing

### Run the Test Suite

```bash
cd /home/frappe/frappe-bench
bench --site api.boror.shop console < apps/copilot/copilot/api/test_memory_agent.py
```

### Test Scenarios Covered

1. **Memory Tools Testing**
   - Store memories with categories
   - Retrieve with semantic search
   - List all memories
   - Generate contextual responses

2. **Cross-Session Persistence**
   - Store in one session
   - Retrieve in new session
   - Verify persistence

3. **Category Filtering**
   - Store categorized memories
   - Filter retrieval by category

4. **Swarm Integration**
   - Full swarm with memory agent
   - Personalized conversations
   - Context-aware responses

## Performance Considerations

### Caching Strategy

The MemoryTools class implements intelligent caching:

```python
class MemoryTools:
    def __init__(self, user_id: str):
        self.memory_cache = {}  # Local cache for queries
        self.session_context = []  # Track current session
```

- **Query caching**: Frequent queries cached locally
- **Session context**: Track operations within session
- **Cache invalidation**: Clear when needed

### Memory Retrieval Optimization

```python
# Optimize retrieval with parameters
result = mem_tools.retrieve_memories(
    query="user preferences",
    min_score=0.5,  # Higher threshold = more relevant results
    max_results=3,  # Limit results for performance
    category="preferences"  # Filter by category
)
```

## Best Practices

### 1. Category Usage

```python
# DO: Use appropriate categories
mem_tools.store_memory("I prefer dark mode", category="preferences")
mem_tools.store_memory("3-step approval workflow", category="workflow")

# DON'T: Mix unrelated information
mem_tools.store_memory("Dark mode, 3 approvals, warehouse WH-001")  # Too mixed
```

### 2. Memory Content

```python
# DO: Store specific, actionable information
"Sort Sales Orders by creation date descending"
"CC manager@example.com on all customer emails"

# DON'T: Store vague or temporary information
"Maybe sort differently"
"Need to check something later"
```

### 3. Retrieval Optimization

```python
# DO: Use specific queries
result = mem_tools.retrieve_memories("email notification preferences")

# DON'T: Use overly broad queries
result = mem_tools.retrieve_memories("everything")
```

### 4. Privacy and Security

- ✅ Memories are user-isolated (each user has private storage)
- ✅ No cross-user memory access
- ✅ Sensitive data should still follow Frappe permissions
- ⚠️  Don't store passwords or authentication tokens

## Extending the Memory System

### 1. Add Memory Prioritization

```python
@tool
def store_memory_with_priority(
    self,
    content: str,
    category: str,
    priority: int = 5  # 1-10 scale
):
    """Store memory with importance level"""
    tagged_content = f"[PRIORITY:{priority}] {content}"
    return self.store_memory(tagged_content, category)
```

### 2. Implement Memory Expiration

```python
@tool
def store_temporary_memory(
    self,
    content: str,
    ttl_days: int = 30
):
    """Store memory with expiration"""
    from datetime import datetime, timedelta
    expires = datetime.now() + timedelta(days=ttl_days)
    tagged_content = f"[EXPIRES:{expires.isoformat()}] {content}"
    return self.store_memory(tagged_content)
```

### 3. Add Memory Relationships

```python
@tool
def link_memories(
    self,
    memory_id_1: str,
    memory_id_2: str,
    relationship: str
):
    """Create relationships between memories"""
    # Implementation depends on Mem0 capabilities
    pass
```

## Troubleshooting

### Mem0 Not Available

```python
from copilot.api.chat_strands import MEM0_AVAILABLE

if not MEM0_AVAILABLE:
    # Install Mem0
    # pip install mem0ai
    pass
```

### Memory Not Persisting

1. Check Mem0 configuration
2. Verify user_id is consistent
3. Check for errors in logs:
   ```python
   frappe.log_error("Memory operation failed", "Memory Agent")
   ```

### Slow Memory Retrieval

1. Reduce `max_results` parameter
2. Increase `min_score` threshold
3. Use category filtering
4. Check cache hit rate:
   ```python
   mem_tools = MemoryTools(user_id)
   print(f"Cache size: {len(mem_tools.memory_cache)}")
   ```

## Benefits Summary

| Feature | Benefit |
|---------|---------|
| **Persistent Memory** | Context survives sessions and server restarts |
| **Semantic Search** | Find relevant memories without exact matches |
| **Category Organization** | Structured storage and retrieval |
| **User Isolation** | Privacy and security per user |
| **Swarm Integration** | Seamless personalization across all agents |
| **Performance** | Local caching reduces API calls |
| **Extensibility** | Easy to add custom memory types |

## Next Steps

1. **Install Mem0**: `pip install mem0ai`
2. **Test Installation**: Run `test_memory_agent.py`
3. **Start Using**: Begin conversations with memory-enabled swarm
4. **Monitor**: Check memory usage and effectiveness
5. **Extend**: Add custom memory categories and features

## Resources

- [Mem0 Documentation](https://docs.mem0.ai/)
- [Strands Documentation](https://docs.strands.ai/)
- [Frappe Framework](https://frappeframework.com/)
- [Chat Strands README](./CHAT_STRANDS_README.md)

---

**Memory-Enhanced Copilot**: Smarter assistance through persistent context and personalization.