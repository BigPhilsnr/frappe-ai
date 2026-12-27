# File Agent v2.0 - Quick Reference

## 🎨 Editor Tool

### View File
```python
editor(command="view", path="/full/path/to/file.py")
```

### Create File
```python
editor(command="create", path="/full/path/to/file.py", file_text="content")
```

### Replace String
```python
editor(command="str_replace", path="/full/path/to/file.py", 
       old_str="old text", new_str="new text")
```

### Insert Line
```python
# By line number
editor(command="insert", path="/full/path/to/file.py", 
       insert_line=50, new_str="new content\n")

# By search text
editor(command="insert", path="/full/path/to/file.py", 
       insert_line="def my_function", new_str="# comment\n")
```

### Undo Last Edit
```python
editor(command="undo_edit", path="/full/path/to/file.py")
```

---

## 🐍 Python REPL

### Execute Code
```python
python_repl(code="print('Hello World')")
```

### Test Frappe API
```python
python_repl(code="""
import frappe
users = frappe.get_all('User', limit=5)
print(users)
""")
```

### State Persistence
```python
python_repl(code="x = 10")
python_repl(code="print(x * 2)")  # Uses x from previous call
```

### Reset State
```python
python_repl(code="print('fresh')", reset_state=True)
```

---

## 📂 File Operations

### Enhanced Read
```python
file_read(path="/full/path/to/file.txt")
```

### Enhanced Write
```python
file_write(path="/full/path/to/file.txt", content="content here")
```

---

## 🔍 Frappe-Specific Tools

### Find DocType
```python
find_doctype(doctype_name="AI Credentials", app_name="copilot")
```

### Find Files
```python
find_files(pattern="chat*.py", app_name="copilot")
```

### List Directory
```python
list_directory(path="apps/copilot/copilot/api", recursive=True)
```

### Bench Commands
```python
bench_command(command="restart")
bench_command(command="build", app_name="copilot")
bench_command(command="migrate")
bench_command(command="clear-cache")
```

---

## 💡 Common Patterns

### Pattern: View → Test → Edit → Validate

```python
# 1. View file
editor(command="view", path=".../file.py")

# 2. Test logic in REPL
python_repl(code="def test(): return 'ok'")

# 3. Edit file
editor(command="str_replace", path=".../file.py", 
       old_str="old", new_str="new")

# 4. Restart
bench_command(command="restart")

# 5. Validate in REPL
python_repl(code="import module; module.test()")
```

### Pattern: Safe Experimentation

```python
# Try a change
editor(command="str_replace", path=".../file.py", ...)

# Test it
python_repl(code="import module; module.test()")

# If bad, undo
editor(command="undo_edit", path=".../file.py")
```

### Pattern: Add Method to DocType

```python
# 1. Find DocType
result = find_doctype("AI Credentials")
path = result['files']['py']

# 2. View current code
editor(command="view", path=path)

# 3. Test method
python_repl(code="def new_method(self): return 'test'")

# 4. Add to file
editor(command="str_replace", path=path,
       old_str="class AICredentials(Document):\n\tpass",
       new_str="class AICredentials(Document):\n\tdef new_method(self):\n\t\treturn 'test'")

# 5. Restart
bench_command(command="restart")
```

---

## 🎯 Tool Selection Guide

| Task | Best Tool | Alternative |
|------|-----------|-------------|
| View file | `editor(command="view")` | `file_read()` |
| Edit file | `editor(command="str_replace")` | Legacy `edit_file()` |
| Create file | `editor(command="create")` | `file_write()` |
| Test Python | `python_repl()` | N/A (new) |
| Find DocType | `find_doctype()` | N/A (Frappe-specific) |
| Bench ops | `bench_command()` | N/A (Frappe-specific) |
| Insert text | `editor(command="insert")` | Legacy `edit_file()` |
| Undo changes | `editor(command="undo_edit")` | N/A (new) |

---

## 🚀 Chat Examples

Try these in your Copilot chat:

```
"Show me chat_strands.py with syntax highlighting"

"Test this code: import frappe; print(frappe.get_all('User', limit=5))"

"Find the AI Credentials DocType"

"Add a method called get_key to AI Credentials that returns the api_key"

"Create a new file at apps/copilot/copilot/api/test.py"

"Build the copilot app"

"Replace 'old_function' with 'new_function' in chat.py"

"Undo the last edit to chat.py"
```

---

## ⚡ Pro Tips

1. **Always view before editing**: `editor(command="view")` first
2. **Test in REPL before committing**: Validate logic with `python_repl()`
3. **Use undo fearlessly**: Experiment safely with `undo_edit`
4. **Leverage state persistence**: Define functions in REPL for reuse
5. **Appropriate bench commands**: 
   - Python → `restart`
   - JS/CSS → `build --app name`
   - Schema → `migrate`

---

*Version: 2.0.0 | Updated: November 25, 2025*
