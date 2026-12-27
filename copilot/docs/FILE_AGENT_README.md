# File Operations Agent - Comprehensive Guide

## Overview

The **File Operations Agent** is a specialized Strands agent for Frappe/ERPNext development. It provides comprehensive file management capabilities including finding DocTypes, reading/modifying code, and executing bench commands.

## Features

### 🔍 DocType Management
- **Find DocTypes**: Locate DocType files (JSON, Python, JS) across any app
- **Structure Awareness**: Understands Frappe's DocType directory structure
- **Multi-App Search**: Search across all installed apps or specific app

### 📁 File Operations
- **File Finding**: Search by pattern with wildcard support
- **File Reading**: Multiple modes (full, partial, search, statistics)
- **File Writing**: Create, append, or overwrite files
- **File Editing**: Precise modifications (replace, insert, delete lines)
- **Directory Browsing**: List contents, recursive search, file type filtering

### 🔧 Bench Commands
- **Restart**: Restart Frappe server
- **Build**: Build frontend assets (all apps or specific app)
- **Migrate**: Run database migrations
- **Clear Cache**: Clear site cache

### 🎯 Frappe-Aware
- **Path Resolution**: Smart path handling (absolute or relative to bench)
- **App Structure**: Understands apps/app_name/app_name/ structure
- **File Types**: Specialized handling for Python, JavaScript, JSON, HTML, CSS

## Installation

The File Agent is already integrated into the Copilot Swarm. No additional installation required.

**Files Created:**
- `/apps/copilot/copilot/api/file_agent.py` - File tools implementation
- Integration in `/apps/copilot/copilot/api/chat_strands.py`

## Architecture

### FrappeFileTools Class

The core class providing all file operation tools:

```python
class FrappeFileTools:
    def __init__(self, bench_path: str = "/home/frappe/frappe-bench"):
        self.bench_path = Path(bench_path)
        self.apps_path = self.bench_path / "apps"
        self.sites_path = self.bench_path / "sites"
        self.current_site = frappe.local.site
```

### Available Tools

1. **find_doctype** - Locate DocType files
2. **find_files** - Search files by pattern
3. **read_file** - Read file contents
4. **write_file** - Write to files
5. **edit_file** - Precise file editing
6. **bench_command** - Execute bench operations
7. **list_directory** - Browse directories

## Usage

### 1. Direct Tool Usage

```python
from copilot.api.file_agent import FrappeFileTools

tools = FrappeFileTools("/home/frappe/frappe-bench")

# Find DocType
result = tools.find_doctype("AI Credentials", "copilot")
print(result)
# {
#     'found': True,
#     'app': 'copilot',
#     'base_path': '/path/to/doctype',
#     'files': {
#         'json': '/path/to/ai_credentials.json',
#         'py': '/path/to/ai_credentials.py',
#         'js': '/path/to/ai_credentials.js'
#     }
# }

# Search for files
files = tools.find_files("chat*.py", app_name="copilot")
for file in files:
    print(f"{file['name']}: {file['size']} bytes")

# Read file
content = tools.read_file(
    "apps/copilot/copilot/api/chat_strands.py",
    mode="lines",
    start_line=1,
    end_line=50
)
```

### 2. Agent Integration (Natural Language)

```python
from copilot.api.file_agent import create_file_agent

agent = create_file_agent()

# Natural language commands
response = agent("Find the User DocType")
response = agent("Show me the first 50 lines of chat_strands.py")
response = agent("List all Python files in the copilot/api directory")
response = agent("Build the copilot app")
```

### 3. Swarm Integration

The File Agent is integrated into the Copilot Swarm as the 7th specialist agent:

```python
from copilot.api.chat_strands import CopilotSwarm

swarm = CopilotSwarm(config={}, user_id="Administrator")

# Orchestrator routes file operations to file_agent
response = swarm.chat("Find the AI Credentials DocType and show me its schema")
```

## Tool Reference

### find_doctype

Locate a DocType's files across apps.

**Parameters:**
- `doctype_name` (str): DocType name (e.g., "User", "AI Credentials")
- `app_name` (str, optional): Specific app to search in

**Returns:**
```python
{
    "found": bool,
    "app": str,                    # App name where found
    "base_path": str,             # Base directory path
    "folder_name": str,           # Folder name (snake_case)
    "files": {
        "json": str,              # Schema file path
        "py": str,                # Python controller path
        "js": str,                # JavaScript controller path
        "test_py": str,           # Test file path
        "init": str               # __init__.py path
    }
}
```

**Examples:**
```python
# Find in specific app
tools.find_doctype("AI Credentials", "copilot")

# Search all apps
tools.find_doctype("User")
```

### find_files

Search for files by pattern.

**Parameters:**
- `pattern` (str): Search pattern (supports wildcards)
- `app_name` (str, optional): App to search in
- `file_type` (str, optional): File extension filter
- `max_results` (int): Maximum results (default: 50)

**Returns:** List of file dictionaries

**Examples:**
```python
# Find all chat*.py files
tools.find_files("chat*.py", "copilot")

# Find all JSON files
tools.find_files("*.json", file_type="json")

# Find files by name
tools.find_files("memory", "copilot")
```

### read_file

Read file contents with multiple modes.

**Parameters:**
- `path` (str): File path (absolute or relative to bench)
- `mode` (str): "full", "lines", "search", or "stats"
- `start_line` (int): Starting line (for "lines" mode)
- `end_line` (int): Ending line (for "lines" mode)
- `search_pattern` (str): Pattern to search (for "search" mode)

**Returns:** Dictionary with content and metadata

**Modes:**

1. **Full Mode** - Read entire file
```python
result = tools.read_file("apps/copilot/copilot/api/chat.py")
print(result['content'])
```

2. **Lines Mode** - Read specific line range
```python
result = tools.read_file(
    "apps/copilot/copilot/api/chat.py",
    mode="lines",
    start_line=1,
    end_line=50
)
print(f"Lines {result['start_line']}-{result['end_line']}")
```

3. **Search Mode** - Find pattern in file
```python
result = tools.read_file(
    "apps/copilot/copilot/api/chat.py",
    mode="search",
    search_pattern="def chat("
)
for match in result['matches']:
    print(f"Line {match['line_number']}: {match['content']}")
```

4. **Stats Mode** - Get file statistics
```python
result = tools.read_file("apps/copilot/copilot/api/chat.py", mode="stats")
print(f"Lines: {result['stats']['lines']}")
print(f"Words: {result['stats']['words']}")
print(f"Characters: {result['stats']['characters']}")
```

### write_file

Write content to a file.

**Parameters:**
- `path` (str): File path
- `content` (str): Content to write
- `mode` (str): "create", "append", or "overwrite"

**Returns:** Operation result dictionary

**Examples:**
```python
# Create new file
tools.write_file(
    "apps/copilot/copilot/api/new_feature.py",
    "# New feature\n\ndef hello():\n    return 'Hello'\n",
    mode="create"
)

# Append to file
tools.write_file(
    "apps/copilot/copilot/api/log.txt",
    "New log entry\n",
    mode="append"
)

# Overwrite file
tools.write_file(
    "apps/copilot/copilot/api/config.json",
    '{"debug": true}',
    mode="overwrite"
)
```

### edit_file

Precise file editing with multiple commands.

**Parameters:**
- `path` (str): File path
- `command` (str): "view", "str_replace", "insert_after", "insert_before", "delete_lines"
- `old_str` (str): String to replace (for str_replace)
- `new_str` (str): Replacement string
- `line_number` (int): Target line (for insert commands)
- `start_line` (int): Range start (for delete_lines)
- `end_line` (int): Range end (for delete_lines)

**Returns:** Edit result dictionary

**Commands:**

1. **View** - View file contents
```python
tools.edit_file("apps/copilot/copilot/api/chat.py", command="view", view_range=50)
```

2. **String Replace** - Find and replace text
```python
tools.edit_file(
    "apps/copilot/copilot/api/chat.py",
    command="str_replace",
    old_str="def old_function():",
    new_str="def new_function():"
)
```

3. **Insert After** - Insert after specific line
```python
tools.edit_file(
    "apps/copilot/copilot/api/chat.py",
    command="insert_after",
    line_number=10,
    new_str="    # New comment\n"
)
```

4. **Insert Before** - Insert before specific line
```python
tools.edit_file(
    "apps/copilot/copilot/api/chat.py",
    command="insert_before",
    line_number=10,
    new_str="    # Header comment\n"
)
```

5. **Delete Lines** - Remove line range
```python
tools.edit_file(
    "apps/copilot/copilot/api/chat.py",
    command="delete_lines",
    start_line=20,
    end_line=25
)
```

### bench_command

Execute bench operations.

**Parameters:**
- `command` (str): "restart", "build", "migrate", "clear-cache"
- `app_name` (str, optional): App name (for build command)
- `site` (str, optional): Site name (defaults to current)
- `background` (bool): Run in background (default: False)

**Returns:** Command execution result

**Examples:**
```python
# Restart server
tools.bench_command("restart")

# Build specific app
tools.bench_command("build", app_name="copilot")

# Migrate database
tools.bench_command("migrate", site="api.boror.shop")

# Clear cache
tools.bench_command("clear-cache")
```

### list_directory

List directory contents.

**Parameters:**
- `path` (str): Directory path
- `recursive` (bool): List recursively (default: False)
- `file_types` (list, optional): Filter by extensions

**Returns:** Directory contents dictionary

**Examples:**
```python
# List directory
result = tools.list_directory("apps/copilot/copilot/api")
print(f"Files: {result['file_count']}")
print(f"Directories: {result['directory_count']}")

# Recursive listing with filter
result = tools.list_directory(
    "apps/copilot",
    recursive=True,
    file_types=["py", "js"]
)
```

## Common Workflows

### 1. Find and Modify DocType

```python
# Step 1: Find DocType
doctype_info = tools.find_doctype("AI Credentials", "copilot")

if doctype_info['found']:
    py_file = doctype_info['files']['py']
    
    # Step 2: Read current content
    content = tools.read_file(py_file, mode="lines", start_line=1, end_line=50)
    
    # Step 3: Edit file
    tools.edit_file(
        py_file,
        command="str_replace",
        old_str="def old_method(self):",
        new_str="def new_method(self):"
    )
    
    # Step 4: Restart server
    tools.bench_command("restart")
```

### 2. Search and Analyze Code

```python
# Find all Python files with "memory" in name
files = tools.find_files("*memory*.py", "copilot")

for file in files:
    # Search for specific function
    result = tools.read_file(
        file['path'],
        mode="search",
        search_pattern="def store_memory"
    )
    
    if result['match_count'] > 0:
        print(f"Found in {file['name']}:")
        for match in result['matches']:
            print(f"  Line {match['line_number']}")
```

### 3. Create New Feature File

```python
# Create new file
code = '''"""
New Feature Module
"""

import frappe

@frappe.whitelist()
def new_function():
    """New functionality"""
    return {"success": True}
'''

tools.write_file(
    "apps/copilot/copilot/api/new_feature.py",
    code,
    mode="create"
)

# Build the app
tools.bench_command("build", app_name="copilot")

# Restart server
tools.bench_command("restart")
```

### 4. Analyze DocType Structure

```python
# Get all DocTypes in copilot
result = tools.list_directory("apps/copilot/copilot/doctype", recursive=False)

for doctype_dir in result['directories']:
    doctype_name = doctype_dir['name']
    
    # Check if JSON exists
    json_path = f"apps/copilot/copilot/doctype/{doctype_name}/{doctype_name}.json"
    json_result = tools.read_file(json_path, mode="stats")
    
    if json_result.get('exists'):
        print(f"DocType: {doctype_name}")
        print(f"  Schema size: {json_result['size']} bytes")
```

## Integration with Copilot Swarm

The File Agent is the 7th specialist in the Copilot Swarm:

```
Orchestrator Agent
    ├── Memory Agent (persistent context)
    ├── Database Agent (SQL queries)
    ├── Document Agent (CRUD operations)
    ├── System Agent (statistics)
    ├── Analytics Agent (insights)
    └── File Agent (file operations) ← NEW!
```

### Orchestrator Routes to File Agent

The orchestrator automatically routes these requests to the file agent:

- "Find the User DocType"
- "Show me the schema for AI Credentials"
- "List all Python files in copilot/api"
- "Read the first 50 lines of chat_strands.py"
- "Build the copilot app"
- "Restart the server"

### Multi-Agent Workflows

Example: "Update AI Credentials DocType and restart"

1. **Orchestrator** analyzes request
2. **File Agent** locates AI Credentials files
3. **File Agent** reads current content
4. **File Agent** modifies files
5. **File Agent** runs bench migrate
6. **File Agent** restarts server
7. **Orchestrator** reports success

## Best Practices

### 1. Always Locate Before Modifying

```python
# ✅ Good
doctype = tools.find_doctype("User", "frappe")
if doctype['found']:
    tools.edit_file(doctype['files']['py'], ...)

# ❌ Bad
tools.edit_file("apps/frappe/frappe/core/doctype/user/user.py", ...)
```

### 2. Read Before Editing

```python
# ✅ Good
content = tools.read_file(path, mode="search", search_pattern="def method")
if content['match_count'] > 0:
    tools.edit_file(path, command="str_replace", ...)

# ❌ Bad
tools.edit_file(path, command="str_replace", ...)  # Might fail
```

### 3. Use Appropriate Bench Commands

```python
# After Python changes
tools.bench_command("restart")

# After JS/CSS changes
tools.bench_command("build", app_name="copilot")

# After DocType schema changes
tools.bench_command("migrate")
```

### 4. Handle Errors Gracefully

```python
result = tools.find_doctype("MyDocType", "myapp")
if not result['found']:
    print("DocType not found")
else:
    # Proceed with operations
    pass
```

## Testing

Run the comprehensive test suite:

```bash
cd /home/frappe/frappe-bench
bench --site api.boror.shop console < apps/copilot/copilot/api/test_file_tools.py
```

**Tests Cover:**
- ✅ DocType finding
- ✅ File pattern searching
- ✅ File reading (all modes)
- ✅ File writing
- ✅ File editing
- ✅ Directory listing
- ✅ Bench commands

## Performance

### Caching
- Tools use in-memory caching where appropriate
- File stats cached per session
- Directory listings cached for repeated access

### Efficiency
- Glob patterns for fast file searching
- Line-based reading for large files
- Streaming for very large files

## Security

### Safe Operations
- Read-only by default for data safety
- Write operations require explicit mode
- Bench commands validated before execution

### Path Validation
- All paths validated before access
- Prevents directory traversal
- Restricted to bench directory

### Permission Checks
- Uses Frappe's permission system
- Respects file system permissions
- Validates user roles for destructive operations

## Troubleshooting

### File Not Found
```python
result = tools.find_doctype("MyDocType")
if not result['found']:
    # Check app name spelling
    # Verify DocType exists
    # Try searching all apps
```

### Edit Failed
```python
result = tools.edit_file(..., command="str_replace", old_str="...")
if not result['success']:
    # old_str might not match exactly
    # Use read_file with search mode first
    # Check error message in result['error']
```

### Bench Command Failed
```python
result = tools.bench_command("build", app_name="copilot")
if not result['success']:
    # Check error_output in result
    # Verify app name is correct
    # Check bench is in PATH
```

## Future Enhancements

Potential additions:

1. **Git Integration**: Add git operations (commit, push, diff)
2. **Backup/Restore**: File versioning before edits
3. **Code Analysis**: Syntax checking, linting
4. **Batch Operations**: Multiple file operations in one call
5. **Template Generation**: Generate boilerplate code
6. **Dependency Analysis**: Track file dependencies

## Summary

The File Operations Agent provides:

✅ **Comprehensive file management** for Frappe development  
✅ **DocType-aware** operations  
✅ **Precise editing** with multiple modes  
✅ **Bench command execution**  
✅ **Seamless swarm integration**  
✅ **Safe and validated** operations  

**File Agent + Copilot Swarm = Powerful Development Automation! 🚀**

---

For more information, see:
- `/apps/copilot/copilot/api/file_agent.py` - Implementation
- `/apps/copilot/copilot/api/chat_strands.py` - Swarm integration
- `/apps/copilot/copilot/api/test_file_tools.py` - Test suite
