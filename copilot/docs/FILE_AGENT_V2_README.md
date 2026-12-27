# File Agent v2.0 - Advanced Edition

**Enhanced Frappe File Operations with Strands Advanced Tools**

## 🚀 What's New in v2.0

The File Agent has been upgraded with powerful Strands tools that provide:

- **🎨 Rich Syntax Highlighting**: View code with beautiful formatting
- **🐍 Python REPL**: Test code before committing changes
- **↩️  Undo Support**: Automatic backups and rollback capability
- **🔍 Smart Replacements**: Pattern-based editing with context awareness
- **📊 Beautiful Output**: Rich console formatting with panels and tables

## 📦 Installed Tools

```bash
pip install 'strands-agents-tools[editor]'      # Editor with syntax highlighting
pip install 'strands-agents-tools[python_repl]' # Python REPL for code testing
pip install 'strands-agents-tools[file_read]'   # Enhanced file reading
pip install 'strands-agents-tools[file_write]'  # Enhanced file writing
```

## 🛠️ Available Tools

### 1. Editor Tool (NEW) ✨

The most powerful tool for file operations with rich output formatting.

#### Commands

##### `view` - Display File with Syntax Highlighting
```python
# View Python file with syntax highlighting
editor(command="view", path="/home/frappe/frappe-bench/apps/copilot/copilot/api/chat_strands.py")

# View JSON configuration
editor(command="view", path="/home/frappe/frappe-bench/sites/api.boror.shop/site_config.json")
```

**Features:**
- Automatic syntax highlighting (Python, JavaScript, JSON, HTML, CSS, etc.)
- Line numbers for easy reference
- Rich console output with panels
- Smart truncation for large files

##### `create` - Create New File
```python
# Create a new Python file
editor(
    command="create",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/api/new_module.py",
    file_text="""'''
New Module for Copilot
'''

import frappe

def hello():
    return "Hello from new module!"
"""
)
```

**Features:**
- Automatic directory creation
- Syntax validation
- Rich confirmation output

##### `str_replace` - Precise String Replacement
```python
# Replace a function definition
editor(
    command="str_replace",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/api/chat.py",
    old_str="""def old_function(param):
    return param * 2""",
    new_str="""def new_function(param, multiplier=2):
    '''Enhanced function with configurable multiplier'''
    return param * multiplier"""
)

# Replace configuration value
editor(
    command="str_replace",
    path="/home/frappe/frappe-bench/sites/api.boror.shop/site_config.json",
    old_str='"developer_mode": 0',
    new_str='"developer_mode": 1'
)
```

**Features:**
- Exact string matching
- Pattern-based replacements
- Automatic backup creation
- Rich diff output

##### `insert` - Smart Line Insertion
```python
# Insert after a specific line number
editor(
    command="insert",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/api/chat.py",
    insert_line=50,  # Line number
    new_str="    # This is a new comment\n"
)

# Insert after finding text (smart search)
editor(
    command="insert",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/api/chat.py",
    insert_line="def my_function",  # Search text
    new_str="    # Added documentation\n"
)
```

**Features:**
- Line number or text-based insertion
- Context-aware placement
- Fuzzy text matching

##### `undo_edit` - Rollback Changes
```python
# Undo the last edit
editor(
    command="undo_edit",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/api/chat.py"
)
```

**Features:**
- Automatic backup before edits
- One-step rollback
- Safe experimentation

---

### 2. Python REPL (NEW) 🐍

Execute Python code in a persistent environment - perfect for testing before committing changes.

#### Basic Execution
```python
# Test a simple function
python_repl(code="print('Hello from REPL!')")

# Test Frappe API
python_repl(code="""
import frappe
users = frappe.get_all('User', limit=5, fields=['name', 'email'])
for user in users:
    print(f"{user.name}: {user.email}")
""")
```

#### State Persistence
```python
# Define a variable (state persists)
python_repl(code="x = 10")

# Use it later (same session)
python_repl(code="print(x * 2)")  # Output: 20

# Define a function
python_repl(code="""
def calculate(a, b):
    return a + b
""")

# Use the function
python_repl(code="print(calculate(5, 7))")  # Output: 12
```

#### Testing Before File Edits
```python
# Test function logic before adding to file
python_repl(code="""
def validate_email(email):
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

# Test cases
print(validate_email('test@example.com'))  # True
print(validate_email('invalid'))  # False
""")

# If tests pass, add to file with editor
editor(
    command="str_replace",
    path=".../utils.py",
    old_str="# Add new functions here",
    new_str="""# Add new functions here

def validate_email(email):
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))
"""
)
```

#### Interactive Mode
```python
# Interactive input (PTY support)
python_repl(
    code="name = input('Enter your name: ')",
    interactive=True
)
```

#### Reset State
```python
# Clear all variables and start fresh
python_repl(
    code="print('Fresh start')",
    reset_state=True
)
```

---

### 3. Enhanced File Operations

#### file_read - Enhanced File Reading
```python
# Read file with better error handling
file_read(path="/home/frappe/frappe-bench/apps/copilot/copilot/api/chat_strands.py")
```

#### file_write - Enhanced File Writing
```python
# Write file with safety checks
file_write(
    path="/home/frappe/frappe-bench/apps/copilot/copilot/api/test.txt",
    content="Test content\n"
)
```

---

### 4. Frappe-Specific Tools (Legacy)

These tools remain available for Frappe-specific operations:

#### find_doctype
```python
find_doctype(doctype_name="AI Credentials", app_name="copilot")
```

#### find_files
```python
find_files(pattern="chat*.py", app_name="copilot")
```

#### list_directory
```python
list_directory(path="apps/copilot/copilot/api", recursive=True, file_types=["py"])
```

#### bench_command
```python
bench_command(command="restart")
bench_command(command="build", app_name="copilot")
bench_command(command="migrate")
bench_command(command="clear-cache")
```

---

## 💡 Common Workflows

### Workflow 1: Add Method to DocType

```python
# Step 1: Find the DocType
find_doctype("AI Credentials", "copilot")
# → Returns: /home/frappe/frappe-bench/apps/copilot/copilot/doctype/ai_credentials/ai_credentials.py

# Step 2: View current code with syntax highlighting
editor(
    command="view",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/doctype/ai_credentials/ai_credentials.py"
)

# Step 3: Test new method in REPL first
python_repl(code="""
def get_active_key(self):
    '''Get the active API key'''
    return self.api_key if self.is_active else None

# Test the logic
class MockSelf:
    api_key = "test-key"
    is_active = True

test = MockSelf()
print(get_active_key(test))  # Should print: test-key
""")

# Step 4: Add method to file
editor(
    command="str_replace",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/doctype/ai_credentials/ai_credentials.py",
    old_str="""class AICredentials(Document):
\tpass""",
    new_str="""class AICredentials(Document):
\tdef get_active_key(self):
\t\t'''Get the active API key'''
\t\treturn self.api_key if self.is_active else None"""
)

# Step 5: Restart server
bench_command(command="restart")

# Step 6: Test in REPL
python_repl(code="""
import frappe
doc = frappe.get_doc('AI Credentials', 'OpenAI')
print(doc.get_active_key())
""")
```

### Workflow 2: Debug and Fix Code

```python
# Step 1: View file with issue
editor(command="view", path=".../problematic_file.py")

# Step 2: Test fix in REPL
python_repl(code="""
# Test the problematic function
def fixed_function(data):
    if not data:
        return []
    return [x * 2 for x in data]

# Test cases
print(fixed_function([1, 2, 3]))  # [2, 4, 6]
print(fixed_function([]))  # []
print(fixed_function(None))  # []
""")

# Step 3: Apply fix
editor(
    command="str_replace",
    path=".../problematic_file.py",
    old_str="def buggy_function(data):\n    return [x * 2 for x in data]",
    new_str="""def fixed_function(data):
    if not data:
        return []
    return [x * 2 for x in data]"""
)

# Step 4: If something goes wrong, undo
editor(command="undo_edit", path=".../problematic_file.py")
```

### Workflow 3: Create New API Endpoint

```python
# Step 1: Create new file with boilerplate
editor(
    command="create",
    path="/home/frappe/frappe-bench/apps/copilot/copilot/api/new_endpoint.py",
    file_text="""'''
New API Endpoint
'''

import frappe

@frappe.whitelist()
def my_new_api(param1, param2=None):
    '''
    New API endpoint
    
    Args:
        param1: Required parameter
        param2: Optional parameter
        
    Returns:
        dict: Response data
    '''
    return {
        'success': True,
        'data': {
            'param1': param1,
            'param2': param2
        }
    }
"""
)

# Step 2: Test the function logic in REPL
python_repl(code="""
def my_new_api(param1, param2=None):
    return {
        'success': True,
        'data': {
            'param1': param1,
            'param2': param2
        }
    }

# Test
print(my_new_api('test', 'value'))
""")

# Step 3: Restart server
bench_command(command="restart")

# Step 4: Test API endpoint
python_repl(code="""
import frappe
result = frappe.call('copilot.api.new_endpoint.my_new_api', 
                     param1='test', param2='value')
print(result)
""")
```

### Workflow 4: Update Configuration

```python
# Step 1: View current config
editor(
    command="view",
    path="/home/frappe/frappe-bench/sites/api.boror.shop/site_config.json"
)

# Step 2: Update configuration
editor(
    command="str_replace",
    path="/home/frappe/frappe-bench/sites/api.boror.shop/site_config.json",
    old_str='"developer_mode": 0',
    new_str='"developer_mode": 1'
)

# Step 3: Clear cache
bench_command(command="clear-cache")

# Step 4: Verify in REPL
python_repl(code="""
import frappe
print(f"Developer Mode: {frappe.conf.developer_mode}")
""")
```

---

## 🎯 Best Practices

### 1. Always View Before Editing
```python
# ❌ Bad: Edit without viewing
editor(command="str_replace", path="file.py", old_str="...", new_str="...")

# ✅ Good: View first to understand context
editor(command="view", path="file.py")
editor(command="str_replace", path="file.py", old_str="...", new_str="...")
```

### 2. Test in REPL Before Committing
```python
# ❌ Bad: Add untested code
editor(command="str_replace", path="file.py", old_str="...", new_str="def new_func(): ...")

# ✅ Good: Test first
python_repl(code="def new_func(): return 'test'\nprint(new_func())")
editor(command="str_replace", path="file.py", old_str="...", new_str="def new_func(): ...")
```

### 3. Use Appropriate Bench Commands
```python
# Python file changes
editor(command="str_replace", path=".../backend.py", ...)
bench_command(command="restart")

# JavaScript/CSS changes
editor(command="str_replace", path=".../frontend.js", ...)
bench_command(command="build", app_name="copilot")

# DocType schema changes
editor(command="str_replace", path=".../doctype.json", ...)
bench_command(command="migrate")
```

### 4. Use Undo for Safe Experimentation
```python
# Try a change
editor(command="str_replace", path="file.py", old_str="...", new_str="...")

# Test it
python_repl(code="import module; module.test()")

# If it doesn't work, undo
editor(command="undo_edit", path="file.py")
```

---

## 🔥 Advanced Tips

### Tip 1: Chain Operations in REPL
```python
python_repl(code="""
import frappe
from datetime import datetime, timedelta

# Complex data processing
users = frappe.get_all('User', 
                       filters={'creation': ['>', (datetime.now() - timedelta(days=7)).isoformat()]},
                       fields=['name', 'email', 'creation'])

# Process and display
for user in users:
    print(f"{user.name} ({user.email}) - Created: {user.creation}")

print(f"\\nTotal new users: {len(users)}")
""")
```

### Tip 2: Use REPL for Schema Exploration
```python
python_repl(code="""
import frappe

# Get DocType meta
meta = frappe.get_meta('AI Credentials')

# Show all fields
print("\\nFields:")
for field in meta.fields:
    print(f"  - {field.fieldname} ({field.fieldtype})")

# Show all methods
print("\\nMethods:")
import inspect
doc = frappe.get_doc('AI Credentials', 'OpenAI')
for name, method in inspect.getmembers(doc, predicate=inspect.ismethod):
    if not name.startswith('_'):
        print(f"  - {name}")
""")
```

### Tip 3: Pattern-Based Replacements
```python
# Replace all occurrences of a pattern
editor(
    command="str_replace",
    path="file.py",
    old_str="old_pattern.*end",  # Regex-like pattern
    new_str="new_pattern_end"
)
```

### Tip 4: Multi-File Operations
```python
# Find all files
files = find_files(pattern="*.py", app_name="copilot")

# Process each file
for file_info in files['files']:
    path = file_info['path']
    editor(command="view", path=path)
    # Make changes as needed
```

---

## 📊 Tool Comparison

| Operation | Legacy Tool | Advanced Tool (v2.0) | Advantages |
|-----------|-------------|----------------------|------------|
| View File | `read_file()` | `editor(command="view")` | Syntax highlighting, rich output |
| Edit File | `edit_file()` | `editor(command="str_replace")` | Undo support, better diffs |
| Create File | `write_file()` | `editor(command="create")` | Rich validation, better errors |
| Test Code | N/A | `python_repl()` | Test before committing |
| Insert Text | `edit_file()` | `editor(command="insert")` | Smart line finding |

---

## 🚦 Migration Guide

### From v1.0 to v2.0

#### Old Way (v1.0):
```python
# View file
read_file(path="file.py", mode="full")

# Edit file
edit_file(path="file.py", command="str_replace", old_str="...", new_str="...")

# No way to test code
# No undo support
```

#### New Way (v2.0):
```python
# View file with syntax highlighting
editor(command="view", path="file.py")

# Test code first
python_repl(code="def new_func(): return 'test'")

# Edit file with undo support
editor(command="str_replace", path="file.py", old_str="...", new_str="...")

# Undo if needed
editor(command="undo_edit", path="file.py")
```

---

## 🎓 Learning Path

1. **Beginner**: Start with `editor(command="view")` to explore files
2. **Intermediate**: Use `python_repl()` to test Frappe APIs
3. **Advanced**: Combine REPL testing → editor changes → bench commands
4. **Expert**: Use undo, pattern replacements, and multi-file operations

---

## 📚 Additional Resources

- **Strands Documentation**: [Strands Agents](https://github.com/strands-agents/strands)
- **Strands Tools**: [strands-agents-tools](https://pypi.org/project/strands-agents-tools/)
- **Frappe Framework**: [Frappe Docs](https://frappeframework.com/docs)
- **File Agent v1.0**: See `FILE_AGENT_README.md` for legacy documentation

---

## 🆘 Troubleshooting

### Issue: Tools not available
```python
# Check if tools are loaded
agent = create_file_agent()
print(agent._tools_status)
# Should show: "with advanced Strands tools"
```

### Issue: REPL state issues
```python
# Reset REPL state
python_repl(code="print('reset')", reset_state=True)
```

### Issue: Undo not working
```python
# Check if backup exists
# Backups are automatic, but file must have been edited with editor tool
```

---

## 🎉 Summary

**File Agent v2.0** brings professional-grade file operations to Frappe development:

✅ **Rich UI**: Syntax highlighting and beautiful output  
✅ **Safe**: Automatic backups and undo support  
✅ **Smart**: Test code before committing  
✅ **Fast**: Content caching and optimized operations  
✅ **Complete**: All Frappe-specific and general file operations  

**Try it now in your Copilot chat!**

```
"Show me chat_strands.py with syntax highlighting"
"Test this Python code: import frappe; print(frappe.get_all('User', limit=5))"
"Add a new method to AI Credentials DocType"
"Build the copilot app"
```

---

*Updated: November 25, 2025*  
*Version: 2.0.0*  
*Author: Copilot Team*
