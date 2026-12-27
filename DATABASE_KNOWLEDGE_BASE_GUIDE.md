# Database Knowledge Base - Usage Guide

## Overview

The Database Knowledge Builder creates a comprehensive, searchable knowledge base of your entire Frappe/ERPNext database schema using ChromaDB vector embeddings. This enables the planning agent to intelligently understand:

- All database tables and their columns
- All DocTypes and their fields
- Relationships between tables (foreign keys)
- Links between DocTypes
- Child tables and parent-child relationships
- Field types, constraints, and metadata

## Why This Matters

When building systems, the agent can now:

1. **Discover existing structures** - "What tables are related to sales?"
2. **Understand relationships** - "Which DocTypes link to Customer?"
3. **Find reusable components** - "Show me all fields in Sales Order"
4. **Plan intelligently** - Know what exists before creating new things
5. **Avoid duplication** - Reuse existing DocTypes instead of recreating

## How It Works

### 1. Schema Exploration

The builder scans:
- **Tables**: Column names, data types, constraints, foreign keys, indexes
- **DocTypes**: Fields, field types, links, child tables, naming rules, permissions

### 2. Natural Language Conversion

Converts technical schema into natural language descriptions:

```
Database Table: tabItem

This table has 81 columns.

Primary Key(s): name

Columns:
- name (varchar(140)) - Primary Key
- creation (datetime)
- modified (datetime)
- item_code (varchar(140))
- item_name (varchar(140))
- item_group (varchar(140)) - references tabItem Group.name
...

Foreign Key Relationships:
- item_group references tabItem Group.name
- default_warehouse references tabWarehouse.name
...
```

### 3. Vector Embedding Storage

Stores descriptions as vector embeddings in ChromaDB, enabling:
- **Semantic search** - Find conceptually similar information
- **Fast retrieval** - Sub-second queries even with 1000+ DocTypes
- **Namespace isolation** - Separate knowledge bases if needed

## Building the Knowledge Base

### Method 1: Using the Agent (Recommended)

Simply ask the agent:

```
"Build the database schema knowledge base"
```

The agent will call `build_schema_knowledge_base()` which processes all tables and DocTypes.

### Method 2: Using Python Script

```bash
cd /home/frappe/frappe-bench/apps/copilot
./env/bin/python3 test_knowledge_builder.py
```

### Method 3: Using Frappe API

```python
import frappe
from copilot.api.tools.database_knowledge_builder import build_knowledge_base

# Build the knowledge base
result = frappe.call('copilot.api.tools.database_knowledge_builder.build_knowledge_base')
print(result['statistics'])
```

### Build Time

- **Small database** (100-200 DocTypes): 1-2 minutes
- **Medium database** (300-500 DocTypes): 2-3 minutes
- **Large database** (800+ DocTypes like ERPNext): 3-5 minutes

## Using the Knowledge Base

### 1. Through the Agent

The orchestrator agent has direct access to these tools:

#### Query Schema Knowledge

```
User: "What tables are related to sales orders?"

Agent uses: query_schema_knowledge("sales orders related tables")

Results:
- tabSales Order
- tabSales Order Item (child table)
- tabCustomer (linked via customer field)
- tabItem (linked via item_code in child table)
- tabWarehouse (linked via warehouse field)
```

#### Get Related DocTypes

```
User: "What DocTypes connect to Item?"

Agent uses: get_related_doctypes("Item")

Results:
- Sales Order (via item_code)
- Purchase Order (via item_code)
- Stock Entry (via item_code)
- BOM (via item)
- Price List (via item)
... and 15 more
```

#### Build/Rebuild Knowledge Base

```
User: "Rebuild the schema knowledge base"

Agent uses: build_schema_knowledge_base()

Result: Processed 792 DocTypes, 1200+ tables
```

### 2. Programmatic Access

```python
from copilot.api.tools.database_knowledge_builder import DatabaseKnowledgeBuilder

# Initialize
builder = DatabaseKnowledgeBuilder()

# Query the knowledge base
results = builder.query_knowledge("customer related tables", max_results=10)

for memory in results["memories"]:
    print(f"Type: {memory['metadata']['type']}")
    print(f"Name: {memory['metadata'].get('table_name') or memory['metadata'].get('doctype')}")
    print(f"Similarity: {memory['similarity_score']:.3f}")
    print(f"Content:\n{memory['content'][:300]}\n")

# Get related DocTypes
related = builder.get_related_doctypes("Sales Order")
print(f"Sales Order links to: {', '.join(related)}")

# Get specific table schema
schema = builder.explore_table_schema("tabCustomer")
print(f"Columns: {[col['COLUMN_NAME'] for col in schema['columns']]}")

# Get specific DocType metadata
meta = builder.explore_doctype_metadata("Sales Invoice")
print(f"Module: {meta['module']}")
print(f"Is Submittable: {meta['is_submittable']}")
print(f"Link Fields: {[l['linked_doctype'] for l in meta['link_fields']]}")
```

### 3. REST API Access

```bash
# Build knowledge base
curl -X POST http://api.boror.shop/api/method/copilot.api.tools.database_knowledge_builder.build_knowledge_base \
  -H "Authorization: token YOUR_TOKEN"

# Query knowledge
curl -X POST http://api.boror.shop/api/method/copilot.api.tools.database_knowledge_builder.query_schema_knowledge \
  -H "Authorization: token YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "sales order fields", "max_results": 5}'

# Get statistics
curl http://api.boror.shop/api/method/copilot.api.tools.database_knowledge_builder.get_knowledge_statistics \
  -H "Authorization: token YOUR_TOKEN"
```

## Example Use Cases

### Use Case 1: Building a Custom Module

**User Request**: "I need to build a project management system"

**Agent Workflow**:
1. Query schema: `query_schema_knowledge("project management related tables")`
2. Discovers: `tabProject`, `tabTask`, `tabTimesheet` already exist
3. Explores existing: `get_related_doctypes("Project")`
4. Finds links to: `User`, `Company`, `Customer`, `Sales Order`
5. Plans: "Reuse Project DocType, extend with custom fields, create custom reports"

### Use Case 2: Understanding Relationships

**User Request**: "How is Customer connected to Sales Invoice?"

**Agent Workflow**:
1. Query: `query_schema_knowledge("Customer Sales Invoice relationship")`
2. Finds: Sales Invoice has `customer` Link field to Customer
3. Finds: Sales Invoice has `customer_name`, `customer_group` fields
4. Discovers: Payment Entry also links Customer
5. Shows complete relationship map

### Use Case 3: Finding Reusable Components

**User Request**: "I need a way to track inventory"

**Agent Workflow**:
1. Query: `query_schema_knowledge("inventory stock tracking")`
2. Discovers: Stock Entry, Stock Ledger Entry, Bin
3. Explores: `get_related_doctypes("Stock Entry")`
4. Finds: Item, Warehouse, Batch, Serial No all integrated
5. Recommends: "Use existing Stock Entry system"

## Maintenance

### When to Rebuild

Rebuild the knowledge base when:
- New custom DocTypes are created
- DocType fields are modified significantly
- New tables are added
- After major ERPNext updates

### Checking Knowledge Base Status

```python
from copilot.api.tools.database_knowledge_builder import get_knowledge_statistics

stats = get_knowledge_statistics()
print(f"Total entries: {stats['total_entries']}")
print(f"Tables: {stats['tables']}")
print(f"DocTypes: {stats['doctypes']}")
```

### Clearing the Knowledge Base

```python
from copilot.api.tools.database_knowledge_builder import clear_knowledge_base

result = clear_knowledge_base()
print(result['message'])
```

Then rebuild:

```python
from copilot.api.tools.database_knowledge_builder import build_knowledge_base

result = build_knowledge_base()
print(result['statistics'])
```

## Architecture

### Storage Structure

```
ChromaDB Collection: "memories"
Namespace: "database_schema"

Each entry contains:
- content: Natural language description
- embedding: 384-dim vector (sentence-transformers)
- metadata:
  - type: "table" or "doctype"
  - table_name/doctype: Name
  - column_count/field_count: Number of fields
  - timestamp: When stored
  - module: For DocTypes
  - is_submittable, is_child, etc: Flags
```

### Query Process

```
User Query
  ↓
query_schema_knowledge("sales order fields")
  ↓
Generate query embedding (sentence-transformers)
  ↓
ChromaDB cosine similarity search
  ↓
Return top N most similar entries
  ↓
Agent reads natural language descriptions
  ↓
Agent understands schema and builds system
```

## Performance

- **Build time**: 3-5 minutes for 800+ DocTypes
- **Query time**: 100-200ms for semantic search
- **Storage**: ~2-5MB for 800+ DocTypes
- **Accuracy**: High semantic relevance (sentence-transformers)

## Integration with Planning Agent

The orchestrator agent now has enhanced planning capabilities:

```python
**Phase 2: PLANNING**
1. Discovery - What already exists?
   - Use query_schema_knowledge() to search all tables/DocTypes
   - Use get_all_doctypes() for full list
   - Use get_related_doctypes() to map relationships
   - Identify reusable components

2. Design - What needs to be built?
   - Based on discovered components
   - Leverage existing relationships
   - Minimize new DocType creation
```

## Troubleshooting

### Issue: "Schema knowledge base not available"

**Solution**: The knowledge base hasn't been built yet. Run:
```python
from copilot.api.tools.database_knowledge_builder import build_knowledge_base
build_knowledge_base()
```

### Issue: "No results found" for queries

**Possible causes**:
1. Knowledge base not built - build it first
2. Query too specific - try broader terms
3. Typos in query - check spelling

### Issue: Build takes too long

**Solutions**:
- Run during off-hours
- Build is one-time, subsequent queries are fast
- Consider building for specific modules first (modify script)

### Issue: Out of date information

**Solution**: Rebuild the knowledge base:
```python
from copilot.api.tools.database_knowledge_builder import clear_knowledge_base, build_knowledge_base

clear_knowledge_base()
build_knowledge_base()
```

## Best Practices

1. **Build once, query many** - Build the knowledge base once, then query as needed
2. **Rebuild after schema changes** - Keep knowledge base current
3. **Use semantic queries** - Ask natural questions, not exact SQL
4. **Combine with other tools** - Use with `get_all_doctypes()`, `describe_table()` for complete view
5. **Trust the agent** - The agent knows how to use these tools effectively

## Conclusion

The Database Knowledge Base transforms the planning agent from reactive to proactive. Instead of guessing what exists, it can:

- **Discover** what's already built
- **Understand** relationships and structures
- **Plan** intelligently with full context
- **Build** efficiently by reusing components
- **Avoid** duplication and conflicts

This is a game-changer for system building in Frappe/ERPNext! 🚀
