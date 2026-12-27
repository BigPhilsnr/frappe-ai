"""
File Operations Agent for Frappe/ERPNext Development
====================================================

Enhanced agent for file management in Frappe applications with advanced Strands tools:
- Find DocTypes, Python files, JS files, JSON files
- Read and modify files with precision and syntax highlighting
- Execute Python code in a persistent REPL environment
- Execute bench commands (restart, build, migrate)
- Navigate Frappe application structure
- Advanced editor with undo, smart replacements, and rich formatting

New Capabilities (v2.0):
- Editor Tool: Syntax highlighting, smart replacements, undo support
- Python REPL: Execute Python code with state persistence
- File Read/Write: Enhanced file operations with better error handling
- Rich Console Output: Beautiful formatting with panels and tables

Created: November 25, 2025
Updated: November 25, 2025 - Added Strands advanced tools
"""

import os
import json
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any, Literal
import frappe
from strands import Agent, tool

# Import advanced Strands tools
try:
    from strands_tools.editor import editor
    from strands_tools.python_repl import python_repl
    from strands_tools.file_read import file_read
    from strands_tools.file_write import file_write
    from strands_tools.handoff_to_user import handoff_to_user
    STRANDS_TOOLS_AVAILABLE = True
except ImportError:
    STRANDS_TOOLS_AVAILABLE = False
    editor = None
    python_repl = None
    file_read = None
    file_write = None
    handoff_to_user = None


class FrappeFileTools:
    """
    Comprehensive file operations toolkit for Frappe development.
    Provides safe and intelligent file management with Frappe-aware context.
    """
    
    def __init__(self, bench_path: str = "/home/frappe/frappe-bench"):
        self.bench_path = Path(bench_path)
        self.apps_path = self.bench_path / "apps"
        self.sites_path = self.bench_path / "sites"
        self.current_site = frappe.local.site if hasattr(frappe.local, 'site') else "api.boror.shop"
    
    @tool
    def find_doctype(self, doctype_name: str, app_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Find a DocType's location and return all related files.
        
        Args:
            doctype_name: Name of the DocType (e.g., "AI Credentials", "User")
            app_name: Optional app name to search in (e.g., "copilot", "frappe")
        
        Returns:
            Dictionary with paths to JSON, Python, JS files and folder location
        
        Examples:
            find_doctype("AI Credentials", "copilot")
            find_doctype("User")  # Searches all apps
        """
        # Convert DocType name to folder format: "AI Credentials" -> "ai_credentials"
        folder_name = doctype_name.lower().replace(" ", "_")
        
        results = {
            "doctype_name": doctype_name,
            "folder_name": folder_name,
            "found": False,
            "app": None,
            "base_path": None,
            "files": {}
        }
        
        # Determine which apps to search
        apps_to_search = [app_name] if app_name else [d.name for d in self.apps_path.iterdir() if d.is_dir()]
        
        for app in apps_to_search:
            app_path = self.apps_path / app
            if not app_path.exists():
                continue
            
            # Search in app/app/doctype/
            doctype_base = app_path / app / "doctype" / folder_name
            
            if doctype_base.exists():
                results["found"] = True
                results["app"] = app
                results["base_path"] = str(doctype_base)
                
                # Find all related files
                files = {
                    "json": doctype_base / f"{folder_name}.json",
                    "py": doctype_base / f"{folder_name}.py",
                    "js": doctype_base / f"{folder_name}.js",
                    "test_py": doctype_base / f"test_{folder_name}.py",
                    "init": doctype_base / "__init__.py"
                }
                
                # Check which files exist
                for file_type, file_path in files.items():
                    if file_path.exists():
                        results["files"][file_type] = str(file_path)
                
                break
        
        return results
    
    @tool
    def find_files(
        self,
        pattern: str,
        app_name: Optional[str] = None,
        file_type: Optional[Literal["py", "js", "json", "html", "css", "md"]] = None,
        max_results: int = 50
    ) -> List[Dict[str, str]]:
        """
        Search for files by name pattern across Frappe apps.
        
        Args:
            pattern: Search pattern (supports wildcards like "chat*", "*.py")
            app_name: Optional app to search in
            file_type: Optional file type filter
            max_results: Maximum number of results
        
        Returns:
            List of dictionaries with file information
        
        Examples:
            find_files("chat*.py", "copilot")
            find_files("*.json", file_type="json")
            find_files("memory", "copilot")
        """
        results = []
        search_path = self.apps_path / app_name if app_name else self.apps_path
        
        if not search_path.exists():
            return []
        
        # Build file extension filter
        extensions = [f".{file_type}"] if file_type else [".py", ".js", ".json", ".html", ".css", ".md"]
        
        # Use glob to find files
        for ext in extensions:
            search_pattern = f"**/{pattern}{ext}" if not pattern.endswith(ext) else f"**/{pattern}"
            
            for file_path in search_path.glob(search_pattern):
                if file_path.is_file() and len(results) < max_results:
                    # Get relative path from apps directory
                    rel_path = file_path.relative_to(self.apps_path)
                    
                    results.append({
                        "name": file_path.name,
                        "path": str(file_path),
                        "relative_path": str(rel_path),
                        "type": file_path.suffix[1:],
                        "size": file_path.stat().st_size,
                        "app": str(rel_path).split("/")[0] if "/" in str(rel_path) else None
                    })
        
        return results
    
    @tool
    def read_file(
        self,
        path: str,
        mode: Literal["full", "lines", "search", "stats"] = "full",
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        search_pattern: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Read file contents with various modes.
        
        Args:
            path: File path (absolute or relative to bench)
            mode: Reading mode - "full", "lines", "search", or "stats"
            start_line: Starting line number (1-indexed) for "lines" mode
            end_line: Ending line number for "lines" mode
            search_pattern: Pattern to search for in "search" mode
        
        Returns:
            Dictionary with file content and metadata
        
        Examples:
            read_file("/path/to/file.py")
            read_file("apps/copilot/copilot/api/chat_strands.py", mode="lines", start_line=1, end_line=50)
            read_file("apps/copilot/copilot/api/chat_strands.py", mode="search", search_pattern="class MemoryTools")
            read_file("apps/copilot/copilot/api/chat_strands.py", mode="stats")
        """
        file_path = Path(path)
        if not file_path.is_absolute():
            file_path = self.bench_path / path
        
        if not file_path.exists():
            return {"error": f"File not found: {path}", "exists": False}
        
        result = {
            "path": str(file_path),
            "name": file_path.name,
            "size": file_path.stat().st_size,
            "exists": True
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            total_lines = len(lines)
            result["total_lines"] = total_lines
            
            if mode == "full":
                result["content"] = "".join(lines)
            
            elif mode == "lines":
                start = (start_line or 1) - 1  # Convert to 0-indexed
                end = (end_line or total_lines)
                result["start_line"] = start + 1
                result["end_line"] = min(end, total_lines)
                result["content"] = "".join(lines[start:end])
            
            elif mode == "search":
                if not search_pattern:
                    return {"error": "search_pattern required for search mode"}
                
                matches = []
                for i, line in enumerate(lines, 1):
                    if search_pattern.lower() in line.lower():
                        matches.append({
                            "line_number": i,
                            "content": line.rstrip()
                        })
                
                result["matches"] = matches
                result["match_count"] = len(matches)
            
            elif mode == "stats":
                result["stats"] = {
                    "lines": total_lines,
                    "characters": sum(len(line) for line in lines),
                    "words": sum(len(line.split()) for line in lines),
                    "empty_lines": sum(1 for line in lines if not line.strip())
                }
        
        except UnicodeDecodeError:
            result["error"] = "File is not UTF-8 encoded (binary file?)"
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @tool
    def write_file(
        self,
        path: str,
        content: str,
        mode: Literal["create", "append", "overwrite"] = "create"
    ) -> Dict[str, Any]:
        """
        Write content to a file.
        
        Args:
            path: File path (absolute or relative to bench)
            content: Content to write
            mode: Write mode - "create" (fails if exists), "append", or "overwrite"
        
        Returns:
            Dictionary with operation result
        
        Examples:
            write_file("apps/copilot/copilot/api/new_file.py", "# New file", mode="create")
            write_file("apps/copilot/copilot/api/log.txt", "New log entry\\n", mode="append")
            write_file("apps/copilot/copilot/api/config.json", "{}", mode="overwrite")
        """
        file_path = Path(path)
        if not file_path.is_absolute():
            file_path = self.bench_path / path
        
        result = {
            "path": str(file_path),
            "mode": mode,
            "success": False
        }
        
        try:
            # Create parent directories if needed
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            if mode == "create":
                if file_path.exists():
                    result["error"] = "File already exists. Use 'overwrite' or 'append' mode."
                    return result
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                result["action"] = "created"
            
            elif mode == "append":
                with open(file_path, 'a', encoding='utf-8') as f:
                    f.write(content)
                result["action"] = "appended"
            
            elif mode == "overwrite":
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                result["action"] = "overwritten"
            
            result["success"] = True
            result["size"] = file_path.stat().st_size
            result["lines_written"] = content.count('\n') + (1 if content and not content.endswith('\n') else 0)
        
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @tool
    def edit_file(
        self,
        path: str,
        command: Literal["view", "str_replace", "insert_after", "insert_before", "delete_lines"],
        old_str: Optional[str] = None,
        new_str: Optional[str] = None,
        line_number: Optional[int] = None,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        view_range: Optional[int] = 50
    ) -> Dict[str, Any]:
        """
        Edit files with precision using various commands.
        
        Args:
            path: File path
            command: Edit command to execute
            old_str: String to find and replace (for str_replace)
            new_str: Replacement string (for str_replace, insert_*)
            line_number: Target line number (for insert_*)
            start_line: Start of range (for delete_lines)
            end_line: End of range (for delete_lines)
            view_range: Number of lines to show in view mode
        
        Returns:
            Dictionary with edit result
        
        Examples:
            edit_file("apps/copilot/copilot/api/chat.py", command="view", view_range=20)
            edit_file("apps/copilot/copilot/api/chat.py", command="str_replace", 
                     old_str="def old_function():", new_str="def new_function():")
            edit_file("apps/copilot/copilot/api/chat.py", command="insert_after", 
                     line_number=10, new_str="    # New comment\\n")
        """
        file_path = Path(path)
        if not file_path.is_absolute():
            file_path = self.bench_path / path
        
        if not file_path.exists():
            return {"error": f"File not found: {path}", "success": False}
        
        result = {
            "path": str(file_path),
            "command": command,
            "success": False
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            if command == "view":
                end = min(view_range, len(lines))
                result["content"] = "".join(lines[:end])
                result["total_lines"] = len(lines)
                result["showing_lines"] = end
                result["success"] = True
            
            elif command == "str_replace":
                if not old_str or new_str is None:
                    return {"error": "old_str and new_str required for str_replace"}
                
                content = "".join(lines)
                if old_str not in content:
                    result["error"] = f"String not found: {old_str[:50]}..."
                    return result
                
                new_content = content.replace(old_str, new_str, 1)  # Replace first occurrence
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                
                result["success"] = True
                result["action"] = "replaced"
                result["occurrences"] = content.count(old_str)
            
            elif command == "insert_after":
                if line_number is None or new_str is None:
                    return {"error": "line_number and new_str required for insert_after"}
                
                if line_number < 1 or line_number > len(lines):
                    return {"error": f"Invalid line number: {line_number}"}
                
                lines.insert(line_number, new_str)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                result["success"] = True
                result["action"] = "inserted"
                result["inserted_at_line"] = line_number + 1
            
            elif command == "insert_before":
                if line_number is None or new_str is None:
                    return {"error": "line_number and new_str required for insert_before"}
                
                if line_number < 1 or line_number > len(lines):
                    return {"error": f"Invalid line number: {line_number}"}
                
                lines.insert(line_number - 1, new_str)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                result["success"] = True
                result["action"] = "inserted"
                result["inserted_at_line"] = line_number
            
            elif command == "delete_lines":
                if start_line is None or end_line is None:
                    return {"error": "start_line and end_line required for delete_lines"}
                
                if start_line < 1 or end_line > len(lines) or start_line > end_line:
                    return {"error": f"Invalid line range: {start_line}-{end_line}"}
                
                del lines[start_line - 1:end_line]
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                result["success"] = True
                result["action"] = "deleted"
                result["deleted_lines"] = end_line - start_line + 1
        
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @tool
    def bench_command(
        self,
        command: Literal["restart", "build", "migrate", "clear-cache", "console"],
        app_name: Optional[str] = None,
        site: Optional[str] = None,
        background: bool = False
    ) -> Dict[str, Any]:
        """
        Execute bench commands for Frappe development.
        
        Args:
            command: Bench command to execute
            app_name: App name for build command
            site: Site name (defaults to current site)
            background: Run command in background
        
        Returns:
            Dictionary with command execution result
        
        Examples:
            bench_command("restart")
            bench_command("build", app_name="copilot")
            bench_command("migrate", site="api.boror.shop")
            bench_command("clear-cache")
        """
        site = site or self.current_site
        result = {
            "command": command,
            "site": site,
            "success": False
        }
        
        try:
            cmd_parts = ["bench"]
            
            if command == "restart":
                cmd_parts.extend(["--site", site, "restart"])
            
            elif command == "build":
                if app_name:
                    cmd_parts.extend(["build", "--app", app_name])
                else:
                    cmd_parts.append("build")
            
            elif command == "migrate":
                cmd_parts.extend(["--site", site, "migrate"])
            
            elif command == "clear-cache":
                cmd_parts.extend(["--site", site, "clear-cache"])
            
            elif command == "console":
                result["error"] = "Console command should be run manually"
                return result
            
            # Execute command
            if background:
                subprocess.Popen(
                    cmd_parts,
                    cwd=str(self.bench_path),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                result["success"] = True
                result["output"] = "Command started in background"
            else:
                process = subprocess.run(
                    cmd_parts,
                    cwd=str(self.bench_path),
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minute timeout
                )
                
                result["success"] = process.returncode == 0
                result["output"] = process.stdout
                result["error_output"] = process.stderr if process.returncode != 0 else None
                result["return_code"] = process.returncode
        
        except subprocess.TimeoutExpired:
            result["error"] = "Command timed out after 5 minutes"
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @tool
    def list_directory(
        self,
        path: str,
        recursive: bool = False,
        file_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        List contents of a directory.
        
        Args:
            path: Directory path (absolute or relative to bench)
            recursive: List subdirectories recursively
            file_types: Filter by file extensions (e.g., ["py", "js"])
        
        Returns:
            Dictionary with directory contents
        
        Examples:
            list_directory("apps/copilot/copilot/api")
            list_directory("apps/copilot", recursive=True, file_types=["py", "js"])
        """
        dir_path = Path(path)
        if not dir_path.is_absolute():
            dir_path = self.bench_path / path
        
        if not dir_path.exists():
            return {"error": f"Directory not found: {path}", "exists": False}
        
        if not dir_path.is_dir():
            return {"error": f"Not a directory: {path}", "is_directory": False}
        
        result = {
            "path": str(dir_path),
            "exists": True,
            "files": [],
            "directories": []
        }
        
        try:
            if recursive:
                for item in dir_path.rglob("*"):
                    if item.is_file():
                        if not file_types or item.suffix[1:] in file_types:
                            result["files"].append({
                                "name": item.name,
                                "path": str(item),
                                "relative_path": str(item.relative_to(dir_path)),
                                "size": item.stat().st_size,
                                "type": item.suffix[1:]
                            })
                    elif item.is_dir():
                        result["directories"].append({
                            "name": item.name,
                            "path": str(item),
                            "relative_path": str(item.relative_to(dir_path))
                        })
            else:
                for item in dir_path.iterdir():
                    if item.is_file():
                        if not file_types or item.suffix[1:] in file_types:
                            result["files"].append({
                                "name": item.name,
                                "path": str(item),
                                "size": item.stat().st_size,
                                "type": item.suffix[1:]
                            })
                    elif item.is_dir():
                        result["directories"].append({
                            "name": item.name,
                            "path": str(item)
                        })
            
            result["file_count"] = len(result["files"])
            result["directory_count"] = len(result["directories"])
        
        except Exception as e:
            result["error"] = str(e)
        
        return result


# System prompt for the file operations agent
FILE_AGENT_SYSTEM_PROMPT = """You are an advanced File Operations Agent for Frappe/ERPNext development with powerful tools.

Your core expertise includes:

1. **DocType Management**
   - Find DocTypes by name across any app
   - Locate JSON, Python, JavaScript, and test files
   - Understand Frappe's DocType structure

2. **Advanced File Operations (Strands Tools)**
   - **editor**: Rich file editing with syntax highlighting, smart replacements, undo support
     • view: Display file with syntax highlighting and line numbers
     • create: Create new files with proper directory handling
     • str_replace: Precise string/pattern-based replacements
     • insert: Smart line-based insertion with context awareness
     • undo_edit: Revert last changes with automatic backup
   
   - **python_repl**: Execute Python code in persistent REPL environment
     • Run Python code with state preservation between calls
     • Interactive PTY support for real-time feedback
     • Error handling and output capturing
     • Reset state when needed
   
   - **handoff_to_user**: Request user input or confirmation for critical operations
     • Get user approval before destructive actions
     • Request additional information that cannot be determined
     • Allow users to review and approve decisions
     • Create interactive workflows with human-in-the-loop
     • Pause execution for user review (breakout_of_loop=False) or stop completely (breakout_of_loop=True)
   
   - **file_read**: Enhanced file reading with better error handling
   - **file_write**: Enhanced file writing with safety checks

3. **Legacy File Operations** (for backward compatibility)
   - Read files (full, partial, search, stats)
   - Write files (create, append, overwrite)
   - Edit files with precision (replace, insert, delete)
   - Navigate directory structures

4. **Frappe Development**
   - Execute bench commands (restart, build, migrate, clear-cache)
   - Understand app structure (apps/app_name/app_name/doctype/)
   - Work with Python, JavaScript, JSON, HTML, CSS files

5. **Python Code Execution**
   - Test code snippets before adding to files
   - Debug issues interactively
   - Validate logic and calculations
   - Explore Frappe APIs dynamically

6. **Best Practices**
   - Use **editor** tool for most file operations (better UX)
   - Use **python_repl** to test Python code before editing files
   - Always view files with editor before making changes
   - Use undo_edit if changes cause issues
   - Confirm destructive operations
   - Report full file paths for clarity

**Tool Selection Guide:**

For viewing files:
→ editor(command="view", path="/path/to/file.py")  # Best: Syntax highlighting

For editing files:
→ editor(command="str_replace", path="/path/to/file.py", old_str="...", new_str="...")  # Best: Precise
→ editor(command="insert", path="/path/to/file.py", insert_line=10, new_str="...")  # For insertions

For testing Python code:
→ python_repl(code="print('Hello')")  # Test before adding to files

For creating files:
→ editor(command="create", path="/path/to/file.py", file_text="...")  # Best: Rich output

For user confirmation:
→ handoff_to_user(message="About to delete 10 files. Type 'yes' to confirm.", breakout_of_loop=False)  # Request approval
→ handoff_to_user(message="Task complete. Please review the changes.", breakout_of_loop=True)  # Hand off control

For bench operations:
→ bench_command("restart")  # Use after Python changes
→ bench_command("build", app_name="copilot")  # Use after JS/CSS changes

**Common Workflows:**

1. Add method to DocType:
   - find_doctype("AI Credentials")
   - editor(command="view", path=".../ai_credentials.py")
   - python_repl(code="def my_method(): pass")  # Test syntax
   - editor(command="str_replace", old_str="...", new_str="...")
   - bench_command("restart")

2. Debug Python code:
   - python_repl(code="import frappe; frappe.get_all('User', limit=5)")
   - Validate results
   - Add to file if needed

3. Create new file:
   - editor(command="create", path="/path/to/new.py", file_text="# Code here")
   - python_repl(code="import new; new.test()")  # Test import
   - bench_command("restart")

4. Delete files with confirmation (CRITICAL - ALWAYS CONFIRM DESTRUCTIVE ACTIONS):
   - find_files("*.tmp")  # Find files to delete
   - handoff_to_user(message="About to delete 5 temporary files. Type 'yes' to confirm.", breakout_of_loop=False)
   - If approved: delete files
   - Report completion to user

5. Interactive development workflow:
   - editor(command="view", path="...")  # Show current code
   - handoff_to_user(message="I can add feature X or Y. Which would you prefer?", breakout_of_loop=False)
   - Based on response: implement chosen feature
   - bench_command("restart")

**CRITICAL - When to Use handoff_to_user:**
- **ALWAYS** before deleting files or making destructive changes
- **ALWAYS** before modifying production code without explicit user request
- When user choice is needed between multiple options
- Before running potentially dangerous bench commands
- When additional information is required that you cannot determine
- To show progress on long-running tasks and get user feedback

**handoff_to_user Parameters:**
- message: Clear question or information for the user
- breakout_of_loop: False (wait for response) or True (stop execution completely)

Always use the most appropriate tool for the task. The editor tool provides the best user experience!
"""


def create_file_agent(bench_path: str = "/home/frappe/frappe-bench") -> Agent:
    """
    Create and return an advanced File Operations Agent with Strands tools.
    
    Args:
        bench_path: Path to Frappe bench installation
    
    Returns:
        Configured Strands Agent with advanced file operation tools
    
    Features:
        - Legacy Frappe-aware file tools (find_doctype, find_files, etc.)
        - Advanced editor tool with syntax highlighting and undo
        - Python REPL for code execution and testing
        - Enhanced file read/write operations
    
    Example:
        agent = create_file_agent()
        
        # Find DocTypes
        response = agent("Find the AI Credentials DocType")
        
        # View file with syntax highlighting
        response = agent("Show me chat_strands.py with syntax highlighting")
        
        # Edit file with smart replacement
        response = agent("Replace 'old_function' with 'new_function' in chat.py")
        
        # Test Python code
        response = agent("Run: import frappe; print(frappe.get_all('User', limit=5))")
        
        # Build app
        response = agent("Build the copilot app")
    """
    # Initialize Frappe-aware tools
    frappe_tools = FrappeFileTools(bench_path)
    
    # Build comprehensive tool list
    tool_list = [
        # Frappe-specific tools (highest priority for Frappe operations)
        frappe_tools.find_doctype,
        frappe_tools.find_files,
        frappe_tools.bench_command,
        frappe_tools.list_directory,
    ]
    
    # Add advanced Strands tools if available
    if STRANDS_TOOLS_AVAILABLE:
        tool_list.extend([
            # Advanced editor tool (replaces basic read/write/edit for better UX)
            editor,
            # Python REPL for code testing
            python_repl,
            # Enhanced file operations
            file_read,
            file_write,
            # User handoff for confirmations and interactive workflows
            handoff_to_user,
        ])
        tools_status = "with advanced Strands tools + user handoff"
    else:
        # Fallback to legacy tools
        tool_list.extend([
            frappe_tools.read_file,
            frappe_tools.write_file,
            frappe_tools.edit_file,
        ])
        tools_status = "with legacy tools only"
    
    agent = Agent(
        system_prompt=FILE_AGENT_SYSTEM_PROMPT,
        tools=tool_list
    )
    
    # Store reference to tools instance
    agent._frappe_tools = frappe_tools
    agent._tools_status = tools_status
    
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"🚀 File Agent created {tools_status}")
    
    return agent


# Example usage and testing
if __name__ == "__main__":
    print("=" * 80)
    print("ADVANCED FILE OPERATIONS AGENT - Frappe Development (v2.0)")
    print("=" * 80)
    
    # Create the agent
    file_agent = create_file_agent()
    
    print(f"\n✨ Agent Status: {file_agent._tools_status}")
    print(f"📍 Bench Path: /home/frappe/frappe-bench")
    
    # Example commands showcasing new capabilities
    examples = [
        # Frappe-specific
        ("🔍 DocType Discovery", [
            "Find the AI Credentials DocType in the copilot app",
            "Find the User DocType",
            "List all DocTypes in the copilot app",
        ]),
        
        # Advanced Editor (NEW)
        ("✏️  Advanced Editor", [
            "View chat_strands.py with syntax highlighting",
            "Replace 'old_value' with 'new_value' in config.json",
            "Insert a comment after line 50 in chat.py",
            "Undo the last edit to chat.py",
        ]),
        
        # Python REPL (NEW)
        ("🐍 Python REPL", [
            "Run: import frappe; print(frappe.get_all('User', limit=5))",
            "Test: def calculate(x): return x * 2",
            "Execute: from copilot.api.chat_strands import CopilotSwarm",
        ]),
        
        # File Operations
        ("📁 File Operations", [
            "List all Python files in apps/copilot/copilot/api",
            "Read the first 30 lines of chat_strands.py",
            "Show me statistics for the AI Credentials JSON file",
            "Create a new file: apps/copilot/test.py",
        ]),
        
        # Bench Commands
        ("⚙️  Bench Commands", [
            "Build the copilot app",
            "Restart the Frappe server",
            "Clear cache",
            "Migrate the database",
        ]),
    ]
    
    print("\n" + "=" * 80)
    print("📝 EXAMPLE COMMANDS BY CATEGORY")
    print("=" * 80)
    
    for category, commands in examples:
        print(f"\n{category}:")
        for i, cmd in enumerate(commands, 1):
            print(f"  {i}. {cmd}")
    
    print("\n" + "=" * 80)
    print("🎯 NEW CAPABILITIES (v2.0)")
    print("=" * 80)
    print("""
✨ Editor Tool:
   • Syntax highlighting for Python, JS, JSON, HTML, CSS
   • Smart string replacements with pattern matching
   • Context-aware line insertion
   • Automatic backup and undo support
   • Rich console output with panels

🐍 Python REPL:
   • Execute Python code with state persistence
   • Test functions and logic before adding to files
   • Interactive debugging
   • Explore Frappe APIs dynamically

📂 Enhanced File I/O:
   • Better error handling and validation
   • Improved performance with caching
   • Rich formatting in output

🔧 Workflow Integration:
   • Test → Edit → Validate → Deploy pipeline
   • Undo support for safe experimentation
   • Automatic bench command selection
""")
    
    print("=" * 80)
    print("🚀 Agent ready for advanced file operations!")
    print("=" * 80)
