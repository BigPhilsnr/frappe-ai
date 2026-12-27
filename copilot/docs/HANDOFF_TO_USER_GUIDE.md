# Handoff to User - Interactive Workflows Guide

## Overview

The `handoff_to_user` tool enables **human-in-the-loop workflows** where the AI agent can request user input, confirmation, or approval before proceeding with actions. This creates safer, more interactive AI experiences.

## Installation

```bash
pip install 'strands-agents-tools[handoff_to_user]'
```

**Status:** ✅ Installed and integrated into File Agent v2.0

## What is handoff_to_user?

The `handoff_to_user` tool allows the AI agent to:
- **Pause execution** and wait for user input
- **Request confirmation** before destructive operations
- **Ask questions** when agent cannot determine the best action
- **Provide status updates** and wait for user acknowledgment
- **Stop execution** completely and hand control to the user

## Function Signature

```python
handoff_to_user(
    message: str,              # Message to display to user
    breakout_of_loop: bool     # False = pause, True = stop completely
) -> str                       # Returns user's response
```

### Parameters

#### `message` (required)
The message or question to display to the user. Should be clear and actionable.

**Examples:**
- `"About to delete 10 files. Type 'yes' to confirm."`
- `"Which feature do you want: A (faster) or B (more flexible)?"`
- `"Please review the changes I made. Type 'continue' when ready."`

#### `breakout_of_loop` (required)
Controls whether execution continues or stops:

- **`False`** (Recommended): Pause and wait for user response, then continue
  - Use for confirmations
  - Use for requesting additional information
  - Use when agent needs user input to proceed

- **`True`**: Stop execution completely and hand off control
  - Use when task is complete and user should review
  - Use when agent cannot proceed without manual intervention
  - Use for complex decisions that require human judgment

## Usage Examples

### Example 1: Confirm Before Deletion (CRITICAL)

```python
# ALWAYS confirm before destructive actions
result = handoff_to_user(
    message="About to delete 5 temporary files:\n- temp1.py\n- temp2.py\n- temp3.py\n- temp4.py\n- temp5.py\n\nType 'yes' to confirm deletion.",
    breakout_of_loop=False
)

if result.lower() == 'yes':
    # Proceed with deletion
    for file in files:
        os.remove(file)
    return "Files deleted successfully"
else:
    return "Deletion cancelled by user"
```

### Example 2: Request User Choice

```python
# Let user choose between options
result = handoff_to_user(
    message="I can implement this feature in two ways:\n\nA) Fast implementation (2 hours, basic features)\nB) Comprehensive implementation (1 day, advanced features)\n\nWhich approach do you prefer? (Type 'A' or 'B')",
    breakout_of_loop=False
)

if result.upper() == 'A':
    implement_fast_version()
elif result.upper() == 'B':
    implement_comprehensive_version()
```

### Example 3: Request Additional Information

```python
# Ask for information agent cannot determine
result = handoff_to_user(
    message="I need the API endpoint URL for the external service. Please provide it:",
    breakout_of_loop=False
)

api_endpoint = result.strip()
# Continue with api_endpoint
```

### Example 4: Task Completion Review

```python
# Stop and let user review
handoff_to_user(
    message="I've completed the refactoring:\n- Moved 10 functions\n- Updated 15 imports\n- Added 5 tests\n\nPlease review the changes and run tests. The server has been restarted.",
    breakout_of_loop=True
)
# Execution stops here
```

### Example 5: Progress Update

```python
# Show progress and wait for acknowledgment
handoff_to_user(
    message="Step 1 of 3 completed: Database migration finished.\nReady to proceed with Step 2 (code updates)? Type 'yes' to continue.",
    breakout_of_loop=False
)
```

## Integration in File Agent

The `handoff_to_user` tool is fully integrated into the File Agent v2.0. The agent knows when to use it automatically.

### When File Agent Uses handoff_to_user

The File Agent is programmed to use `handoff_to_user` in these situations:

#### 1. **ALWAYS - Before Destructive Actions**
- Deleting files
- Overwriting important files without explicit user instruction
- Running potentially dangerous bench commands
- Major code refactoring

```
User: "Delete all log files"

Agent:
1. find_files("*.log")
2. handoff_to_user("Found 25 log files. Type 'yes' to delete.")
3. If confirmed: delete files
```

#### 2. When User Choice is Needed
- Multiple valid approaches exist
- Ambiguous requirements
- Performance vs. features tradeoffs

```
User: "Add caching to the API"

Agent:
1. Analyze code
2. handoff_to_user("I can add Redis caching (better performance) or in-memory caching (simpler). Which do you prefer?")
3. Implement chosen approach
```

#### 3. When Additional Information Required
- Missing configuration values
- Unclear specifications
- Need for external data

```
User: "Connect to the payment gateway"

Agent:
1. Find relevant code
2. handoff_to_user("I need the payment gateway API key. Please provide it:")
3. Use provided API key
```

## Chat Examples

Try these in your Copilot chat at `/app/assistant`:

### Example 1: Safe File Deletion
```
User: "Delete all temporary files in the copilot app"

Expected Flow:
Agent: "I found 12 temporary files. Type 'yes' to delete them."
You: "yes"
Agent: "Deleted 12 files successfully."
```

### Example 2: Feature Choice
```
User: "Add a search feature to the User list"

Expected Flow:
Agent: "I can implement: A) Basic text search, or B) Advanced search with filters. Which do you prefer?"
You: "B"
Agent: "Implementing advanced search with filters..."
```

### Example 3: Configuration Request
```
User: "Set up email notifications"

Expected Flow:
Agent: "I need your SMTP server address. Please provide it:"
You: "smtp.gmail.com"
Agent: "Configuring email with smtp.gmail.com..."
```

## Best Practices

### ✅ DO Use handoff_to_user When:

1. **Deleting or modifying files** (CRITICAL - ALWAYS)
   ```python
   handoff_to_user("About to delete X files. Confirm?", False)
   ```

2. **User has multiple valid options**
   ```python
   handoff_to_user("Choose A or B?", False)
   ```

3. **Need information you cannot determine**
   ```python
   handoff_to_user("What is the API endpoint?", False)
   ```

4. **Task complete, user should review**
   ```python
   handoff_to_user("Done! Please review.", True)
   ```

5. **Safety check before risky operations**
   ```python
   handoff_to_user("About to run migration. Confirm?", False)
   ```

### ❌ DON'T Use handoff_to_user When:

1. **Information is available in context**
   - Agent should use existing data
   - Don't ask for what you already know

2. **Simple, safe operations**
   - Reading files: No confirmation needed
   - Viewing code: No confirmation needed
   - Running tests: No confirmation needed

3. **Agent can make a reasonable decision**
   - Standard implementations
   - Best practices
   - Common patterns

4. **Interrupting flow unnecessarily**
   - Don't ask for every single step
   - Batch related operations

## Message Writing Guidelines

### Good Messages (Clear & Actionable)

✅ **Specific and actionable:**
```
"About to delete 5 files (list). Type 'yes' to confirm."
```

✅ **Provides context:**
```
"I found 2 approaches: A (fast, basic) or B (slow, advanced). Which?"
```

✅ **Clear instructions:**
```
"Enter the API key (will be stored securely):"
```

### Bad Messages (Vague or Confusing)

❌ **Too vague:**
```
"Do you want to continue?"  # Continue with what?
```

❌ **No clear action:**
```
"Some files were found."  # What should user do?
```

❌ **Technical jargon without context:**
```
"Confirm handoff?"  # Handoff to what?
```

## Safety Patterns

### Pattern 1: Destructive Action Confirmation

```python
# Find items to delete
items = find_items_to_delete()

# Show what will be deleted
message = f"About to delete {len(items)} items:\n"
for item in items[:10]:  # Show first 10
    message += f"- {item}\n"
if len(items) > 10:
    message += f"... and {len(items) - 10} more\n"
message += "\nType 'yes' to confirm deletion."

# Get confirmation
result = handoff_to_user(message, breakout_of_loop=False)

# Only proceed if confirmed
if result.lower() == 'yes':
    delete_items(items)
else:
    return "Deletion cancelled"
```

### Pattern 2: Multi-Step Confirmation

```python
# Step 1
result = handoff_to_user("Step 1: Backup database? (yes/no)", False)
if result.lower() == 'yes':
    backup_database()

# Step 2
result = handoff_to_user("Step 2: Run migration? (yes/no)", False)
if result.lower() == 'yes':
    run_migration()

# Step 3
handoff_to_user("All steps complete. Please verify.", True)
```

### Pattern 3: Choice with Default

```python
result = handoff_to_user(
    "Choose caching strategy:\nA) Redis (default)\nB) In-memory\nC) None\n\nPress Enter for default or type A/B/C:",
    breakout_of_loop=False
)

choice = result.strip().upper() or 'A'
if choice == 'A':
    setup_redis_cache()
elif choice == 'B':
    setup_memory_cache()
else:
    return "Caching disabled"
```

## Debugging

### Check if handoff_to_user is Available

```python
from strands_tools import handoff_to_user
print(handoff_to_user)
# Should show: <module 'strands_tools.handoff_to_user' ...>
```

### Test in File Agent

```python
from copilot.api.file_agent import create_file_agent

agent = create_file_agent()
print(agent._tools_status)
# Should show: "with advanced Strands tools + user handoff"
```

## Comparison: breakout_of_loop=False vs True

| Aspect | `False` (Pause) | `True` (Stop) |
|--------|----------------|---------------|
| Execution | Pauses, waits for input, continues | Stops completely |
| Use Case | Confirmations, questions | Task complete, review |
| Agent State | Maintains context | Loses context |
| User Control | Answers and continues | Takes full control |
| Example | "Confirm deletion?" | "Review changes manually" |

## Advanced Usage

### Conditional Handoff

```python
# Only handoff for large operations
if len(files_to_delete) > 10:
    result = handoff_to_user(
        f"This will delete {len(files_to_delete)} files. Confirm?",
        breakout_of_loop=False
    )
    if result.lower() != 'yes':
        return "Cancelled"

# Proceed with deletion
delete_files(files_to_delete)
```

### Timeout Pattern (Proposed)

```python
# Note: Actual timeout support depends on Strands implementation
result = handoff_to_user(
    "Auto-proceeding in 30 seconds. Type 'cancel' to stop.",
    breakout_of_loop=False
)
```

### Multi-Choice Selection

```python
result = handoff_to_user(
    "Select database:\n1) PostgreSQL\n2) MySQL\n3) SQLite\n\nEnter number:",
    breakout_of_loop=False
)

db_choice = {
    '1': 'postgresql',
    '2': 'mysql',
    '3': 'sqlite'
}.get(result.strip(), 'sqlite')  # Default to sqlite
```

## Integration with Other Tools

### With Editor Tool

```python
# View file
editor(command="view", path="file.py")

# Ask for approval
result = handoff_to_user(
    "I'll add error handling to this file. Proceed?",
    breakout_of_loop=False
)

if result.lower() == 'yes':
    # Edit file
    editor(command="str_replace", ...)
```

### With Python REPL

```python
# Test in REPL
python_repl(code="def test(): return 'ok'")

# Show results and ask
result = handoff_to_user(
    "Function works in REPL. Add to production file?",
    breakout_of_loop=False
)

if result.lower() == 'yes':
    # Add to file
    editor(command="str_replace", ...)
```

### With Bench Commands

```python
# Ask before restart
result = handoff_to_user(
    "Changes require server restart. Proceed?",
    breakout_of_loop=False
)

if result.lower() == 'yes':
    bench_command(command="restart")
```

## Error Handling

```python
try:
    result = handoff_to_user(
        "Enter configuration value:",
        breakout_of_loop=False
    )
    
    # Validate input
    if not result or not is_valid(result):
        return "Invalid input provided"
    
    # Use validated input
    process(result)
    
except Exception as e:
    return f"Handoff failed: {e}"
```

## Summary

**handoff_to_user** is a powerful tool for creating safe, interactive AI workflows:

✅ **Safety**: Confirm before destructive actions  
✅ **Flexibility**: Request user choices and input  
✅ **Interactivity**: Create human-in-the-loop workflows  
✅ **Control**: Let users review and approve decisions  
✅ **Transparency**: Show progress and get feedback  

**Key Takeaway:** ALWAYS use `handoff_to_user` before destructive operations like deleting files!

---

## Quick Reference

```python
# Pause for confirmation
handoff_to_user("Confirm action?", breakout_of_loop=False)

# Stop for review
handoff_to_user("Task done. Review.", breakout_of_loop=True)

# Request information
result = handoff_to_user("Enter value:", breakout_of_loop=False)

# User choice
result = handoff_to_user("Choose A or B?", breakout_of_loop=False)
```

---

*Version: 1.0.0*  
*Updated: November 25, 2025*  
*Status: Production Ready ✅*
