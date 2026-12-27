# File Agent - Quick Reference Card

## 🚀 Initialization

```python
from copilot.api.chat_strands import CopilotSwarm

swarm = CopilotSwarm(config={}, user_id="Administrator")
file_tools = swarm.file_agent._tool_instance
```

## 🔍 Find DocTypes

```python
# Find in specific app
result = file_tools.find_doctype("AI Credentials", "copilot")

# Find across all apps
result = file_tools.find_doctype("User")

# Access results
if result['found']:
    print(result['app'])           # 'copilot'
    print(result['base_path'])     # '/path/to/doctype/'
    print(result['files']['py'])   # Python file path
    print(result['files']['js'])   # JavaScript file path
    print(result['files']['json']) # Schema file path
```

## 📁 Find Files

```python
# Find by pattern
files = file_tools.find_files("chat*.py", "copilot")

# Find by type
files = file_tools.find_files("*.json", file_type="json")

# Across all apps
files = file_tools.find_files("memory", max_results=10)

# Results
for f in files:
    print(f['name'])           # Filename
    print(f['path'])           # Full path
    print(f['relative_path'])  # Relative to apps/
    print(f['size'])           # Bytes
    print(f['app'])            # App name
```

## 📖 Read Files

### Full Mode
```python
result = file_tools.read_file("apps/copilot/copilot/api/chat.py")
print(result['content'])
```

### Lines Mode
```python
result = file_tools.read_file(
    "apps/copilot/copilot/api/chat.py",
    mode="lines",
    start_line=1,
    end_line=50
)
print(result['content'])
```

### Search Mode
```python
result = file_tools.read_file(
    "apps/copilot/copilot/api/chat.py",
    mode="search",
    search_pattern="def chat"
)
for match in result['matches']:
    print(f"Line {match['line_number']}: {match['content']}")
```

### Stats Mode
```python
result = file_tools.read_file("apps/copilot/copilot/api/chat.py", mode="stats")
print(f"Lines: {result['stats']['lines']}")
print(f"Words: {result['stats']['words']}")
print(f"Characters: {result['stats']['characters']}")
```

## ✍️ Write Files

```python
# Create new file
file_tools.write_file(
    "apps/copilot/copilot/api/new.py",
    "# New file\n",
    mode="create"
)

# Append to file
file_tools.write_file(
    "apps/copilot/copilot/api/log.txt",
    "New entry\n",
    mode="append"
)

# Overwrite file
file_tools.write_file(
    "apps/copilot/copilot/api/config.json",
    "{}",
    mode="overwrite"
)
```

## ✏️ Edit Files

### View
```python
file_tools.edit_file("path/to/file.py", command="view", view_range=50)
```

### Replace String
```python
file_tools.edit_file(
    "path/to/file.py",
    command="str_replace",
    old_str="old text",
    new_str="new text"
)
```

### Insert After Line
```python
file_tools.edit_file(
    "path/to/file.py",
    command="insert_after",
    line_number=10,
    new_str="# New comment\n"
)
```

### Insert Before Line
```python
file_tools.edit_file(
    "path/to/file.py",
    command="insert_before",
    line_number=10,
    new_str="# Header\n"
)
```

### Delete Lines
```python
file_tools.edit_file(
    "path/to/file.py",
    command="delete_lines",
    start_line=20,
    end_line=25
)
```

## 🔧 Bench Commands

```python
# Restart server (after Python changes)
file_tools.bench_command("restart")

# Build app (after JS/CSS changes)
file_tools.bench_command("build", app_name="copilot")

# Migrate database (after DocType changes)
file_tools.bench_command("migrate")

# Clear cache
file_tools.bench_command("clear-cache")

# Run in background
file_tools.bench_command("build", app_name="copilot", background=True)
```

## 📂 List Directories

```python
# List directory
result = file_tools.list_directory("apps/copilot/copilot/api")
print(f"Files: {result['file_count']}")
print(f"Directories: {result['directory_count']}")

# Recursive listing
result = file_tools.list_directory(
    "apps/copilot",
    recursive=True,
    file_types=["py", "js"]
)

# Browse results
for f in result['files']:
    print(f['name'])
for d in result['directories']:
    print(d['name'])
```

## 🔄 Common Workflows

### Find and Read DocType
```python
# 1. Find
doctype = file_tools.find_doctype("User", "frappe")

# 2. Read Python file
if doctype['found']:
    content = file_tools.read_file(
        doctype['files']['py'],
        mode="lines",
        start_line=1,
        end_line=100
    )
```

### Search and Modify
```python
# 1. Find files
files = file_tools.find_files("*memory*.py", "copilot")

# 2. Search in files
for file in files:
    result = file_tools.read_file(
        file['path'],
        mode="search",
        search_pattern="def store_memory"
    )
    if result['match_count'] > 0:
        # 3. Edit file
        file_tools.edit_file(
            file['path'],
            command="str_replace",
            old_str="old code",
            new_str="new code"
        )
```

### Deploy Changes
```python
# 1. Modify file
file_tools.edit_file(...)

# 2. Build (if JS/CSS)
file_tools.bench_command("build", app_name="copilot")

# 3. Restart (if Python)
file_tools.bench_command("restart")
```

## 💬 Natural Language

```python
# Use through swarm chat
swarm.chat("Find the User DocType")
swarm.chat("Show me the first 50 lines of chat_strands.py")
swarm.chat("List all Python files in copilot/api")
swarm.chat("Build the copilot app")
swarm.chat("Restart the server")
```

## 🎯 Path Formats

```python
# Absolute path
"/home/frappe/frappe-bench/apps/copilot/copilot/api/chat.py"

# Relative to bench
"apps/copilot/copilot/api/chat.py"

# Both work automatically
```

## 📊 Return Values

All tools return dictionaries with:
- `success` - Operation success status
- `error` - Error message if failed
- Tool-specific data

```python
# Example return
{
    'found': True,
    'app': 'copilot',
    'base_path': '/path/to/doctype',
    'files': {
        'json': '/path/to/file.json',
        'py': '/path/to/file.py',
        'js': '/path/to/file.js'
    }
}
```

## ⚠️ Best Practices

1. **Find before modifying**: Always locate files first
2. **Read before editing**: Check current content
3. **Use appropriate commands**: restart vs build vs migrate
4. **Handle errors**: Check result['success']
5. **Validate paths**: Ensure files exist

## 🔒 Security

- ✅ Path validation (no directory traversal)
- ✅ Permission checks
- ✅ Safe operations (read-only default)
- ✅ Operation logging

## 📚 More Info

See full documentation:
- `FILE_AGENT_README.md` - Complete guide
- `SWARM_AGENTS_ROSTER.md` - All agents
- `file_agent.py` - Source code

---

**Quick Start:**
```python
from copilot.api.chat_strands import CopilotSwarm
swarm = CopilotSwarm(config={}, user_id="Administrator")
swarm.chat("Find the User DocType")
```

**Ready to automate! 🚀**
