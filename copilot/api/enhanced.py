import frappe
from frappe import _
from frappe.utils import get_site_url
import json

@frappe.whitelist(allow_guest=True)
def get_enhanced_copilot_page():
    """
    Serve the enhanced copilot chat interface
    """
    try:
        # Get the enhanced HTML template
        template_path = frappe.get_app_path("copilot", "templates", "enhanced_copilot.html")
        
        with open(template_path, 'r', encoding='utf-8') as file:
            html_content = file.read()
        
        # Replace placeholders with actual values
        site_url = get_site_url()
        html_content = html_content.replace('/assets/', f'{site_url}/assets/')
        
        # Set proper headers
        frappe.local.response['type'] = 'page'
        frappe.local.response['page_name'] = 'enhanced-copilot'
        frappe.local.response.headers['Content-Type'] = 'text/html'
        
        return html_content
        
    except Exception as e:
        frappe.log_error(f"Error serving enhanced copilot page: {str(e)}")
        return f"""
        <html>
        <head><title>Enhanced Copilot - Error</title></head>
        <body>
            <div style="padding: 50px; text-align: center; font-family: Arial, sans-serif;">
                <h1>Enhanced Copilot</h1>
                <p style="color: red;">Error loading enhanced interface: {str(e)}</p>
                <p><a href="/app">Return to Desk</a></p>
            </div>
        </body>
        </html>
        """

@frappe.whitelist()
def get_enhanced_config():
    """
    Get enhanced copilot configuration
    """
    try:
        from copilot.config.enhanced_config import get_enhanced_config, get_command_shortcuts, get_smart_suggestions
        
        config = {
            "main_config": get_enhanced_config(),
            "commands": get_command_shortcuts(),
            "suggestions": get_smart_suggestions(),
            "user_preferences": get_user_preferences(),
            "system_info": get_system_info()
        }
        
        return {
            "success": True,
            "config": config
        }
        
    except Exception as e:
        frappe.log_error(f"Error getting enhanced config: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@frappe.whitelist()
def get_user_preferences():
    """
    Get user-specific preferences for enhanced copilot
    """
    try:
        user = frappe.session.user
        
        # Check if user preferences exist
        if frappe.db.exists("Copilot User Preferences", user):
            prefs = frappe.get_doc("Copilot User Preferences", user)
            return {
                "theme": prefs.get("theme", "light"),
                "voice_enabled": prefs.get("voice_enabled", False),
                "auto_suggest": prefs.get("auto_suggest", True),
                "response_style": prefs.get("response_style", "detailed"),
                "font_size": prefs.get("font_size", 14),
                "animations_enabled": prefs.get("animations_enabled", True)
            }
        else:
            # Return default preferences
            return {
                "theme": "light",
                "voice_enabled": False,
                "auto_suggest": True,
                "response_style": "detailed",
                "font_size": 14,
                "animations_enabled": True
            }
            
    except Exception as e:
        frappe.log_error(f"Error getting user preferences: {str(e)}")
        return {}

@frappe.whitelist()
def save_user_preferences(preferences):
    """
    Save user-specific preferences for enhanced copilot
    """
    try:
        user = frappe.session.user
        preferences = json.loads(preferences) if isinstance(preferences, str) else preferences
        
        # Create or update user preferences
        if frappe.db.exists("Copilot User Preferences", user):
            prefs = frappe.get_doc("Copilot User Preferences", user)
        else:
            prefs = frappe.new_doc("Copilot User Preferences")
            prefs.user = user
        
        # Update preferences
        prefs.theme = preferences.get("theme", "light")
        prefs.voice_enabled = preferences.get("voice_enabled", False)
        prefs.auto_suggest = preferences.get("auto_suggest", True)
        prefs.response_style = preferences.get("response_style", "detailed")
        prefs.font_size = preferences.get("font_size", 14)
        prefs.animations_enabled = preferences.get("animations_enabled", True)
        
        prefs.save()
        
        return {
            "success": True,
            "message": "Preferences saved successfully"
        }
        
    except Exception as e:
        frappe.log_error(f"Error saving user preferences: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@frappe.whitelist()
def get_system_info():
    """
    Get system information for enhanced copilot
    """
    try:
        # Get basic system info
        info = {
            "frappe_version": frappe.__version__,
            "site_name": frappe.local.site,
            "user": frappe.session.user,
            "user_full_name": frappe.get_value("User", frappe.session.user, "full_name"),
            "current_time": frappe.utils.now(),
            "timezone": frappe.utils.get_system_timezone(),
            "apps": []
        }
        
        # Get installed apps
        for app in frappe.get_installed_apps():
            app_info = {
                "name": app,
                "version": frappe.get_attr(f"{app}.__version__") if frappe.get_attr(f"{app}.__version__") else "Unknown"
            }
            info["apps"].append(app_info)
        
        # Get database info
        info["database"] = {
            "type": frappe.conf.db_type or "mariadb",
            "name": frappe.conf.db_name
        }
        
        # Get AI provider status
        info["ai_providers"] = get_ai_provider_status()
        
        return info
        
    except Exception as e:
        frappe.log_error(f"Error getting system info: {str(e)}")
        return {}

def get_ai_provider_status():
    """
    Check the status of AI providers
    """
    try:
        providers = {}
        
        # Check OpenAI
        openai_config = frappe.get_single("Copilot Settings").get("openai_api_key")
        providers["openai"] = {
            "configured": bool(openai_config),
            "status": "active" if openai_config else "not_configured"
        }
        
        # Check Claude AI
        claude_config = frappe.get_single("Copilot Settings").get("claude_api_key")
        providers["claude"] = {
            "configured": bool(claude_config),
            "status": "active" if claude_config else "not_configured"
        }
        
        return providers
        
    except Exception as e:
        frappe.log_error(f"Error checking AI provider status: {str(e)}")
        return {}

@frappe.whitelist()
def get_workspace_stats():
    """
    Get workspace statistics for enhanced copilot
    """
    try:
        stats = {}
        
        # Count DocTypes
        stats["doctypes"] = len(frappe.get_all("DocType", filters={"custom": 1}))
        
        # Count Tables
        stats["tables"] = len(frappe.db.get_tables())
        
        # Count Apps
        stats["apps"] = len(frappe.get_installed_apps())
        
        # Recent activity (last 24 hours)
        from frappe.utils import add_days, now
        yesterday = add_days(now(), -1)
        
        stats["recent_activity"] = {
            "documents_created": len(frappe.get_all("Activity Log", 
                filters={
                    "creation": [">", yesterday],
                    "status": "Success"
                })),
            "users_active": len(frappe.get_all("User", 
                filters={
                    "last_active": [">", yesterday]
                }))
        }
        
        return {
            "success": True,
            "stats": stats
        }
        
    except Exception as e:
        frappe.log_error(f"Error getting workspace stats: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@frappe.whitelist()
def get_file_explorer_data(path=None):
    """
    Get file explorer data for enhanced copilot
    """
    try:
        import os
        from frappe.utils import get_bench_path
        
        if not path:
            # Start with bench path
            base_path = get_bench_path()
            path = os.path.join(base_path, "apps")
        
        files = []
        folders = []
        
        if os.path.exists(path) and os.path.isdir(path):
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                
                if os.path.isdir(item_path):
                    folders.append({
                        "name": item,
                        "type": "folder",
                        "path": item_path
                    })
                else:
                    # Get file extension and size
                    _, ext = os.path.splitext(item)
                    size = os.path.getsize(item_path)
                    
                    files.append({
                        "name": item,
                        "type": "file",
                        "extension": ext,
                        "size": size,
                        "path": item_path
                    })
        
        return {
            "success": True,
            "current_path": path,
            "folders": folders,
            "files": files
        }
        
    except Exception as e:
        frappe.log_error(f"Error getting file explorer data: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@frappe.whitelist()
def analyze_code_file(file_path):
    """
    Analyze a code file for enhanced copilot
    """
    try:
        import os
        
        if not os.path.exists(file_path):
            return {
                "success": False,
                "error": "File not found"
            }
        
        # Read file content
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Get file stats
        stats = os.stat(file_path)
        
        # Basic analysis
        analysis = {
            "size": stats.st_size,
            "lines": len(content.split('\n')),
            "characters": len(content),
            "modified": stats.st_mtime
        }
        
        # Language-specific analysis
        _, ext = os.path.splitext(file_path)
        
        if ext == '.py':
            analysis.update(analyze_python_file(content))
        elif ext in ['.js', '.jsx', '.ts', '.tsx']:
            analysis.update(analyze_javascript_file(content))
        
        return {
            "success": True,
            "file_path": file_path,
            "content": content[:5000],  # Limit content to first 5000 chars
            "analysis": analysis
        }
        
    except Exception as e:
        frappe.log_error(f"Error analyzing code file: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def analyze_python_file(content):
    """
    Analyze Python file content
    """
    try:
        import ast
        
        analysis = {
            "language": "Python",
            "functions": [],
            "classes": [],
            "imports": []
        }
        
        # Parse AST
        tree = ast.parse(content)
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                analysis["functions"].append({
                    "name": node.name,
                    "line": node.lineno,
                    "args": len(node.args.args)
                })
            elif isinstance(node, ast.ClassDef):
                analysis["classes"].append({
                    "name": node.name,
                    "line": node.lineno
                })
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    analysis["imports"].append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    analysis["imports"].append(node.module)
        
        return analysis
        
    except Exception as e:
        return {
            "language": "Python",
            "error": f"Parse error: {str(e)}"
        }

def analyze_javascript_file(content):
    """
    Analyze JavaScript file content
    """
    try:
        import re
        
        analysis = {
            "language": "JavaScript",
            "functions": [],
            "variables": [],
            "imports": []
        }
        
        # Simple regex-based analysis
        function_pattern = r'function\s+(\w+)\s*\('
        const_pattern = r'const\s+(\w+)\s*='
        import_pattern = r'import.*from\s+[\'"]([^\'"]+)[\'"]'
        
        analysis["functions"] = re.findall(function_pattern, content)
        analysis["variables"] = re.findall(const_pattern, content)
        analysis["imports"] = re.findall(import_pattern, content)
        
        return analysis
        
    except Exception as e:
        return {
            "language": "JavaScript",
            "error": f"Parse error: {str(e)}"
        }

@frappe.whitelist()
def export_chat_sessions(session_names=None):
    """
    Export chat sessions for enhanced copilot
    """
    try:
        if session_names:
            session_names = json.loads(session_names) if isinstance(session_names, str) else session_names
        
        # Get chat sessions
        filters = {"user": frappe.session.user}
        if session_names:
            filters["name"] = ["in", session_names]
        
        sessions = frappe.get_all("Copilot Chat Session", 
            filters=filters,
            fields=["name", "title", "creation", "modified"]
        )
        
        # Get messages for each session
        export_data = []
        for session in sessions:
            messages = frappe.get_all("Copilot Chat Message",
                filters={"session": session.name},
                fields=["role", "content", "creation"],
                order_by="creation"
            )
            
            export_data.append({
                "session": session,
                "messages": messages
            })
        
        return {
            "success": True,
            "data": export_data,
            "export_time": frappe.utils.now(),
            "user": frappe.session.user
        }
        
    except Exception as e:
        frappe.log_error(f"Error exporting chat sessions: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }
