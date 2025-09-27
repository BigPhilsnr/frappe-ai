# Enhanced Copilot Configuration
# This file contains configuration for the modern AI assistant interface

ENHANCED_COPILOT_CONFIG = {
    "version": "2.0.0",
    "name": "Enhanced AI Assistant",
    "description": "Modern AI-powered assistant with advanced features",
    
    # UI Configuration
    "ui": {
        "theme": "modern",
        "glassmorphism": True,
        "animations": True,
        "responsive": True,
        "dark_mode": True,
        "accessibility": True
    },
    
    # Features Configuration
    "features": {
        "voice_input": True,
        "voice_output": True,
        "code_highlighting": True,
        "file_upload": True,
        "context_awareness": True,
        "smart_suggestions": True,
        "session_management": True,
        "export_import": True,
        "keyboard_shortcuts": True,
        "real_time_typing": True,
        "message_reactions": True,
        "search_history": True
    },
    
    # AI Provider Settings
    "ai_providers": {
        "openai": {
            "enabled": True,
            "model": "gpt-4o",
            "max_tokens": 4000,
            "temperature": 0.7,
            "stream": True
        },
        "claude": {
            "enabled": True,
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 4000,
            "temperature": 0.7,
            "stream": False
        }
    },
    
    # Performance Settings
    "performance": {
        "message_limit": 100,
        "session_limit": 50,
        "auto_save": True,
        "lazy_loading": True,
        "debounce_ms": 300,
        "cache_enabled": True
    },
    
    # Security Settings
    "security": {
        "input_sanitization": True,
        "xss_protection": True,
        "rate_limiting": True,
        "session_encryption": True
    },
    
    # Styling Configuration
    "styling": {
        "primary_color": "#4f46e5",
        "secondary_color": "#7c3aed",
        "success_color": "#10b981",
        "error_color": "#ef4444",
        "warning_color": "#f59e0b",
        "glassmorphism_opacity": 0.9,
        "blur_intensity": "20px",
        "border_radius": "12px",
        "shadow_intensity": "0 8px 25px rgba(0, 0, 0, 0.15)"
    },
    
    # Animation Settings
    "animations": {
        "message_slide_duration": "0.3s",
        "panel_transition": "0.4s",
        "loading_animation": "2s",
        "typing_indicator": "1.5s",
        "smooth_scrolling": True
    },
    
    # Accessibility Configuration
    "accessibility": {
        "screen_reader_support": True,
        "keyboard_navigation": True,
        "high_contrast_mode": True,
        "reduced_motion_support": True,
        "focus_indicators": True,
        "aria_labels": True
    },
    
    # Analytics Configuration
    "analytics": {
        "enabled": True,
        "track_usage": True,
        "performance_monitoring": True,
        "error_tracking": True,
        "user_preferences": True
    }
}

# Command Shortcuts Configuration
COMMAND_SHORTCUTS = {
    "create": {
        "aliases": ["new", "make", "generate"],
        "description": "Create new DocTypes, records, or code",
        "icon": "plus-circle",
        "category": "creation"
    },
    "analyze": {
        "aliases": ["check", "review", "examine"],
        "description": "Analyze database, code, or system performance",
        "icon": "chart-line",
        "category": "analysis"
    },
    "help": {
        "aliases": ["?", "assist", "guide"],
        "description": "Get help with Frappe, Python, or general questions",
        "icon": "question-circle",
        "category": "assistance"
    },
    "code": {
        "aliases": ["script", "python", "js"],
        "description": "Generate, debug, or explain code",
        "icon": "code",
        "category": "development"
    },
    "database": {
        "aliases": ["db", "sql", "query"],
        "description": "Database operations and queries",
        "icon": "database",
        "category": "data"
    },
    "docs": {
        "aliases": ["documentation", "doc", "manual"],
        "description": "Generate or search documentation",
        "icon": "book",
        "category": "documentation"
    }
}

# Smart Suggestions Configuration
SMART_SUGGESTIONS = {
    "context_based": [
        {
            "trigger": ["error", "problem", "issue", "bug"],
            "suggestions": [
                "Debug the error logs",
                "Check system status",
                "Review recent changes",
                "Run diagnostic tests"
            ]
        },
        {
            "trigger": ["create", "new", "make"],
            "suggestions": [
                "Create a new DocType",
                "Generate Python script",
                "Make API endpoint",
                "Create custom field"
            ]
        },
        {
            "trigger": ["performance", "slow", "optimize"],
            "suggestions": [
                "Analyze database performance",
                "Check server resources",
                "Review query efficiency",
                "Optimize code structure"
            ]
        }
    ],
    "quick_actions": [
        {
            "title": "System Health Check",
            "command": "Check system status and performance metrics",
            "icon": "heartbeat",
            "category": "monitoring"
        },
        {
            "title": "Database Explorer",
            "command": "Show all database tables and relationships",
            "icon": "database",
            "category": "data"
        },
        {
            "title": "Code Assistant",
            "command": "Help me write Python code for Frappe",
            "icon": "code",
            "category": "development"
        },
        {
            "title": "API Documentation",
            "command": "Generate API documentation for my app",
            "icon": "book",
            "category": "documentation"
        }
    ]
}

# File Type Handlers
FILE_TYPE_HANDLERS = {
    "python": {
        "extensions": [".py"],
        "highlight": "python",
        "icon": "python",
        "processor": "python_analyzer"
    },
    "javascript": {
        "extensions": [".js", ".jsx", ".ts", ".tsx"],
        "highlight": "javascript",
        "icon": "javascript",
        "processor": "js_analyzer"
    },
    "json": {
        "extensions": [".json"],
        "highlight": "json",
        "icon": "file-code-o",
        "processor": "json_validator"
    },
    "html": {
        "extensions": [".html", ".htm"],
        "highlight": "html",
        "icon": "html5",
        "processor": "html_validator"
    },
    "css": {
        "extensions": [".css", ".scss", ".sass"],
        "highlight": "css",
        "icon": "css3",
        "processor": "css_analyzer"
    },
    "markdown": {
        "extensions": [".md", ".markdown"],
        "highlight": "markdown",
        "icon": "markdown",
        "processor": "markdown_renderer"
    }
}

# Export configuration for use in other modules
def get_enhanced_config():
    """Get the complete enhanced copilot configuration"""
    return ENHANCED_COPILOT_CONFIG

def get_command_shortcuts():
    """Get available command shortcuts"""
    return COMMAND_SHORTCUTS

def get_smart_suggestions():
    """Get smart suggestions configuration"""
    return SMART_SUGGESTIONS

def get_file_handlers():
    """Get file type handlers configuration"""
    return FILE_TYPE_HANDLERS
