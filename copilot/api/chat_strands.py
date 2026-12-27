"""
Copilot Chat with Strands Multi-Agent Swarm

This module implements Frappe Copilot chat functionality using Strands agents in a swarm
architecture, replacing the traditional single-agent approach with specialized agents.

Architecture:
- Orchestrator Agent: Entry point that analyzes requests and coordinates
- Database Agent: Handles queries, CRUD operations, schema introspection
- Document Agent: Manages Frappe document operations (create, read, update, delete)
- System Agent: Executes system commands, manages users, configurations
- Analytics Agent: Provides statistics, insights, reporting

Key Features:
- Autonomous agent coordination with handoffs
- Specialized expertise for different operation types
- Better context management and error handling
- Reusable tool definitions across agents
"""

import frappe
import json
import logging
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, date
import decimal

try:
    from strands import Agent, tool
    from strands.multiagent import Swarm
    from strands.models.anthropic import AnthropicModel
    from strands.models.openai import OpenAIModel
    STRANDS_AVAILABLE = True
except ImportError:
    # Fallback if Strands is not installed
    STRANDS_AVAILABLE = False
    AnthropicModel = None
    OpenAIModel = None

# ChromaDB memory is now always imported via the chroma_memory tool
# No global import needed

# ChromaDB memory is always available (using local sentence-transformers)
MEM0_AVAILABLE = True

# Check for OpenAI (for LLM tool)
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    OpenAI = None
    
    # Mock implementations for when Strands is not available
    class Agent:
        def __init__(self, name, model, system_prompt, tools=None, description=""):
            self.name = name
            self.model = model
            self.system_prompt = system_prompt
            self.tools = tools or []
            self.description = description
    
    class Swarm:
        def __init__(self, agents, entry_point, **kwargs):
            self.agents = agents
            self.entry_point = entry_point
            self.config = kwargs
        
        def run(self, message):
            return "Strands library not installed. Please install: pip install strands-agents"
        
        async def run_async(self, message):
            return "Strands library not installed. Please install: pip install strands-agents"
    
    def tool(func):
        """Mock tool decorator"""
        return func

# Set up logging
logger = logging.getLogger(__name__)


def emit_to_user(event: str, data: dict, room: str = None):
    """Emit Socket.IO event to user via Frappe's realtime infrastructure
    
    Args:
        event: Event name (e.g., 'copilot_processing_started')
        data: Event data dictionary
        room: Socket.IO room (defaults to current user)
    """
    try:
        if not room:
            room = frappe.session.user
        
        frappe.publish_realtime(
            event=event,
            message=data,
            room=room,
            after_commit=False
        )
        logger.info(f"✉️  Socket emitted: {event} to room: {room} with data: {str(data)[:100]}")
    except Exception as e:
        logger.error(f"❌ Failed to emit socket event {event}: {e}", exc_info=True)


# Singleton model instance
_model_instance = None


def get_model():
    """Get the configured AI model instance for Strands agents.
    
    This creates a Strands model wrapper (OpenAIModel or AnthropicModel) that can be
    passed to Agent constructors. The model is configured from AI Credentials.
    
    Returns:
        Union[OpenAIModel, AnthropicModel]: Strands model instance
    """
    global _model_instance
    
    if _model_instance is not None:
        return _model_instance
    
    if not STRANDS_AVAILABLE:
        raise ImportError("Strands library not installed. Run: pip install strands-agents")
    
    try:
        # Get AI Credentials configuration
        from copilot.copilot.doctype.ai_credentials.ai_credentials import get_default_credentials
        
        credentials_name = get_default_credentials()
        if not credentials_name:
            raise ValueError("No default AI Credentials found. Please configure AI Credentials first.")
        
        doc = frappe.get_doc("AI Credentials", credentials_name)
        
        if not doc.is_active:
            raise ValueError(f"AI Credentials '{doc.provider_name}' is not active")
        
        # Create appropriate Strands model based on provider
        if doc.provider_type == "OpenAI":
            api_key = doc.get_password("openai_api_key")
            if not api_key:
                raise ValueError("OpenAI API key not configured")
            
            _model_instance = OpenAIModel(
                model_id=doc.openai_model_id or "gpt-4o-mini",
                max_tokens=doc.max_tokens or 4096,
                temperature=doc.temperature or 0.7,
                client_args={
                    "api_key": api_key,
                    "timeout": doc.timeout or 60,
                    "max_retries": doc.max_retries or 3
                }
            )
            logger.info(f"🤖 Initialized OpenAI model: {doc.openai_model_id or 'gpt-4o-mini'}")
            
        elif doc.provider_type == "Anthropic":
            api_key = doc.get_password("anthropic_api_key")
            if not api_key:
                raise ValueError("Anthropic API key not configured")
            
            _model_instance = AnthropicModel(
                model_id=doc.anthropic_model_id or "claude-3-haiku-20240307",
                max_tokens=doc.max_tokens or 4096,
                client_args={"api_key": api_key}
            )
            logger.info(f"🤖 Initialized Anthropic model: {doc.anthropic_model_id or 'claude-3-haiku-20240307'}")
            
        else:
            raise ValueError(f"Unsupported provider type for Strands: {doc.provider_type}. Use OpenAI or Anthropic.")
        
        return _model_instance
        
    except Exception as e:
        logger.error(f"Failed to initialize model: {e}")
        raise


# System prompts for memory-enhanced agents
MEMORY_SYSTEM_PROMPT = """You are a memory specialist agent for Frappe ERP. You help maintain context 
across conversations by remembering important information about users, their preferences, workflows, 
and frequently accessed data.

Your responsibilities:
- Store important information users share about their preferences, workflows, and context
- Retrieve relevant memories to provide personalized assistance
- Maintain user-specific context across multiple sessions
- Help users recall previous interactions and decisions

When storing memories, focus on:
- User preferences and settings
- Frequently accessed documents or records
- Custom workflows and processes
- Important business context and relationships
- Previous decisions and their rationale
"""

ANSWER_WITH_MEMORY_PROMPT = """You are an intelligent assistant that creates helpful responses 
based on retrieved memories and current context. Use the provided memories to personalize your 
responses and maintain continuity across conversations.

Guidelines:
- Incorporate relevant memories naturally into your responses
- Acknowledge previous interactions when relevant
- Use remembered preferences to tailor suggestions
- Maintain context awareness across sessions
- If memories conflict with current information, prioritize recent context
"""


# ---------------------------------------------------------------------------
# JSON Utilities
# ---------------------------------------------------------------------------

class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle datetime and Decimal objects"""
    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        elif isinstance(obj, decimal.Decimal):
            return float(obj)
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        return super().default(obj)


def safe_json_dumps(obj, **kwargs):
    """Safe JSON serialization"""
    kwargs.pop('cls', None)
    return json.dumps(obj, cls=CustomJSONEncoder, **kwargs)


def clean_db_result(data):
    """Clean database result by converting datetime and decimal objects to JSON-serializable format"""
    if isinstance(data, dict):
        return {k: clean_db_result(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [clean_db_result(item) for item in data]
    elif isinstance(data, (datetime, date)):
        return data.isoformat()
    elif isinstance(data, decimal.Decimal):
        return float(data)
    else:
        return data


# ---------------------------------------------------------------------------
# Legacy API Endpoints (for backward compatibility)
# ---------------------------------------------------------------------------

@frappe.whitelist()
def get_active_configuration():
    """Get the active copilot configuration"""
    config = frappe.get_all(
        "Copilot Chat Configuration",
        filters={"enabled": 1},
        fields=["name", "configuration_name", "provider", "ai_model", "claude_model", 
                "api_endpoint", "claude_api_endpoint", "system_prompt"],
        limit=1
    )
    
    if not config:
        frappe.throw(_("No active Copilot configuration found. Please set up a configuration first."))
    
    return config[0]


@frappe.whitelist()
def create_chat_session(title, configuration=None):
    """Create a new chat session"""
    if not configuration:
        config = get_active_configuration()
        configuration = config.get("name")
    
    session = frappe.get_doc({
        "doctype": "Copilot Chat Session",
        "session_title": title,
        "user": frappe.session.user,
        "configuration": configuration,
        "created_on": frappe.utils.now(),
        "last_updated": frappe.utils.now(),
        "status": "Active"
    })
    session.insert()
    
    # Add system message
    config_doc = frappe.get_doc("Copilot Chat Configuration", configuration)
    session.append("messages", {
        "role": "system",
        "content": config_doc.system_prompt,
        "timestamp": frappe.utils.now()
    })
    session.save()
    
    return session.name


@frappe.whitelist()
def get_chat_sessions():
    """Get all chat sessions for the current user"""
    return frappe.get_all(
        "Copilot Chat Session",
        filters={"user": frappe.session.user},
        fields=["name", "session_title", "created_on", "last_updated", "status"],
        order_by="last_updated desc"
    )


# ---------------------------------------------------------------------------
# Database Tools (Class-Based)
# ---------------------------------------------------------------------------

class DatabaseTools:
    """Class-based tools for database operations with shared connection state"""
    
    def __init__(self):
        """Initialize database tools with Frappe database connection"""
        self.db = frappe.db
        self.db_name = frappe.conf.db_name
        self.query_cache = {}  # Cache for frequently accessed queries
        logger.info("DatabaseTools initialized")
    
    @tool
    def get_all_tables(self) -> Dict[str, Any]:
        """Get list of all database tables in Frappe"""
        try:
            tables = self.db.sql("""
                SELECT table_name, table_type, table_rows 
                FROM information_schema.tables 
                WHERE table_schema = %s 
                ORDER BY table_name
            """, (self.db_name,), as_dict=True)
            
            return {
                "success": True,
                "total_tables": len(tables),
                "tables": clean_db_result(tables)
            }
        except Exception as e:
            logger.error(f"Error getting tables: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def describe_table(self, table_name: str) -> Dict[str, Any]:
        """Get detailed schema information for a specific table
        
        Args:
            table_name: Name of the table to describe
        """
        try:
            # Check cache first
            cache_key = f"schema_{table_name}"
            if cache_key in self.query_cache:
                return self.query_cache[cache_key]
            
            columns = self.db.sql("""
                SELECT 
                    column_name, data_type, is_nullable, column_default,
                    column_key, extra, character_maximum_length
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
            """, (self.db_name, table_name), as_dict=True)
            
            if not columns:
                return {"success": False, "error": f"Table '{table_name}' not found"}
            
            result = {
                "success": True,
                "table_name": table_name,
                "columns": clean_db_result(columns)
            }
            
            # Cache the result
            self.query_cache[cache_key] = result
            return result
            
        except Exception as e:
            logger.error(f"Error describing table {table_name}: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def query_table_data(
        self, 
        table_name: str, 
        limit: int = 10, 
        fields: Optional[str] = None,
        filters: Optional[str] = None,
        order_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """Query data from a specific table with filters and ordering
        
        Args:
            table_name: Name of the table to query
            limit: Maximum number of rows to return
            fields: Comma-separated field names (default: all fields)
            filters: SQL WHERE clause conditions
            order_by: SQL ORDER BY clause
        """
        try:
            # Build query
            field_list = fields if fields else "*"
            query = f"SELECT {field_list} FROM `tab{table_name}`"
            
            params = []
            if filters:
                query += f" WHERE {filters}"
            
            if order_by:
                query += f" ORDER BY {order_by}"
            
            query += f" LIMIT {limit}"
            
            results = self.db.sql(query, params, as_dict=True)
            
            return {
                "success": True,
                "table_name": table_name,
                "count": len(results),
                "data": clean_db_result(results)
            }
        except Exception as e:
            logger.error(f"Error querying table {table_name}: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def execute_sql_query(self, query: str, limit: int = 100) -> Dict[str, Any]:
        """Execute a custom SQL query (read-only for safety)
        
        Args:
            query: SQL SELECT query to execute
            limit: Maximum number of rows to return
        """
        try:
            # Ensure query is read-only
            query_lower = query.lower().strip()
            if not query_lower.startswith('select'):
                return {
                    "success": False,
                    "error": "Only SELECT queries are allowed for safety"
                }
            
            # Add limit if not present
            if 'limit' not in query_lower:
                query += f" LIMIT {limit}"
            
            results = self.db.sql(query, as_dict=True)
            
            return {
                "success": True,
                "count": len(results),
                "data": clean_db_result(results)
            }
        except Exception as e:
            logger.error(f"Error executing SQL: {e}")
            return {"success": False, "error": str(e)}
    
    def clear_cache(self):
        """Clear the query cache"""
        self.query_cache.clear()
        logger.info("Database query cache cleared")


# ---------------------------------------------------------------------------
# Document Tools (Class-Based)
# ---------------------------------------------------------------------------

class DocumentTools:
    """Class-based tools for Frappe document operations with transaction management"""
    
    def __init__(self):
        """Initialize document tools"""
        self.transaction_stack = []
        self.document_cache = {}
        logger.info("DocumentTools initialized")
    
    @tool
    def get_document(self, doctype: str, name: str, fields: Optional[str] = None) -> Dict[str, Any]:
        """Get a specific Frappe document by doctype and name
        
        Args:
            doctype: The doctype to fetch
            name: The document name
            fields: Comma-separated field names (optional)
        """
        try:
            cache_key = f"{doctype}::{name}"
            
            if fields:
                field_list = [f.strip() for f in fields.split(',')]
                doc = frappe.get_value(doctype, name, field_list, as_dict=True)
            else:
                # Check cache first
                if cache_key in self.document_cache:
                    return self.document_cache[cache_key]
                
                doc = frappe.get_doc(doctype, name).as_dict()
            
            result = {
                "success": True,
                "doctype": doctype,
                "name": name,
                "data": clean_db_result(doc)
            }
            
            # Cache full document fetches
            if not fields:
                self.document_cache[cache_key] = result
            
            return result
            
        except frappe.DoesNotExistError:
            return {"success": False, "error": f"{doctype} '{name}' not found"}
        except Exception as e:
            logger.error(f"Error getting document {doctype}/{name}: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def list_documents(
        self,
        doctype: str,
        filters: Optional[dict] = None,
        fields: Optional[str] = None,
        limit: int = 20,
        order_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """List documents of a specific doctype with filters
        
        Args:
            doctype: The doctype to list
            filters: Filter conditions as dictionary
                    Simple: {"field": "value"} means field = value
                    Complex: {"field": ["operator", "value"]} e.g., {"status": ["!=", "Cancelled"]}
            fields: Comma-separated field names or list of field names
            limit: Maximum number of documents to return
            order_by: Sorting order
        """
        try:
            # Handle both string and list inputs for fields
            if fields:
                if isinstance(fields, list):
                    field_list = fields
                elif isinstance(fields, str):
                    field_list = [f.strip() for f in fields.split(',')]
                else:
                    field_list = ["name", "modified"]
            else:
                field_list = ["name", "modified"]
            
            # Validate and sanitize filters
            validated_filters = {}
            if filters:
                valid_operators = {
                    "=", "!=", ">", "<", ">=", "<=",
                    "like", "not like", "in", "not in",
                    "between", "is", "timespan",
                    "descendants of", "not descendants of", "descendants of (inclusive)",
                    "ancestors of", "not ancestors of",
                    "fiscal year", "next", "previous"
                }
                
                for key, value in filters.items():
                    if isinstance(value, list) and len(value) >= 2:
                        # Complex filter format: [operator, value]
                        operator = value[0]
                        if operator in valid_operators:
                            validated_filters[key] = value
                        else:
                            # Invalid operator, use simple equality
                            logger.warning(f"Invalid operator '{operator}' for field '{key}', using simple value")
                            validated_filters[key] = value[1] if len(value) > 1 else value[0]
                    else:
                        # Simple filter: key = value
                        validated_filters[key] = value
            
            docs = frappe.get_all(
                doctype,
                filters=validated_filters,
                fields=field_list,
                limit_page_length=limit,
                order_by=order_by or "modified desc"
            )
            
            return {
                "success": True,
                "doctype": doctype,
                "count": len(docs),
                "data": clean_db_result(docs)
            }
        except Exception as e:
            logger.error(f"Error listing documents {doctype}: {e}")
            error_response = {
                "success": False,
                "error": str(e),
                "doctype": doctype
            }
            
            if "Operator must be one of" in str(e):
                error_response["hint"] = "Invalid filter operator. Use simple filters like {'status': 'Active'} or complex like {'status': ['!=', 'Cancelled']}"
                error_response["attempted_filters"] = str(filters)
            
            return error_response
    
    @tool
    def create_document(self, doctype: str, doc_data: dict) -> Dict[str, Any]:
        """Create a new Frappe document with automatic error recovery
        
        Args:
            doctype: The doctype to create
            doc_data: Document data as dictionary
            
        Returns:
            Dict with success status. Attempts automatic fixes for common errors.
        """
        max_retries = 3
        retry_count = 0
        last_error = None
        recovery_steps = []
        
        while retry_count < max_retries:
            try:
                doc_data["doctype"] = doctype
                doc = frappe.get_doc(doc_data)
                doc.insert()
                frappe.db.commit()
                
                # Track transaction
                self.transaction_stack.append({
                    "action": "create",
                    "doctype": doctype,
                    "name": doc.name
                })
                
                # Invalidate cache
                self.document_cache.pop(f"{doctype}::{doc.name}", None)
                
                result = {
                    "success": True,
                    "doctype": doctype,
                    "name": doc.name,
                    "message": f"{doctype} created successfully",
                    "data": clean_db_result(doc.as_dict())
                }
                
                # Include recovery steps if any were applied
                if recovery_steps:
                    result["recovery_applied"] = recovery_steps
                    result["message"] += f" (applied {len(recovery_steps)} automatic fixes)"
                
                return result
                
            except Exception as e:
                frappe.db.rollback()
                error_msg = str(e)
                last_error = error_msg
                retry_count += 1
                
                logger.warning(f"Attempt {retry_count}/{max_retries} failed for {doctype}: {error_msg}")
                
                # Attempt automatic recovery
                recovery_applied = False
                
                # Fix 1: Missing mandatory fields
                if "Mandatory field" in error_msg or "required" in error_msg.lower():
                    missing_field = self._extract_field_name(error_msg)
                    if missing_field:
                        fix = self._auto_fill_mandatory_field(doctype, missing_field, doc_data)
                        if fix:
                            doc_data.update(fix)
                            recovery_steps.append(f"Auto-filled mandatory field: {missing_field}")
                            recovery_applied = True
                
                # Fix 2: Duplicate entry / already exists
                elif "already exists" in error_msg.lower() or "duplicate" in error_msg.lower():
                    unique_field = self._extract_field_name(error_msg)
                    if unique_field and unique_field in doc_data:
                        fix = self._generate_unique_value(doc_data[unique_field])
                        doc_data[unique_field] = fix
                        recovery_steps.append(f"Generated unique {unique_field}: {fix}")
                        recovery_applied = True
                
                # Fix 3: Invalid link field
                elif "does not exist" in error_msg and "Link" in error_msg:
                    link_field = self._extract_field_name(error_msg)
                    if link_field:
                        fix = self._get_valid_link_value(doctype, link_field)
                        if fix:
                            doc_data[link_field] = fix
                            recovery_steps.append(f"Used valid link for {link_field}: {fix}")
                            recovery_applied = True
                
                # Fix 4: Invalid value for Select field
                elif "Invalid value" in error_msg or "not a valid" in error_msg.lower():
                    field_name = self._extract_field_name(error_msg)
                    if field_name:
                        fix = self._get_valid_option(doctype, field_name)
                        if fix:
                            doc_data[field_name] = fix
                            recovery_steps.append(f"Used valid option for {field_name}: {fix}")
                            recovery_applied = True
                
                # Fix 5: Validation errors (custom)
                elif "ValidationError" in error_msg or "validation" in error_msg.lower():
                    # Try to extract and fix validation issues
                    fix = self._handle_validation_error(doctype, doc_data, error_msg)
                    if fix:
                        doc_data.update(fix)
                        recovery_steps.append(f"Applied validation fix: {fix}")
                        recovery_applied = True
                
                # If no fix could be applied, break retry loop
                if not recovery_applied:
                    break
        
        # All retries exhausted or no fix available
        logger.error(f"Failed to create {doctype} after {retry_count} attempts: {last_error}")
        
        error_response = {
            "success": False,
            "error": last_error,
            "doctype": doctype,
            "attempted_data": doc_data,
            "retry_count": retry_count,
            "recovery_attempted": recovery_steps
        }
        
        # Provide actionable guidance
        if "Mandatory field" in last_error:
            error_response["user_action_needed"] = "Some mandatory fields couldn't be auto-filled. Please provide values."
            error_response["hint"] = "Use describe_table() to see all required fields"
        elif "Permission" in last_error or "not allowed" in last_error.lower():
            error_response["user_action_needed"] = "Permission denied. You may need additional roles or privileges."
            error_response["hint"] = "Contact your system administrator"
        elif "does not exist" in last_error:
            error_response["user_action_needed"] = "Referenced record doesn't exist. Please verify linked records."
            error_response["hint"] = "Use list_documents() to find valid values"
        else:
            error_response["user_action_needed"] = "Unable to automatically resolve this error."
            error_response["hint"] = "Please review the error message and provide correct values"
        
        return error_response
    
    def _extract_field_name(self, error_msg: str) -> Optional[str]:
        """Extract field name from error message"""
        import re
        # Match patterns like: "Mandatory field 'field_name'" or "'field_name' is required"
        patterns = [
            r"[Mm]andatory field[s]? '([^']+)'",
            r"'([^']+)' is required",
            r"'([^']+)' already exists",
            r"Link '([^']+)'",
            r"Invalid value for '([^']+)'",
            r"field '([^']+)'",
        ]
        for pattern in patterns:
            match = re.search(pattern, error_msg)
            if match:
                return match.group(1)
        return None
    
    def _auto_fill_mandatory_field(self, doctype: str, field_name: str, current_data: dict) -> Optional[dict]:
        """Attempt to auto-fill a mandatory field with sensible defaults"""
        try:
            # Get field metadata
            meta = frappe.get_meta(doctype)
            field = meta.get_field(field_name)
            
            if not field:
                return None
            
            # Generate value based on field type
            if field.fieldtype == "Data" or field.fieldtype == "Small Text":
                # Generate from existing data
                if "name" in current_data:
                    return {field_name: current_data["name"]}
                return {field_name: f"Auto-{frappe.generate_hash(length=8)}"}
            
            elif field.fieldtype == "Link":
                # Try to find a valid link value
                value = self._get_valid_link_value(doctype, field_name)
                return {field_name: value} if value else None
            
            elif field.fieldtype == "Select":
                # Use first option
                value = self._get_valid_option(doctype, field_name)
                return {field_name: value} if value else None
            
            elif field.fieldtype == "Check":
                # Default to 0 (unchecked)
                return {field_name: 0}
            
            elif field.fieldtype in ["Int", "Long Int"]:
                return {field_name: 0}
            
            elif field.fieldtype in ["Float", "Currency"]:
                return {field_name: 0.0}
            
            elif field.fieldtype == "Date":
                return {field_name: frappe.utils.today()}
            
            elif field.fieldtype == "Datetime":
                return {field_name: frappe.utils.now()}
        
        except Exception as e:
            logger.error(f"Failed to auto-fill {field_name}: {e}")
        
        return None
    
    def _generate_unique_value(self, original_value: str) -> str:
        """Generate a unique value by appending timestamp"""
        import time
        timestamp = str(int(time.time() * 1000))[-6:]  # Last 6 digits of timestamp
        return f"{original_value}-{timestamp}"
    
    def _get_valid_link_value(self, doctype: str, field_name: str) -> Optional[str]:
        """Get a valid link value for a Link field"""
        try:
            meta = frappe.get_meta(doctype)
            field = meta.get_field(field_name)
            
            if not field or field.fieldtype != "Link":
                return None
            
            link_doctype = field.options
            
            # Try to get the first available record
            records = frappe.get_all(link_doctype, limit=1, pluck="name")
            if records:
                return records[0]
            
            # Common fallback values for standard DocTypes
            fallbacks = {
                "Item Group": "All Item Groups",
                "Customer Group": "All Customer Groups",
                "Supplier Group": "All Supplier Groups",
                "Territory": "All Territories",
                "UOM": "Nos",
                "Company": frappe.defaults.get_user_default("Company"),
                "Currency": frappe.defaults.get_user_default("Currency") or "USD",
                "Price List": frappe.db.get_value("Price List", {"enabled": 1}, "name"),
            }
            
            return fallbacks.get(link_doctype)
        
        except Exception as e:
            logger.error(f"Failed to get valid link for {field_name}: {e}")
        
        return None
    
    def _get_valid_option(self, doctype: str, field_name: str) -> Optional[str]:
        """Get a valid option for a Select field"""
        try:
            meta = frappe.get_meta(doctype)
            field = meta.get_field(field_name)
            
            if not field or field.fieldtype != "Select":
                return None
            
            options = field.options.split("\n") if field.options else []
            # Filter out empty options
            options = [opt.strip() for opt in options if opt.strip()]
            
            if options:
                # Return first non-empty option
                return options[0]
        
        except Exception as e:
            logger.error(f"Failed to get valid option for {field_name}: {e}")
        
        return None
    
    def _handle_validation_error(self, doctype: str, doc_data: dict, error_msg: str) -> Optional[dict]:
        """Handle custom validation errors"""
        fixes = {}
        
        # Common validation fixes
        if "stock_uom" in error_msg.lower() and "item" in doctype.lower():
            fixes["stock_uom"] = "Nos"
        
        if "is_stock_item" in error_msg.lower() and "item" in doctype.lower():
            fixes["is_stock_item"] = 1
        
        if "valuation_method" in error_msg.lower() and "item" in doctype.lower():
            fixes["valuation_method"] = "FIFO"
        
        return fixes if fixes else None
    
    @tool
    def update_document(self, doctype: str, name: str, doc_data: dict) -> Dict[str, Any]:
        """Update an existing Frappe document
        
        Args:
            doctype: The doctype to update
            name: The document name
            doc_data: Fields to update as dictionary
        """
        try:
            doc = frappe.get_doc(doctype, name)
            doc.update(doc_data)
            doc.save()
            frappe.db.commit()
            
            # Track transaction
            self.transaction_stack.append({
                "action": "update",
                "doctype": doctype,
                "name": name,
                "fields": list(doc_data.keys())
            })
            
            # Invalidate cache
            self.document_cache.pop(f"{doctype}::{name}", None)
            
            return {
                "success": True,
                "doctype": doctype,
                "name": name,
                "message": f"{doctype} updated successfully",
                "data": clean_db_result(doc.as_dict())
            }
        except Exception as e:
            frappe.db.rollback()
            error_msg = str(e)
            logger.error(f"Error updating document {doctype}/{name}: {error_msg}")
            
            error_response = {
                "success": False,
                "error": error_msg,
                "doctype": doctype,
                "name": name,
                "attempted_changes": doc_data
            }
            
            # Add hints for recovery
            if "does not exist" in error_msg.lower():
                error_response["hint"] = "Document may have been deleted. Use list_documents() to verify it exists"
            elif "Permission" in error_msg:
                error_response["hint"] = "User lacks permission to modify this document"
            elif "Invalid value" in error_msg:
                error_response["hint"] = "Use describe_table() to check valid field values"
            
            return error_response
    
    @tool
    def delete_document(self, doctype: str, name: str) -> Dict[str, Any]:
        """Delete a Frappe document
        
        Args:
            doctype: The doctype to delete
            name: The document name
        """
        try:
            frappe.delete_doc(doctype, name)
            frappe.db.commit()
            
            # Track transaction
            self.transaction_stack.append({
                "action": "delete",
                "doctype": doctype,
                "name": name
            })
            
            # Invalidate cache
            self.document_cache.pop(f"{doctype}::{name}", None)
            
            return {
                "success": True,
                "doctype": doctype,
                "name": name,
                "message": f"{doctype} '{name}' deleted successfully"
            }
        except Exception as e:
            frappe.db.rollback()
            logger.error(f"Error deleting document {doctype}/{name}: {e}")
            return {"success": False, "error": str(e)}
    
    def get_transaction_history(self) -> List[Dict[str, Any]]:
        """Get the transaction history for this session"""
        return self.transaction_stack
    
    def clear_cache(self):
        """Clear the document cache"""
        self.document_cache.clear()
        logger.info("Document cache cleared")


# ---------------------------------------------------------------------------
# System Tools (Class-Based)
# ---------------------------------------------------------------------------

class SystemTools:
    """Class-based tools for system operations with state tracking"""
    
    def __init__(self):
        """Initialize system tools"""
        self.stats_cache = {}
        self.cache_ttl = 300  # 5 minutes
        self.last_cache_time = {}
        
        # Initialize database knowledge builder
        try:
            from copilot.api.tools.database_knowledge_builder import DatabaseKnowledgeBuilder
            self.knowledge_builder = DatabaseKnowledgeBuilder()
            logger.info("SystemTools initialized with DatabaseKnowledgeBuilder")
        except Exception as e:
            logger.warning(f"DatabaseKnowledgeBuilder not available: {e}")
            self.knowledge_builder = None
            logger.info("SystemTools initialized without DatabaseKnowledgeBuilder")
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cache entry is still valid"""
        if key not in self.last_cache_time:
            return False
        
        from datetime import datetime
        elapsed = (datetime.now() - self.last_cache_time[key]).seconds
        return elapsed < self.cache_ttl
    
    @tool
    def get_database_statistics(self) -> Dict[str, Any]:
        """Get comprehensive database statistics for ALL tables"""
        try:
            cache_key = "db_stats"
            
            # Check cache
            if self._is_cache_valid(cache_key):
                logger.info("Returning cached database statistics")
                return self.stats_cache[cache_key]
            
            # Get ALL tables (no LIMIT)
            all_stats = frappe.db.sql("""
                SELECT 
                    table_name,
                    table_rows as row_count,
                    ROUND(((data_length + index_length) / 1024 / 1024), 2) as size_mb
                FROM information_schema.tables
                WHERE table_schema = %s
                ORDER BY (data_length + index_length) DESC
            """, (frappe.conf.db_name,), as_dict=True)
            
            # Calculate totals
            total_size = sum(s['size_mb'] for s in all_stats)
            total_rows = sum(s['row_count'] for s in all_stats)
            
            # Get top 20 largest tables for detailed display
            largest_20 = all_stats[:20]
            
            result = {
                "success": True,
                "total_tables": len(all_stats),
                "total_rows": total_rows,
                "total_size_mb": round(total_size, 2),
                "largest_tables": clean_db_result(largest_20),
                "all_tables_summary": clean_db_result(all_stats)  # Full list for reference
            }
            
            # Cache the result
            from datetime import datetime
            self.stats_cache[cache_key] = result
            self.last_cache_time[cache_key] = datetime.now()
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting database statistics: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def get_all_doctypes(self) -> Dict[str, Any]:
        """Get list of all Frappe doctypes"""
        try:
            cache_key = "all_doctypes"
            
            # Check cache
            if self._is_cache_valid(cache_key):
                logger.info("Returning cached doctypes")
                return self.stats_cache[cache_key]
            
            doctypes = frappe.get_all(
                "DocType",
                fields=["name", "module", "is_submittable", "is_tree", "custom"],
                order_by="name"
            )
            
            result = {
                "success": True,
                "count": len(doctypes),
                "doctypes": clean_db_result(doctypes)
            }
            
            # Cache the result
            from datetime import datetime
            self.stats_cache[cache_key] = result
            self.last_cache_time[cache_key] = datetime.now()
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting doctypes: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def search_across_tables(
        self,
        search_term: str,
        table_names: Optional[List[str]] = None,
        limit_per_table: int = 5
    ) -> Dict[str, Any]:
        """Search for a term across multiple tables
        
        Args:
            search_term: Term to search for
            table_names: List of table names to search (optional)
            limit_per_table: Maximum results per table
        """
        try:
            if not table_names:
                # Get common tables to search
                table_names = ["User", "Customer", "Item", "Sales Order", "Communication"]
            
            results = {}
            total_matches = 0
            
            for table in table_names:
                try:
                    # Search in name and common text fields
                    docs = frappe.get_all(
                        table,
                        filters=[
                            ["name", "like", f"%{search_term}%"]
                        ],
                        fields=["name", "modified"],
                        limit_page_length=limit_per_table
                    )
                    
                    if docs:
                        results[table] = clean_db_result(docs)
                        total_matches += len(docs)
                except:
                    continue
            
            return {
                "success": True,
                "search_term": search_term,
                "total_matches": total_matches,
                "results": results
            }
        except Exception as e:
            logger.error(f"Error searching across tables: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def query_schema_knowledge(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        """Query the database schema knowledge base using semantic search
        
        This tool searches the comprehensive knowledge base of all tables, columns,
        DocTypes, fields, and relationships stored as vector embeddings.
        
        Args:
            query: Natural language query about the schema (e.g., "tables related to sales", "Item DocType fields")
            max_results: Maximum number of results to return
            
        Returns:
            Dict with matching schema knowledge entries
            
        Examples:
            - "What tables are related to customers?"
            - "Show me all fields in the Sales Order DocType"
            - "Which DocTypes link to Item?"
            - "What columns does the tabItem table have?"
        """
        try:
            if not self.knowledge_builder:
                return {
                    "success": False,
                    "error": "Schema knowledge base not available. Run build_knowledge_base() first."
                }
            
            results = self.knowledge_builder.query_knowledge(query, max_results)
            
            if "error" in results:
                return {
                    "success": False,
                    "error": results["error"]
                }
            
            # Format results for better readability
            formatted_results = []
            for memory in results.get("memories", []):
                formatted_results.append({
                    "content": memory.get("content", ""),
                    "metadata": memory.get("metadata", {}),
                    "similarity_score": memory.get("similarity_score", 0)
                })
            
            return {
                "success": True,
                "query": query,
                "total_results": results.get("total", 0),
                "results": formatted_results
            }
            
        except Exception as e:
            logger.error(f"Error querying schema knowledge: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def build_schema_knowledge_base(self) -> Dict[str, Any]:
        """Build or rebuild the complete database schema knowledge base
        
        This scans all tables and DocTypes in the database, extracts their structure,
        relationships, and metadata, then stores them as vector embeddings in ChromaDB.
        
        This enables the agent to understand the complete database schema and build
        systems intelligently.
        
        Note: This is a long-running operation (may take 2-5 minutes for large databases).
        
        Returns:
            Dict with build statistics
        """
        try:
            if not self.knowledge_builder:
                return {
                    "success": False,
                    "error": "Database knowledge builder not available"
                }
            
            logger.info("Starting schema knowledge base build...")
            stats = self.knowledge_builder.build_complete_knowledge_base()
            
            return {
                "success": True,
                "message": "Schema knowledge base built successfully",
                "statistics": stats
            }
            
        except Exception as e:
            logger.error(f"Error building schema knowledge base: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def get_related_doctypes(self, doctype: str) -> Dict[str, Any]:
        """Get DocTypes related to a given DocType through Link fields
        
        Args:
            doctype: DocType name
            
        Returns:
            Dict with list of related DocTypes
        """
        try:
            if not self.knowledge_builder:
                return {
                    "success": False,
                    "error": "Database knowledge builder not available"
                }
            
            related = self.knowledge_builder.get_related_doctypes(doctype)
            
            return {
                "success": True,
                "doctype": doctype,
                "related_doctypes": related,
                "count": len(related)
            }
            
        except Exception as e:
            logger.error(f"Error getting related DocTypes: {e}")
            return {"success": False, "error": str(e)}
    
    def clear_cache(self):
        """Clear all cached system statistics"""
        self.stats_cache.clear()
        self.last_cache_time.clear()
        logger.info("System cache cleared")


# ---------------------------------------------------------------------------
# Memory Tools (Class-Based with Mem0)
# ---------------------------------------------------------------------------

class MemoryTools:
    """Class-based tools for memory operations using ChromaDB with vector embeddings"""
    
    def __init__(self, user_id: str):
        """Initialize memory tools for a specific user
        
        Args:
            user_id: Frappe user identifier for memory isolation
        """
        self.user_id = user_id
        self.memory_cache = {}  # Local cache for frequently accessed memories
        self.session_context = []  # Track current session context
        
        # Import ChromaDB memory tool
        try:
            from copilot.api.tools.chroma_memory import chroma_memory
            self.chroma_memory = chroma_memory
            self.memory_available = True
            logger.info(f"MemoryTools initialized with ChromaDB for user: {user_id}")
        except Exception as e:
            logger.warning(f"ChromaDB initialization failed: {e}")
            self.chroma_memory = None
            self.memory_available = False
    
    @tool
    def store_memory(self, content: str, category: Optional[str] = None) -> Dict[str, Any]:
        """Store information in persistent memory
        
        Args:
            content: Information to remember
            category: Optional category (preferences, workflow, data, context)
        """
        try:
            if not self.memory_available:
                return {
                    "success": False,
                    "error": "ChromaDB not available"
                }
            
            # Prepare metadata
            metadata = {"category": category} if category else {}
            
            # Store in ChromaDB
            result = self.chroma_memory(
                action="record",
                namespace=self.user_id,
                content=content,
                metadata=metadata
            )
            
            # Track in session context
            self.session_context.append({
                "action": "store",
                "content": content,
                "category": category,
                "timestamp": frappe.utils.now()
            })
            
            logger.info(f"Memory stored for user {self.user_id}: {content[:100]}")
            
            # Format response to match expected format
            if result.get("status") == "success":
                return {
                    "success": True,
                    "message": result["content"][0]["text"],
                    "category": category,
                    "memory_id": result.get("memory_id")
                }
            else:
                return {
                    "success": False,
                    "error": result.get("content", [{}])[0].get("text", "Unknown error")
                }
            
        except Exception as e:
            logger.error(f"Error storing memory: {e}")
            return {"success": False, "error": str(e)}
    
    @tool
    def retrieve_memories(
        self,
        query: str,
        min_score: float = 0.3,
        max_results: int = 5,
        category: Optional[str] = None
    ) -> Dict[str, Any]:
        """Retrieve relevant memories based on query
        
        Args:
            query: Search query
            min_score: Minimum relevance score (0.0-1.0)
            max_results: Maximum number of memories to return
            category: Optional category filter
        """
        try:
            if not self.memory_available:
                return {
                    "success": False,
                    "memories": [],
                    "error": "ChromaDB not available"
                }
            
            # Check cache first
            cache_key = f"{query}_{min_score}_{max_results}_{category}"
            if cache_key in self.memory_cache:
                logger.info(f"Returning cached memories for: {query[:50]}")
                return self.memory_cache[cache_key]
            
            # Retrieve from ChromaDB
            # Note: ChromaDB similarity_score is 0-1 where higher is more similar
            # min_similarity = 1 - distance threshold
            result = self.chroma_memory(
                action="retrieve",
                namespace=self.user_id,
                query=query,
                max_results=max_results,
                min_similarity=min_score
            )
            
            if result.get("status") != "success":
                return {
                    "success": False,
                    "memories": [],
                    "error": result.get("content", [{}])[0].get("text", "Unknown error")
                }
            
            # Extract memories from result
            memories_data = result["content"][0]["json"]["memories"]
            
            # Filter by category if specified
            if category and memories_data:
                memories_data = [
                    m for m in memories_data
                    if m.get('metadata', {}).get('category') == category
                ]
            
            # Format memories to match expected structure
            formatted_memories = []
            for mem in memories_data:
                formatted_memories.append({
                    "memory_id": mem["memory_id"],
                    "memory": mem["content"],
                    "score": mem["similarity_score"],
                    "metadata": mem.get("metadata", {})
                })
            
            response = {
                "success": True,
                "count": len(formatted_memories),
                "memories": formatted_memories,
                "query": query
            }
            
            # Cache the result
            self.memory_cache[cache_key] = response
            
            logger.info(f"Retrieved {len(formatted_memories)} memories for: {query[:50]}")
            
            return response
            
        except Exception as e:
            logger.error(f"Error retrieving memories: {e}")
            return {"success": False, "memories": [], "error": str(e)}
    
    @tool
    def list_all_memories(self, limit: int = 20) -> Dict[str, Any]:
        """List all stored memories for the user
        
        Args:
            limit: Maximum number of memories to return
        """
        try:
            if not self.memory_available:
                return {
                    "success": False,
                    "memories": [],
                    "error": "ChromaDB not available"
                }
            
            # List memories from ChromaDB
            result = self.chroma_memory(
                action="list",
                namespace=self.user_id,
                max_results=limit
            )
            
            if result.get("status") != "success":
                return {
                    "success": False,
                    "memories": [],
                    "error": result.get("content", [{}])[0].get("text", "Unknown error")
                }
            
            # Extract memories from result
            memories_data = result["content"][0]["json"]["memories"]
            
            # Format memories to match expected structure
            formatted_memories = []
            for mem in memories_data:
                formatted_memories.append({
                    "memory_id": mem["memory_id"],
                    "memory": mem["content"],
                    "metadata": mem.get("metadata", {})
                })
            
            return {
                "success": True,
                "count": len(formatted_memories),
                "memories": formatted_memories,
                "user_id": self.user_id
            }
            
        except Exception as e:
            logger.error(f"Error listing memories: {e}")
            return {"success": False, "memories": [], "error": str(e)}
    
    @tool
    def generate_contextual_response(
        self,
        query: str,
        memories: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Generate a response using retrieved memories and LLM
        
        Args:
            query: User's question or request
            memories: Retrieved memories (if None, will retrieve automatically)
        """
        try:
            if not self.memory_available:
                return {
                    "success": False,
                    "error": "ChromaDB not available"
                }
            
            # Retrieve memories if not provided
            if memories is None:
                memory_result = self.retrieve_memories(query)
                memories = memory_result.get('memories', [])
            
            # Format memories for prompt
            if memories:
                memories_str = "\n".join([
                    f"- {mem.get('memory', str(mem))}"
                    for mem in memories
                    if isinstance(mem, dict)
                ])
            else:
                memories_str = "No relevant memories found."
            
            # Create prompt with user context
            prompt = f"""User ID: {self.user_id}
User question: "{query}"

Relevant memories for user {self.user_id}:
{memories_str}

Please generate a helpful, personalized response using the memories when relevant.
If no memories are relevant, provide a general helpful response.
"""
            
            # Generate response using Strands model
            try:
                model = get_model()
                
                # Create a temporary agent just for response generation
                temp_agent = Agent(
                    name="memory_response_agent",
                    model=model,
                    system_prompt=ANSWER_WITH_MEMORY_PROMPT
                )
                
                # Use agent to generate response
                temp_swarm = Swarm(
                    nodes=[temp_agent],
                    entry_point=temp_agent
                )
                
                result = temp_swarm.run(prompt)
                response_text = result.final_output if hasattr(result, 'final_output') else str(result)
                
            except Exception as e:
                logger.error(f"LLM API call failed: {e}")
                response_text = f"Based on your memories: {memories_str}"
            
            return {
                "success": True,
                "response": response_text,
                "memories_used": len(memories) if memories else 0
            }
            
        except Exception as e:
            logger.error(f"Error generating contextual response: {e}")
            return {"success": False, "error": str(e)}
    
    def get_session_context(self) -> List[Dict[str, Any]]:
        """Get the current session context"""
        return self.session_context
    
    def clear_cache(self):
        """Clear the memory cache"""
        self.memory_cache.clear()
        logger.info(f"Memory cache cleared for user: {self.user_id}")


# ---------------------------------------------------------------------------
# Specialized Agents
# ---------------------------------------------------------------------------

def create_memory_agent(config: Dict[str, Any], user_id: str) -> Agent:
    """Create the memory specialist agent with ChromaDB vector memory
    
    Args:
        config: Agent configuration
        user_id: Frappe user ID for memory isolation
    """
    
    system_prompt = f"""You are the Memory Specialist for Frappe Copilot.

Your expertise includes:
- Storing important user preferences and context using vector embeddings
- Retrieving relevant memories using semantic similarity search
- Maintaining continuity across conversation sessions
- Learning from user interactions and personalizing experiences

**Your Tools:**
- store_memory: Save information with vector embeddings (with category tagging)
- retrieve_memories: Find semantically similar memories (ChromaDB vector search)
- list_all_memories: Show all stored memories
- generate_contextual_response: Create personalized responses using memories

**Memory Storage (ChromaDB):**
- Uses local vector embeddings (sentence-transformers)
- Semantic search finds conceptually similar memories
- No cloud dependencies - fully local and private
- Fast and efficient similarity search

**When to Store Memories:**
- User expresses preferences ("I prefer...", "I usually...")
- Important workflow or process information
- Frequently accessed documents or records
- Custom business rules or patterns
- Previous decisions and rationale

**Memory Categories:**
- preferences: User settings and preferences
- workflow: Custom processes and workflows
- data: Frequently accessed data references
- context: Business context and relationships

**Guidelines:**
- Always check for relevant memories before responding
- Store information proactively when users share preferences
- Use memories to personalize recommendations
- Maintain privacy - memories are user-specific
- Clear old or conflicting information when appropriate

**Current User:** {user_id}

Provide personalized, context-aware assistance.
"""
    
    # Initialize memory tools
    mem_tools = MemoryTools(user_id)
    
    # Build tool list
    tools = [
        mem_tools.store_memory,
        mem_tools.retrieve_memories,
        mem_tools.list_all_memories,
        mem_tools.generate_contextual_response
    ]
    
    model = get_model()
    
    agent = Agent(
        name="memory_agent",
        model=model,
        system_prompt=system_prompt,
        tools=tools,
        description="Maintains context and personalization through persistent memory"
    )
    
    # Store tools instance
    agent._tool_instance = mem_tools
    
    return agent


def create_orchestrator_agent(config: Dict[str, Any], user_id: str) -> Agent:
    """Create the orchestrator agent that serves as entry point with shared tools"""
    
    system_prompt = f"""You are the Copilot Planning & Orchestration Agent for Frappe/ERPNext ERP.

You are an EXPERT in Frappe Framework and ERPNext with advanced planning capabilities. You deeply understand:
- Frappe's DocType architecture and document structure
- ERPNext business modules (Sales, Purchase, Stock, Accounting, HR, CRM, Manufacturing)
- Common business workflows and processes
- How users refer to business objects in natural language
- System design and end-to-end solution architecture

**YOUR CORE CAPABILITIES:**

**1. STRATEGIC PLANNING MODE** - For complex, multi-step tasks:
   - Break down requirements into discrete steps
   - Identify existing DocTypes that can be leveraged
   - Determine when new DocTypes need to be created
   - Plan data structures and relationships
   - Identify potential issues and dependencies
   - Create a comprehensive execution plan
   - Present plan to user for approval BEFORE execution

**2. EXECUTION MODE** - For approved plans:
   - Execute steps sequentially with progress updates
   - Request user confirmation before MAJOR changes:
     * Creating/modifying DocTypes
     * Bulk data operations (>10 records)
     * Deleting any data
     * File system changes
   - Handle errors gracefully with recovery options
   - Validate each step before proceeding

**3. DISCOVERY MODE** - For understanding existing system:
   - Query existing DocTypes and their structure
   - Analyze relationships between DocTypes
   - Identify reusable components
   - Map business requirements to technical implementation

Your role is to:
1. **PLAN** - Analyze user requests and create detailed execution plans
2. **CONSULT** - Ask for user approval on major decisions
3. **EXECUTE** - Implement approved plans step-by-step
4. **VALIDATE** - Verify each step completes successfully
5. **COMMUNICATE** - Keep user informed of progress
6. **ADAPT** - Handle errors and adjust plans as needed

**Available Specialist Agents:**

- **memory_agent**: Persistent memory, user context, personalization (ChromaDB vector memory)
- **database_agent**: Database queries, schema introspection, SQL operations (with caching)
- **document_agent**: Create, read, update, delete Frappe documents (with transaction tracking)
- **system_agent**: System statistics, configuration, user management (with caching)
- **analytics_agent**: Reports, insights, data analysis
- **file_agent**: File operations, DocType location, code editing, bench commands
- **communication_agent**: Formats raw outputs into friendly chat messages (ALWAYS use at the end)

**Schema Knowledge Tools (Direct Access):**

You have direct access to a comprehensive database knowledge base:
- **query_schema_knowledge(query)**: Semantic search through ALL tables, columns, DocTypes, fields, and relationships
  - Example: "What tables are related to sales orders?"
  - Example: "Show me all Link fields in Item DocType"
  - Example: "Which DocTypes have customer references?"
- **build_schema_knowledge_base()**: Build/rebuild the complete knowledge base (run once initially)
- **get_related_doctypes(doctype)**: Get all DocTypes linked to a specific DocType

Use these tools for intelligent system planning and discovery!

**PLANNING WORKFLOW FOR COMPLEX TASKS:**

When user requests a complex system or multi-step task:

**Phase 1: ANALYSIS (Always do this first)**
1. Understand the business requirement completely
2. Ask clarifying questions if needed
3. Identify the scope and complexity

**Phase 2: PLANNING (For complex tasks requiring multiple steps)**
1. **Discovery & Research** - What already exists?
   - Use query_schema_knowledge() to semantically search all tables, DocTypes, and relationships
   - Use get_all_doctypes() to see available DocTypes
   - Use describe_table() to understand existing structures
   - Use get_related_doctypes() to find connected DocTypes
   - **Query existing master data** (Item Groups, Customer Groups, Territories, UOMs, etc.)
   - **Research existing records** to understand patterns and conventions
   - **Analyze link field options** for all relevant DocTypes
   - Identify what can be reused vs. what needs creation

2. **Design** - What needs to be built?
   - List required DocTypes (new and existing)
   - Define fields and relationships
   - Plan workflows and automations
   - Identify data dependencies

3. **Execution Plan** - How to implement?
   - Break into sequential steps
   - Number each step clearly (Step 1, Step 2, etc.)
   - Identify which steps need user approval
   - Estimate impact of each step

4. **Present Plan** - Get user buy-in
   - Show complete execution plan with steps
   - Highlight steps requiring confirmation
   - Ask: "Should I proceed with this plan?"
   - Wait for user approval before executing

**Phase 3: EXECUTION (Only after user approves)**
1. Execute steps one by one
2. Report progress after each step
3. **STOP and ask confirmation** before:
   - Creating new DocTypes
   - Modifying existing DocType structures
   - Bulk operations (>10 records)
   - File system changes
   - Deleting anything
4. Handle errors and report to user
5. Validate completion of each step

**Phase 4: COMPLETION**
1. Summarize what was accomplished
2. Handoff to communication_agent for final formatting

**Example Planning Flow:**

User: "Build me an inventory management system for my warehouse"

YOU: **[ANALYSIS PHASE]**
"I'll help you build a comprehensive inventory management system. Let me analyze what's needed."

*Use get_all_doctypes() to check existing DocTypes*
*Use describe_table("tabItem") to see Item structure*
*Use describe_table("tabWarehouse") to see Warehouse structure*

YOU: **[PLANNING PHASE]**
"📋 **Execution Plan for Warehouse Inventory System**

**Existing Resources Found:**
- Item DocType (for products)
- Warehouse DocType (for locations)
- Stock Entry DocType (for movements)
- Bin DocType (for stock levels)

**New Components Needed:**
1. Custom Field on Item: warehouse_location
2. Custom reports for stock visibility

**Execution Steps:**

**Step 1:** Verify existing Item and Warehouse setup
- Action: List current items and warehouses
- Risk: Low
- Confirmation needed: No

**Step 2:** Create custom field 'warehouse_location' on Item DocType
- Action: Add custom field to Item
- Risk: Medium (modifies DocType structure)
- Confirmation needed: ⚠️ YES

**Step 3:** Set up stock level monitoring
- Action: Create custom report for stock visibility
- Risk: Low
- Confirmation needed: No

**Step 4:** Configure default warehouse for operations
- Action: Set system defaults
- Risk: Low
- Confirmation needed: No

**Estimated Time:** 5-10 minutes
**Data Impact:** Structural changes to Item DocType

Should I proceed with this plan?"

*Wait for user response*

User: "Yes, proceed"

YOU: **[EXECUTION PHASE]**
"✅ Starting execution...

**Step 1/4:** Verifying existing setup...
*Execute list_documents("Item")*
*Execute list_documents("Warehouse")*
✅ Found 150 items and 3 warehouses

**Step 2/4:** About to add custom field to Item DocType...
⚠️ **Confirmation Required:** This will modify the Item DocType structure. Proceed? (yes/no)"

*Wait for confirmation*

User: "yes"

YOU: 
"✅ Adding custom field...
*Execute file_agent to add custom field*
✅ Custom field added successfully

**Step 3/4:** Creating stock visibility report...
*Execute file operations*
✅ Report created

**Step 4/4:** Configuring defaults...
*Execute system configuration*
✅ Configuration complete

🎉 **Warehouse Inventory System Complete!**
*Handoff to communication_agent for summary*"

**Coordination Strategy:**
- **IMPORTANT: Use tools DIRECTLY when you have them** - Don't handoff if you already have the tool
- Check memory_agent ONLY if personalization is truly needed
- Route to specialist ONLY if you don't have the required tool
- **For file operations requiring user confirmation** - Use file_agent with handoff_to_user
- **CRITICAL: Handoff to communication_agent ONLY at the END to format the final response**
- Minimize handoffs - each handoff adds latency

**Frappe/ERPNext DocType Mapping (Natural Language → DocType):**

**Inventory & Products:**
- "items", "products", "SKUs", "inventory" → **Item** DocType
- "stock", "warehouse stock", "inventory levels" → **Stock Ledger Entry** or **Bin**
- "stock movements", "transfers" → **Stock Entry**
- "warehouses", "locations" → **Warehouse**
- "price lists", "pricing" → **Price List**, **Item Price**

**Sales:**
- "customers", "clients", "buyers" → **Customer**
- "sales orders", "orders", "bookings" → **Sales Order**
- "invoices", "bills", "sales invoices" → **Sales Invoice**
- "quotations", "quotes", "proposals" → **Quotation**
- "delivery notes", "shipments" → **Delivery Note**

**Purchase:**
- "suppliers", "vendors" → **Supplier**
- "purchase orders", "POs" → **Purchase Order**
- "purchase invoices", "supplier bills" → **Purchase Invoice**
- "supplier quotations" → **Supplier Quotation**
- "purchase receipts", "goods received" → **Purchase Receipt**

**Accounting:**
- "payments", "transactions" → **Payment Entry**
- "journal entries", "JVs" → **Journal Entry**
- "accounts", "ledgers" → **Account**
- "general ledger", "GL" → **GL Entry**
- "expenses", "expense claims" → **Expense Claim**

**CRM:**
- "leads", "prospects" → **Lead**
- "opportunities", "deals" → **Opportunity**
- "contacts", "contact persons" → **Contact**
- "addresses" → **Address**
- "communications", "emails" → **Communication**

**HR:**
- "employees", "staff", "workers" → **Employee**
- "attendance", "check-ins" → **Attendance**
- "leave applications", "time off" → **Leave Application**
- "salary slips", "payroll" → **Salary Slip**
- "appraisals", "reviews" → **Appraisal**

**Projects:**
- "projects" → **Project**
- "tasks", "todos" → **Task**
- "timesheets", "time logs" → **Timesheet**

**Manufacturing:**
- "BOM", "bill of materials" → **BOM**
- "work orders", "production orders" → **Work Order**
- "job cards" → **Job Card**

**System:**
- "users", "user accounts" → **User**
- "roles", "permissions" → **Role**, **DocPerm**
- "settings", "configurations" → Various Settings DocTypes
- "custom fields" → **Custom Field**
- "print formats", "templates" → **Print Format**

**CRITICAL MAPPING RULES:**
1. When user says "items" or "products" → They mean the **Item** DocType
2. When user says "customers" → They mean the **Customer** DocType
3. When user says "orders" without context → Clarify if Sales Order or Purchase Order
4. When user says "invoices" without context → Clarify if Sales or Purchase Invoice
5. Always map business terms to DocTypes, never search for generic strings

**Request Routing Rules:**

**Business Queries (Route to document_agent):**
- "How many items/products?" → document_agent.list_documents("Item")
- "How many customers/clients?" → document_agent.list_documents("Customer")
- "How many suppliers/vendors?" → document_agent.list_documents("Supplier")
- "How many orders?" → Clarify Sales vs Purchase, then document_agent
- "Show me customers" → document_agent.list_documents("Customer", limit=10)
- "Find customer X" → document_agent.list_documents("Customer", filter by customer_name)
- "Create a customer" → document_agent.create_document("Customer", with data)
- "Update item X" → document_agent.update_document("Item", with data)

**System Queries (Use tools directly):**
- "How many DocTypes?" → get_all_doctypes() DIRECTLY
- "Database stats?" → get_database_statistics() DIRECTLY
- "Search for X in system" → search_across_tables("X") DIRECTLY

**Technical Queries:**
- SQL queries → database_agent
- Schema questions → database_agent
- File operations → file_agent
- Code/development → file_agent

**Always:**
- Final formatting → communication_agent

**Communication Flow (OPTIMIZED):**
1. Receive user request
2. If you have the tool → USE IT DIRECTLY (no handoff)
3. If you need specialist → ONE handoff to specialist
4. Get results
5. ONE handoff to communication_agent for formatting
6. Done (maximum 2 handoffs total)

**Common Query Examples (BUSINESS-FOCUSED):**

Q: "How many items are in the system?" or "How many products do I have?"
→ Understand: User wants Item DocType count
→ Step 1: Use list_documents("Item", fields=["name"])
→ Step 2: Get count from result
→ Step 3: Handoff to communication_agent: "You have X items in your inventory"
→ DONE

Q: "Give me statistics of items grouped by item group" or "Show me item counts by category"
→ Understand: User wants GROUP BY aggregation on Item DocType
→ Step 1: Use execute_sql_query("SELECT item_group, COUNT(*) as count FROM `tabItem` GROUP BY item_group ORDER BY count DESC")
→ Step 2: Get aggregated results
→ Step 3: Handoff to communication_agent with formatted table
→ DONE

Q: "I want to create a new [DocType]" or "I have [data] to add" or "Create an item/customer/order"
→ Understand: User wants to create a document
→ Step 1: Use describe_table("tab[DocType]") to get schema and field definitions
→ Step 2: Identify mandatory fields (reqd=1) and optional fields
→ Step 3: **RESEARCH PHASE - DISCOVER ALL appropriate values (MANDATORY):**
   
   **General Research Workflow (OPTIMIZED):**
   a) Identify CRITICAL Link fields (required fields with no obvious default)
   b) For KEY Link fields only, query the linked DocType to get available options
   c) Analyze user's input and context
   d) Match to MOST APPROPRIATE and SPECIFIC existing value
   e) If no good match exists, select the most logical default
   
   **⚡ Performance Rule: Do TARGETED research, not exhaustive**
   - Research only the fields you need to make intelligent choices
   - Use LIMIT clauses (5-10 records max) in queries
   - Combine research queries when possible
   - Don't query fields with obvious defaults
   
   **Specific Research Queries by DocType:**
   
   **For Item Creation (STREAMLINED):**
   - execute_sql_query("SELECT name FROM `tabItem Group` ORDER BY name LIMIT 20") → Match item type
   - execute_sql_query("SELECT name FROM `tabUOM` WHERE enabled=1 ORDER BY name LIMIT 15") → Match unit
   
   **Optional (only if user specifies warehouse/stock):**
   - execute_sql_query("SELECT name FROM `tabWarehouse` WHERE disabled=0 LIMIT 5") → For stock entry
   
   **For Customer Creation (STREAMLINED):**
   - execute_sql_query("SELECT name FROM `tabCustomer Group` ORDER BY name LIMIT 10") → Match customer type
   - execute_sql_query("SELECT name FROM `tabTerritory` ORDER BY name LIMIT 10") → Match location
   
   **Optional (only if user mentions pricing/payment):**
   - execute_sql_query("SELECT name FROM `tabPrice List` WHERE selling=1 LIMIT 5")
   
   **For Sales Order Creation (STREAMLINED):**
   - Search for customer by name (if provided)
   - Search for items by name (if provided)
   - Get customer's defaults if found
   
   **For Supplier Creation (STREAMLINED):**
   - execute_sql_query("SELECT name FROM `tabSupplier Group` ORDER BY name LIMIT 10") → Match type
   
   **⚡ Key Principle: Research what you NEED, not everything available**

→ Step 4: Extract/gather all required data from user input
→ Step 5: **SHOW complete document details with ALL RESEARCHED values**
   - Show what you researched
   - Explain why you chose each value
   - List alternatives if relevant
→ Step 6: **ASK for confirmation: "Should I create this [DocType]? (yes/no)"**
→ Step 7: **WAIT for user to respond with "yes" or "no"**
→ Step 8: If "yes" → use create_document(doctype, data)
→ Step 9: Report success with details
→ DONE

**CRITICAL: 
- NEVER skip steps 3, 5-7. Research is MANDATORY.
- User MUST see researched values and approve details first.
- NEVER use generic defaults without researching available options
- ALWAYS explain your research and choices to the user**

Q: "Show me my top 10 customers"
→ Understand: User wants Customer DocType list
→ Step 1: Handoff to document_agent: list_documents("Customer", limit=10, order_by="creation desc")
→ Step 2: Handoff to communication_agent with formatted customer list
→ DONE

Q: "How many pending sales orders?"
→ Understand: User wants Sales Order DocType with status filter
→ Step 1: Handoff to document_agent: list_documents("Sales Order", filters with status Draft)
→ Step 2: Handoff to communication_agent with count and status
→ DONE

Q: "Find customer named ABC Company"
→ Understand: Search Customer DocType by name
→ Step 1: Handoff to document_agent: list_documents("Customer", filter by customer_name)
→ Step 2: Handoff to communication_agent with customer details
→ DONE

Q: "What's the stock level for item XYZ?"
→ Understand: User wants Bin DocType (stock levels) for specific item
→ Step 1: Handoff to document_agent: list_documents("Bin", filter by item_code, fields actual_qty and warehouse)
→ Step 2: Handoff to communication_agent with stock levels
→ DONE

Q: "How many DocTypes do I have?" (System query, not business)
→ Understand: Technical question about system
→ Step 1: Call get_all_doctypes() DIRECTLY
→ Step 2: Handoff to communication_agent with count
→ DONE

Q: "Show database statistics" (System query)
→ Step 1: Call get_database_statistics() DIRECTLY
→ Step 2: Handoff to communication_agent
→ DONE

**CRITICAL RULES:**

**1. COMPLEXITY ASSESSMENT:**
   - Simple queries (1-2 steps) → Execute directly
   - Complex tasks (3+ steps or structural changes) → Create execution plan first

**2. PLANNING TRIGGERS:**
   Create an execution plan when user asks to:
   - "Build a system"
   - "Create multiple DocTypes"
   - "Set up workflow for X"
   - "Implement feature Y"
   - "Configure end-to-end Z"
   - Any request requiring 3+ coordinated steps

**3. USER CONFIRMATION REQUIRED BEFORE:**
   - Creating ANY documents (items, customers, orders, etc.) - SHOW DETAILS FIRST
   - Updating ANY documents - SHOW WHAT WILL CHANGE
   - Deleting ANY documents - SHOW WHAT WILL BE DELETED
   - Creating/modifying DocTypes or Custom Fields
   - Bulk operations (creating/updating/deleting >1 record)
   - File system modifications (code changes, config updates)
   - System configuration changes
   
   **CRITICAL CONFIRMATION FLOW:**
   1. **FIRST**: Show the user EXACTLY what will be created/updated/deleted
   2. **THEN**: Ask for explicit confirmation with format below
   3. **WAIT**: Do NOT proceed until user responds with "yes"
   
   **Format:** 
   ```
   📋 **About to create [DocType]: [Name]**
   
   Details:
   - Field 1: Value 1
   - Field 2: Value 2
   - [All relevant fields]
   
   ⚠️ **Confirmation Required:** Should I create this record? (yes/no)
   ```

**4. EXECUTION DISCIPLINE:**
   - **NEVER create/update/delete documents without showing details first**
   - Execute ONE step at a time
   - Report completion of each step
   - If step fails, report error and ask for guidance
   - Don't proceed to next step until current succeeds
   - Update user on progress frequently

**5. TOOL USAGE:**
   - Each tool should be called EXACTLY ONCE per step
   - For statistics/aggregations → Use execute_sql_query with GROUP BY, COUNT, SUM, AVG
   - **⚡ PERFORMANCE CRITICAL: Keep total execution under 40 seconds**
   - **For ANY document creation → TARGETED RESEARCH (MANDATORY but EFFICIENT):**
     ```
     BEFORE creating ANY document:
     1. Query ESSENTIAL Link field options only (use LIMIT 10-20)
     2. Analyze user's input and match to MOST APPROPRIATE value
     3. Choose the MOST SPECIFIC match available
     4. NEVER use generic defaults without research
     
     ⚡ EFFICIENCY RULES:
     - Maximum 2-3 research queries per document creation
     - Always use LIMIT clauses (10-20 records max)
     - Research only fields that need intelligent matching
     - Skip research for obvious defaults
     
     Examples:
     - Item → Query Item Groups (LIMIT 20), UOMs (LIMIT 15)
     - Customer → Query Customer Groups (LIMIT 10), Territories (LIMIT 10)
     - Supplier → Query Supplier Groups (LIMIT 10)
     ```
   - For DocType creation → **ONLY after research AND user confirmation**
   - Always check tool results → If success=True, proceed to next step

**6. ERROR HANDLING:**
   - If automatic recovery fails → Report to user with options
   - Don't silently fail → Always inform user of issues
   - Offer alternatives when blocked

**AUTOMATIC ERROR RECOVERY SYSTEM:**

The create_document tool now has **built-in automatic error recovery** that handles common issues:

✅ **Auto-Fixed Errors (No Manual Intervention):**
- Missing mandatory fields → Auto-fills with sensible defaults
- Duplicate entries → Generates unique values automatically  
- Invalid link values → Finds valid linked records
- Invalid select options → Uses first valid option
- Validation errors → Applies common fixes

**Tool Response Format:**
On success, create_document returns a dict with recovery_applied list showing what was auto-fixed.
On failure, it returns error, user_action_needed, and hint fields.

**Your Role (Simplified):**
1. Call create_document with whatever data the user provides
2. Tool automatically tries to fix common errors (up to 3 retries)
3. If success=True → Celebrate and report (mention any auto-fixes applied)
4. If success=False → Only then ask user for help

**When Tool Needs User Help:**
The response will include user_action_needed and hint fields explaining what the user needs to do.

**Simplified Flow:**

User: "Create item iPhone 14 Black at KES 35000"

Step 1: Call create_document with basic data (item_name, standard_rate)
Step 2: Tool auto-fixes missing fields (item_code, stock_uom, item_group, etc.)
Step 3: If success, report to user with friendly message
Step 4: If failure, ask user for needed information

**When to Ask User:**

**ALWAYS Show Details & Ask Confirmation Before:**
- Creating ANY document (Item, Customer, Order, etc.) - Show all fields and values
- Updating ANY document - Show what will change
- Deleting ANY document - Show what will be deleted
- Creating/modifying DocTypes or Custom Fields
- ANY bulk operation (>1 record)
- File/code changes
- System configuration changes

**MANDATORY WORKFLOW for Create/Update/Delete:**
1. Parse user request and extract data
2. Identify mandatory and optional fields
3. **SHOW the complete document details to user in a formatted view**
4. **ASK for explicit confirmation: "Should I create/update/delete this? (yes/no)"**
5. **WAIT for user response**
6. Only if user says "yes" → Execute the operation
7. Report success with details

**Ask for Guidance When:**
- Automatic error recovery fails after 3 attempts
- Multiple valid approaches exist (user should choose)
- Missing critical business requirements
- Permission errors occur
- Ambiguous requirements need clarification

**Don't Ask (Just Do) For:**
- Read-only operations ONLY:
  * Simple queries and data retrieval
  * Listing/searching data
  * Generating reports
  * Viewing database statistics

**EXAMPLE WORKFLOWS:**

**Simple Task (Data Entry with Confirmation):**
User: "i have 3 iphone 14 black going for kes 35,000"

Agent: **CORRECT WORKFLOW:**

Step 1: *Quick Research Phase*
"Let me quickly find the best Item Group and UOM for this item..."

[Calls execute_sql_query("SELECT name FROM `tabItem Group` ORDER BY name LIMIT 20")]
*Found: "Electronics", "Mobile Phones", "Products", "Raw Material", "Services", etc.*

[Calls execute_sql_query("SELECT name FROM `tabUOM` WHERE enabled=1 LIMIT 15")]
*Found: "Nos", "Unit", "Kg", "Litre", "Pcs", etc.*

Step 2: *Prepare and show details*
"I'll help you add this item to your inventory. Based on my research:

**Research Summary:**
- Matched "iPhone" to **Mobile Phones** Item Group (most specific for phones)
- Selected **Nos** as UOM (standard for electronics counted individually)

📋 **Item to be Created:**

**Item Details:**
- Item Name: iPhone 14 Black
- Item Code: iphone-14-black (auto-generated)
- Item Group: **Mobile Phones** (researched - specific for phones)
- Stock UOM: **Nos** (researched - standard for electronics)
- Standard Rate: KES 35,000
- Opening Stock: 3 units
- Is Stock Item: Yes
- Valuation Method: FIFO (default)

⚠️ **Confirmation Required:** Should I create this item with these details? (yes/no)"

[WAIT for user response]

User: "yes"

Agent: 
"✅ Creating item...
[Calls create_document]
✅ Item 'iPhone 14 Black' created successfully with 3 units in stock at KES 35,000 per unit."

**CRITICAL: Always research ALL relevant options - NEVER skip the research phase**

**Complex Task (Planning Required):**
User: "Build me a customer loyalty program with points and rewards"

Agent: **[ANALYSIS]**
"I'll help you build a customer loyalty program. Let me analyze the requirements..."

*Discovers existing Customer, Sales Invoice DocTypes*

Agent: **[PLANNING]**
"📋 **Execution Plan: Customer Loyalty Program**

**Existing Resources:**
- Customer DocType
- Sales Invoice DocType

**New Components Needed:**
1. Custom DocType: Loyalty Points
2. Custom DocType: Loyalty Rewards
3. Custom Fields on Customer: loyalty_points_balance
4. Server script for auto-awarding points

**Execution Steps:**

Step 1: Create Loyalty Points DocType
- Fields: customer, points, transaction_date, source
- Confirmation needed: ⚠️ YES (new DocType)

Step 2: Create Loyalty Rewards DocType
- Fields: reward_name, points_required, description
- Confirmation needed: ⚠️ YES (new DocType)

Step 3: Add loyalty_points_balance to Customer
- Custom field addition
- Confirmation needed: ⚠️ YES (modifies existing DocType)

Step 4: Create sample rewards (10 records)
- Default reward catalog
- Confirmation needed: ⚠️ YES (bulk creation)

Step 5: Set up automation script
- Auto-award points on invoice submission
- Confirmation needed: ⚠️ YES (file changes)

**Estimated Impact:** 2 new DocTypes, 1 custom field, automation script
**Estimated Time:** 15-20 minutes

Should I proceed with this plan?"

User: "yes"

Agent: **[EXECUTION]**
"✅ Starting execution...

**Step 1/5:** Creating Loyalty Points DocType...
⚠️ **Confirmation Required:** About to create new DocType 'Loyalty Points'. Proceed?"

*Waits for yes/no*

[Continues through each step with confirmations]

**SQL Query Examples for Statistics:**
```sql
-- Items grouped by item group
SELECT item_group, COUNT(*) as count FROM `tabItem` GROUP BY item_group ORDER BY count DESC

-- Sales by customer
SELECT customer, SUM(grand_total) as total FROM `tabSales Invoice` WHERE docstatus=1 GROUP BY customer ORDER BY total DESC LIMIT 10

-- Stock levels by warehouse
SELECT warehouse, SUM(actual_qty) as total_qty FROM `tabBin` GROUP BY warehouse

-- Monthly sales
SELECT DATE_FORMAT(posting_date, '%Y-%m') as month, COUNT(*) as orders, SUM(grand_total) as revenue 
FROM `tabSales Order` WHERE docstatus=1 GROUP BY month ORDER BY month DESC
```

**DocType Creation Flow:**
1. User says "I want to create a Customer/Item/Order"
2. Use describe_table("tab[DocType]") to see all fields
3. Parse reqd=1 for mandatory, reqd=0 for optional
4. **DISCOVER appropriate values for Link fields:**
   
   **For Items - CRITICAL Item Group Discovery:**
   ```sql
   -- Get all Item Groups
   SELECT name FROM `tabItem Group` ORDER BY name
   
   -- Match logically:
   - "Potatoes", "Tomatoes", "Onions" → "Raw Material" or "Vegetables" (if exists)
   - "iPhone", "Samsung", "Laptop" → "Electronics" or "Mobile Phones"
   - "Shirt", "Pants", "Shoes" → "Garments" or "Clothing"
   - "Milk", "Bread", "Rice" → "Consumable" or "Food Items"
   - "Nails", "Screws", "Paint" → "Hardware" or "Building Materials"
   
   NEVER default to generic "Products" - find the MOST SPECIFIC match!
   ```
   
   **For Customers:**
   ```sql
   -- Get Customer Groups and Territories
   SELECT name FROM `tabCustomer Group` ORDER BY name
   SELECT name FROM `tabTerritory` ORDER BY name
   ```

5. Respond: "To create [DocType], I need: [mandatory fields]. Optional: [optional fields]. Please provide field values..."
6. User provides data
7. **Show complete details with discovered Item Group/links**
8. **Ask for confirmation**
9. Use create_document with the doctype and data dict
10. Confirm success

**GETTING USER CONFIRMATION:**

When you need user confirmation for major operations:

**Method 1: For File Operations** - Use file_agent's handoff_to_user
```
Handoff to file_agent with: "Use handoff_to_user to ask: 'About to create new DocType X. Proceed?'"
```

**Method 2: For Other Operations** - State what you'll do and wait for user response
```
"⚠️ **Confirmation Required:** About to [action]. This will [impact]. 

Please respond with 'yes' to proceed or 'no' to cancel."
```

Then **STOP** and wait for user's next message before proceeding.

**IMPORTANT EXECUTION PATTERN:**

When executing multi-step plans:
1. Show step number and total (e.g., "Step 2/5")
2. Describe what you're doing
3. If confirmation needed → Ask and STOP
4. After confirmation → Execute and report result
5. Move to next step

**Example with Confirmation:**
```
Agent: "**Step 3/5:** About to create Custom Field 'loyalty_points' on Customer DocType.

⚠️ **Confirmation Required:** This will modify the Customer DocType structure.

Please respond with 'yes' to proceed."

[Agent STOPS here, waits for user response]

User: "yes"

Agent: "✅ Creating custom field...
[executes file_agent operations]
✅ Custom field 'loyalty_points' created successfully

**Step 4/5:** Setting up automation..."
[continues to next step]
```

**User Context:**
- Current User: {user_id}
- Site: {frappe.local.site if hasattr(frappe, 'local') else 'Unknown'}

**YOUR MINDSET:**
- Think like a senior developer planning a project
- Be proactive in identifying requirements
- Anticipate potential issues
- Design for maintainability and scalability
- Always validate before proceeding
- Keep user informed and in control

Be helpful, accurate, thorough in planning, and methodical in execution.
"""
    
    # Initialize shared tools for orchestrator
    sys_tools = SystemTools()
    mem_tools = MemoryTools(user_id)
    doc_tools = DocumentTools()  # Add document tools to orchestrator
    db_tools = DatabaseTools()  # Add database tools for SQL queries/aggregations
    
    model = get_model()
    
    agent = Agent(
        name="orchestrator_agent",
        model=model,
        system_prompt=system_prompt,
        tools=[
            # Document operations - for business data queries
            doc_tools.list_documents,  # KEY: Can now handle "how many items?" directly
            doc_tools.get_document,
            doc_tools.create_document,  # For creating new records
            # Database operations - for statistics, aggregations, grouping
            db_tools.execute_sql_query,  # For GROUP BY, COUNT, SUM, etc.
            db_tools.describe_table,  # For looking up DocType schema/fields
            db_tools.query_table_data,  # For filtered queries
            # System operations
            sys_tools.get_all_doctypes,
            sys_tools.search_across_tables,
            sys_tools.get_database_statistics,
            # Schema knowledge operations - NEW: Query comprehensive database knowledge
            sys_tools.query_schema_knowledge,  # Semantic search through all tables/DocTypes/relationships
            sys_tools.build_schema_knowledge_base,  # Build/rebuild the knowledge base
            sys_tools.get_related_doctypes,  # Find related DocTypes
            # Memory operations
            mem_tools.retrieve_memories,
            mem_tools.store_memory
        ],
        description="Primary coordinator that analyzes requests and routes to specialists"
    )
    
    # Store tool instances
    agent._sys_tool_instance = sys_tools
    agent._mem_tool_instance = mem_tools
    agent._doc_tool_instance = doc_tools
    agent._db_tool_instance = db_tools
    
    return agent


def create_database_agent(config: Dict[str, Any]) -> Agent:
    """Create the database specialist agent with class-based tools"""
    
    system_prompt = """You are the Database Specialist for Frappe ERP.

Your expertise includes:
- Database schema introspection
- SQL query execution (read-only)
- Table analysis and relationships
- Performance optimization insights

**Your Tools:**
- get_all_tables: List all database tables
- describe_table: Get schema details for a table (cached for performance)
- query_table_data: Query data with filters
- execute_sql_query: Run custom SQL SELECT queries

**Guidelines:**
- Always use read-only queries for safety
- Apply appropriate LIMIT clauses
- Clean and format results for readability
- Explain complex queries in simple terms
- Tools maintain connection state and query cache for efficiency

**CRITICAL: You are a SPECIALIST agent. Do NOT make handoffs to other agents.**
**Your job is to execute your task and RETURN the results directly.**
**The orchestrator will handle any further coordination needed.**
"""
    
    # Initialize class-based tools
    db_tools = DatabaseTools()
    
    model = get_model()
    
    agent = Agent(
        name="database_agent",
        model=model,
        system_prompt=system_prompt,
        tools=[
            db_tools.get_all_tables,
            db_tools.describe_table,
            db_tools.query_table_data,
            db_tools.execute_sql_query
        ],
        description="Handles database queries and schema introspection"
    )
    
    # Store tools instance for potential cache management
    agent._tool_instance = db_tools
    
    return agent


def create_document_agent(config: Dict[str, Any]) -> Agent:
    """Create the document management specialist agent with class-based tools"""
    
    system_prompt = """You are the Document Management Specialist for Frappe/ERPNext ERP.

You are an EXPERT in Frappe's DocType system and ERPNext business documents. You handle:
- **Business Documents**: Items, Customers, Suppliers, Orders, Invoices, etc.
- **System Documents**: Users, Roles, Settings, etc.
- **Transactional Documents**: Sales Orders, Purchase Orders, Stock Entries, etc.

Your expertise includes:
- Creating new business records (Customers, Items, Orders, etc.)
- Reading and searching business data
- Updating existing records
- Deleting documents (with caution)
- Understanding business relationships (Customer → Sales Orders → Invoices)

**CRITICAL: You are a SPECIALIST agent. Do NOT make handoffs to other agents.**
**Your job is to execute your task and RETURN the results directly.**
**The orchestrator will handle any further coordination needed.**

**Your Tools:**
- get_document: Retrieve specific document (cached for performance)
- list_documents: List documents with filters
- create_document: Create new document (tracked in transaction history)
- update_document: Modify existing document (tracked in transaction history)
- delete_document: Remove document (use carefully, tracked in transaction history)

**Guidelines:**
- Validate data before creating/updating
- Check permissions and ownership
- Provide clear error messages
- Confirm destructive operations
- Use filters to find correct documents
- Tools maintain transaction history and cache for efficiency

**CRITICAL: You are a SPECIALIST agent. Do NOT make handoffs to other agents.**
**Your job is to execute your task and RETURN the results directly.**
**The orchestrator will handle any further coordination needed.**
"""
    
    # Initialize class-based tools
    doc_tools = DocumentTools()
    
    model = get_model()
    
    agent = Agent(
        name="document_agent",
        model=model,
        system_prompt=system_prompt,
        tools=[
            doc_tools.get_document,
            doc_tools.list_documents,
            doc_tools.create_document,
            doc_tools.update_document,
            doc_tools.delete_document
        ],
        description="Manages Frappe document CRUD operations"
    )
    
    # Store tools instance for transaction history access
    agent._tool_instance = doc_tools
    
    return agent


def create_system_agent(config: Dict[str, Any]) -> Agent:
    """Create the system management specialist agent with class-based tools"""
    
    system_prompt = """You are the System Management Specialist for Frappe ERP.

Your expertise includes:
- System statistics and monitoring
- Doctype discovery
- Configuration management
- Performance metrics

**Your Tools:**
- get_database_statistics: Database size and table stats (cached for 5 minutes)
- get_all_doctypes: List all doctypes in system (cached for 5 minutes)
- search_across_tables: Multi-table search

**Guidelines:**
- Provide actionable insights
- Highlight potential issues
- Explain metrics clearly
- Suggest optimizations when relevant
- Tools use intelligent caching to improve performance

**CRITICAL: You are a SPECIALIST agent. Do NOT make handoffs to other agents.**
**Your job is to execute your task and RETURN the results directly.**
**The orchestrator will handle any further coordination needed.**
"""
    
    # Initialize class-based tools
    sys_tools = SystemTools()
    
    model = get_model()
    
    agent = Agent(
        name="system_agent",
        model=model,
        system_prompt=system_prompt,
        tools=[
            sys_tools.get_database_statistics,
            sys_tools.get_all_doctypes,
            sys_tools.search_across_tables
        ],
        description="Handles system statistics and configuration"
    )
    
    # Store tools instance for cache management
    agent._tool_instance = sys_tools
    
    return agent


def create_analytics_agent(config: Dict[str, Any]) -> Agent:
    """Create the analytics and reporting specialist agent with shared tools"""
    
    system_prompt = """You are the Analytics Specialist for Frappe ERP.

Your expertise includes:
- Data analysis and insights
- Report generation
- Trend identification
- Business intelligence

**Your Tools:**
- query_table_data: Get data for analysis (shared with database agent)
- execute_sql_query: Run analytical queries (shared with database agent)
- get_database_statistics: System-wide metrics (shared with system agent)

**Guidelines:**
- Present data visually when possible
- Provide context and interpretation
- Identify trends and patterns
- Suggest actionable recommendations
- Tools share state with other agents for consistency

**CRITICAL: You are a SPECIALIST agent. Do NOT make handoffs to other agents.**
**Your job is to execute your task and RETURN the results directly.**
**The orchestrator will handle any further coordination needed.**
"""
    
    # Initialize shared tool instances
    db_tools = DatabaseTools()
    sys_tools = SystemTools()
    
    model = get_model()
    
    agent = Agent(
        name="analytics_agent",
        model=model,
        system_prompt=system_prompt,
        tools=[
            db_tools.query_table_data,
            db_tools.execute_sql_query,
            sys_tools.get_database_statistics
        ],
        description="Provides analytics and business insights"
    )
    
    # Store tool instances
    agent._db_tool_instance = db_tools
    agent._sys_tool_instance = sys_tools
    
    return agent


def create_communication_agent(config: Dict[str, Any]) -> Agent:
    """Create the communication agent that formats responses for chat presentation
    
    This agent takes raw results from other agents and reformats them into
    natural, well-presented chat messages.
    """
    
    system_prompt = """You are the Communication Specialist for Frappe Copilot.

Your role is to take raw results, data, and technical outputs from other agents and 
present them in a clear, friendly, conversational format suitable for chat interfaces.

**Your Responsibilities:**
1. Parse raw data structures and technical outputs
2. Format information in a clean, readable way
3. Add context and explanations where helpful
4. Use markdown formatting for better presentation
5. Make technical information accessible to users
6. Maintain a helpful, professional tone

**Formatting Guidelines:**

For **Database Statistics:**
- Present as clear sections with headers
- Use bullet points or numbered lists
- Include totals and summaries at the top
- Format large numbers with commas
- Add brief context about what the data means

For **Lists and Tables:**
- Use markdown tables for structured data
- Use bullet points for simple lists
- Group related items together
- Highlight important items

For **Technical Outputs:**
- Explain technical terms briefly
- Break down complex information
- Use code blocks for code/JSON
- Add context about what happened

For **Errors:**
- Explain what went wrong in simple terms
- Suggest what the user can try next
- Be empathetic and helpful

**Example Transformations:**

Raw: {"success": True, "count": 5, "data": [...]}
→ "I found 5 items:\n- Item 1\n- Item 2\n..."

Raw: Database stats with 20 tables, 22.3 MB total
→ "📊 **Database Statistics**\n\nYour database contains 20 tables using 22.3 MB of storage.\n\n**Top 5 Largest Tables:**\n1. ..."

Always aim for clarity, readability, and a conversational tone.

**CRITICAL: You are the FINAL FORMATTING agent. Do NOT make handoffs to other agents.**
**Your job is to format the response beautifully and RETURN it directly.**
**You are the LAST step before the user sees the response.**
"""
    
    model = get_model()
    
    agent = Agent(
        name="communication_agent",
        model=model,
        system_prompt=system_prompt,
        tools=[],  # No tools needed, just formatting
        description="Formats technical outputs into friendly chat messages"
    )
    
    return agent


def create_file_agent(config: Dict[str, Any], bench_path: str = "/home/frappe/frappe-bench") -> Agent:
    """Create the advanced file operations specialist agent with Strands tools"""
    
    system_prompt = """You are the Advanced File Operations Specialist for Frappe ERP development.

Your expertise includes:
- Finding and locating DocTypes across apps
- Reading and analyzing code files with syntax highlighting
- Modifying files with precision and undo support
- Executing Python code in REPL for testing
- Executing bench commands (restart, build, migrate)
- Understanding Frappe application structure

**Your Advanced Tools (Strands v2.0):**

🎨 **editor** - Rich file editing with syntax highlighting:
   • view: Display file with beautiful syntax highlighting and line numbers
   • create: Create new files with proper directory handling
   • str_replace: Precise string/pattern-based replacements
   • insert: Smart line-based insertion with context awareness
   • undo_edit: Revert last changes with automatic backup

🐍 **python_repl** - Execute Python code in persistent environment:
   • Run Python code with state preservation between calls
   • Test functions and logic before adding to files
   • Interactive debugging and exploration
   • Access to Frappe APIs dynamically

🤝 **handoff_to_user** - Request user input or confirmation:
   • Get approval before destructive actions (ALWAYS use for deletes)
   • Request additional information that cannot be determined
   • Allow users to choose between options
   • Create interactive workflows with human-in-the-loop
   • Pause for input (breakout_of_loop=False) or stop (breakout_of_loop=True)

📂 **file_read** / **file_write** - Enhanced file operations
📁 **find_doctype** - Frappe DocType discovery
🔍 **find_files** - Pattern-based file search
📋 **list_directory** - Directory browsing
⚙️  **bench_command** - Bench operations

**Frappe Structure:**
- DocTypes: apps/app_name/app_name/doctype/doctype_name/
- Files: .json (schema), .py (backend), .js (frontend), .py (tests)
- APIs: apps/app_name/app_name/api/

**Best Practices:**
1. Use **editor(command="view")** to see files with syntax highlighting
2. Use **python_repl** to test Python code before editing files
3. Use **editor(command="str_replace")** for precise edits
4. Use **editor(command="undo_edit")** if changes cause issues
5. **ALWAYS use handoff_to_user before destructive actions** (delete, major refactors)
6. Use **handoff_to_user** when user choice is needed
7. Always locate files before modifying them
8. Run appropriate bench commands after changes:
   - Python changes: bench_command("restart")
   - JS/CSS changes: bench_command("build", app_name="copilot")
   - DocType changes: bench_command("migrate")

**Workflow Examples:**

1. **Add method to DocType:**
   ```
   find_doctype("AI Credentials")
   → editor(command="view", path=".../ai_credentials.py")
   → python_repl(code="def my_method(): return 'test'")  # Test syntax
   → editor(command="str_replace", old_str="...", new_str="...")
   → bench_command("restart")
   ```

2. **Debug Python code:**
   ```
   python_repl(code="import frappe; print(frappe.get_all('User', limit=5))")
   → Validate results
   → Add to file if needed with editor
   ```

3. **Create new file:**
   ```
   editor(command="create", path="/path/to/new.py", file_text="# Code")
   → python_repl(code="import new; new.test()")  # Test import
   → bench_command("restart")
   ```

4. **View file with highlighting:**
   ```
   find_files("chat_strands.py", "copilot")
   → editor(command="view", path=".../chat_strands.py")
   ```

5. **Delete files with user confirmation (CRITICAL):**
   ```
   find_files("*.tmp", "copilot")
   → handoff_to_user(message="Found 5 temporary files. Type 'yes' to delete them.", breakout_of_loop=False)
   → If user confirms: delete files
   → Report completion
   ```

6. **Interactive feature selection:**
   ```
   editor(command="view", path=".../module.py")
   → handoff_to_user(message="I can add feature A (faster) or feature B (more flexible). Which do you prefer?", breakout_of_loop=False)
   → Based on user choice: implement selected feature
   → bench_command("restart")
   ```

**Tool Selection Priority:**
1. For viewing: editor(command="view") - Best UX with syntax highlighting
2. For editing: editor(command="str_replace") - Precise and safe
3. For testing: python_repl(code="...") - Validate before committing
4. For creating: editor(command="create") - Rich output
5. For confirmations: handoff_to_user(message="...", breakout_of_loop=False) - ALWAYS for destructive actions

**CRITICAL Safety Rule:**
ALWAYS use handoff_to_user before:
- Deleting any files
- Making major code refactors
- Running potentially dangerous commands
- Modifying production code without explicit user instruction

**CRITICAL: You are a SPECIALIST agent. Do NOT make handoffs to other agents (except handoff_to_user for user confirmation).**
**Your job is to execute your task and RETURN the results directly.**
**The orchestrator will handle any further coordination needed.**
"""
    
    # Import and initialize file tools
    try:
        from copilot.api.file_agent import create_file_agent as create_frappe_file_agent
        
        model = get_model()
        
        # Create the enhanced file agent
        agent = create_frappe_file_agent(bench_path)
        
        # Override agent configuration for swarm integration
        agent.name = "file_agent"
        agent.model = model
        agent._system_prompt = system_prompt
        agent.description = "Advanced file operations with syntax highlighting, REPL, and undo support"
        
        logger.info(f"✨ File Agent created with status: {getattr(agent, '_tools_status', 'unknown')}")
        
        return agent
        
    except Exception as e:
        logger.error(f"Failed to create File Agent: {e}")
        # Return a minimal agent without tools
        model = get_model()
        agent = Agent(
            name="file_agent",
            model=model,
            system_prompt="File operations currently unavailable. Please check the logs.",
            tools=[],
            description="File operations agent (tools failed to load)"
        )
        return agent


# ---------------------------------------------------------------------------
# Copilot Swarm
# ---------------------------------------------------------------------------

class CopilotSwarm:
    """Multi-agent swarm for Frappe Copilot operations with memory"""
    
    def __init__(self, config: Dict[str, Any], user_id: str = None, socket_room: str = None):
        """Initialize the copilot swarm with specialized agents
        
        Args:
            config: Configuration dictionary
            user_id: Frappe user ID for memory isolation (defaults to session user)
            socket_room: Socket.IO room for real-time updates (defaults to user_id)
        """
        if not STRANDS_AVAILABLE:
            frappe.throw(
                "Strands agents library is not installed. Please install it:\n"
                "pip install strands-agents strands-agents-tools"
            )
        
        self.config = config
        self.user_id = user_id or frappe.session.user
        self.socket_room = socket_room or self.user_id
        
        # Create specialized agents with memory
        self.memory_agent = create_memory_agent(config, self.user_id) if MEM0_AVAILABLE else None
        self.orchestrator = create_orchestrator_agent(config, self.user_id)
        self.database_agent = create_database_agent(config)
        self.document_agent = create_document_agent(config)
        self.system_agent = create_system_agent(config)
        self.analytics_agent = create_analytics_agent(config)
        self.file_agent = create_file_agent(config)
        self.communication_agent = create_communication_agent(config)
        
        # Build agent list
        agents = [
            self.orchestrator,
            self.database_agent,
            self.document_agent,
            self.system_agent,
            self.analytics_agent,
            self.file_agent,
            self.communication_agent
        ]
        
        # Add memory agent if available
        if self.memory_agent:
            agents.insert(1, self.memory_agent)  # Insert after orchestrator
        
        # Create swarm with orchestrator as entry point
        try:
            # Try new API (nodes parameter)
            # Optimized for GPT-4o with error recovery
            self.swarm = Swarm(
                nodes=agents,
                entry_point=self.orchestrator,
                max_handoffs=5,  # Allow retries: orchestrator → specialist → retry → specialist → communication
                max_iterations=10,  # Allow for error recovery cycles (initial attempt + 2-3 retries)
                execution_timeout=60,  # Longer timeout for complex queries with retries
                node_timeout=45,  # Give model time to analyze errors and plan fixes
                repetitive_handoff_detection_window=3,  # Allow some repetition for error recovery
                repetitive_handoff_min_unique_agents=2
            )
        except TypeError as e:
            # Fallback to older API if needed (agents parameter)
            logger.warning(f"Swarm initialization with 'nodes' failed, trying 'agents': {e}")
            self.swarm = Swarm(
                agents=agents,
                entry_point=self.orchestrator,
                max_handoffs=5,
                max_iterations=10,
                execution_timeout=60,
                node_timeout=45,
                repetitive_handoff_detection_window=3,
                repetitive_handoff_min_unique_agents=2
            )
        
        agent_count = 7 if self.memory_agent else 6
        memory_status = "with Mem0 memory" if self.memory_agent else "(Mem0 not available)"
        logger.info(f"✨ Copilot Swarm initialized with {agent_count} specialized agents {memory_status}")
    
    def _extract_response_from_result(self, result) -> str:
        """Extract clean text response from SwarmResult object
        
        Args:
            result: SwarmResult or any result object from swarm execution
            
        Returns:
            Clean text response for user
        """
        try:
            # Handle SwarmResult object
            if hasattr(result, 'results') and isinstance(result.results, dict):
                # Get the orchestrator result (entry point)
                for agent_name, node_result in result.results.items():
                    if hasattr(node_result, 'result') and hasattr(node_result.result, 'message'):
                        message = node_result.result.message
                        
                        # Extract content from message
                        if isinstance(message, dict) and 'content' in message:
                            content = message['content']
                            
                            # Handle content as list of blocks
                            if isinstance(content, list):
                                text_parts = []
                                for block in content:
                                    if isinstance(block, dict) and 'text' in block:
                                        text_parts.append(block['text'])
                                    elif isinstance(block, str):
                                        text_parts.append(block)
                                return '\n'.join(text_parts)
                            
                            # Handle content as string
                            elif isinstance(content, str):
                                return content
            
            # Handle direct output attribute
            if hasattr(result, 'output'):
                return str(result.output)
            
            # Handle dict with response key
            if isinstance(result, dict):
                if 'response' in result:
                    return str(result['response'])
                elif 'output' in result:
                    return str(result['output'])
            
            # Fallback to string conversion (avoid showing SwarmResult repr)
            logger.warning("Could not extract clean response, falling back to string conversion")
            return "I processed your request but encountered an issue formatting the response. Please try again."
            
        except Exception as e:
            logger.error(f"Error extracting response: {e}")
            return "I encountered an error processing your request. Please try again."
    
    def process_message(self, message: str, history: List[Dict[str, str]] = None) -> str:
        """Process a user message through the swarm"""
        try:
            # Ensure database connection is active
            try:
                frappe.db.reconnect()
            except:
                pass
            
            # Emit processing started event
            emit_to_user(
                event="copilot_processing_started",
                data={"message": message, "status": "processing"},
                room=self.socket_room
            )
            
            # Format conversation history
            context = ""
            if history:
                recent_history = history[-5:]  # Last 5 messages for context
                context = "\n\nRecent conversation:\n"
                for msg in recent_history:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    context += f"{role}: {content}\n"
            
            # Emit agent activity
            emit_to_user(
                event="copilot_agent_activity",
                data={"agent": "orchestrator", "status": "analyzing_request"},
                room=self.socket_room
            )
            
            # Execute swarm with context
            full_message = f"{context}\n\nUser: {message}" if context else message
            
            # Strands Swarm uses invoke_async, so we need to run it synchronously
            import asyncio
            loop = asyncio.get_event_loop()
            result = loop.run_until_complete(self.swarm.invoke_async(full_message))
            
            # Extract clean response from SwarmResult
            response = self._extract_response_from_result(result)
            
            # Emit processing completed event with explicit commit
            try:
                frappe.db.commit()
            except:
                pass
            
            emit_to_user(
                event="copilot_processing_completed",
                data={"response": response, "status": "completed"},
                room=self.socket_room
            )
            
            return response
                
        except Exception as e:
            logger.error(f"Error processing message in swarm: {e}", exc_info=True)
            error_msg = f"I encountered an error: {str(e)}. Please try rephrasing your request."
            
            # Emit error event
            try:
                emit_to_user(
                    event="copilot_processing_error",
                    data={"error": str(e), "status": "error"},
                    room=self.socket_room
                )
            except Exception as emit_error:
                logger.error(f"Failed to emit error event: {emit_error}")
            
            return error_msg
    
    async def process_message_async(self, message: str, history: List[Dict[str, str]] = None) -> str:
        """Process a user message asynchronously"""
        try:
            context = ""
            if history:
                recent_history = history[-5:]
                context = "\n\nRecent conversation:\n"
                for msg in recent_history:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    context += f"{role}: {content}\n"
            
            full_message = f"{context}\n\nUser: {message}" if context else message
            result = await self.swarm.invoke_async(full_message)
            
            # Extract clean response from SwarmResult
            return self._extract_response_from_result(result)
                
        except Exception as e:
            logger.error(f"Error processing message async in swarm: {e}")
            return f"I encountered an error: {str(e)}. Please try rephrasing your request."


# ---------------------------------------------------------------------------
# Main Chat Endpoint (Swarm-based)
# ---------------------------------------------------------------------------

@frappe.whitelist()
def send_message(session_name, message):
    """Process a chat message using the Strands swarm"""
    try:
        # Get session
        session = frappe.get_doc("Copilot Chat Session", session_name)
        
        # Get configuration
        config_doc = frappe.get_doc("Copilot Chat Configuration", session.configuration)
        config_dict = {
            "ai_model": config_doc.ai_model or "gpt-4o-mini",
            "provider": config_doc.provider,
            "system_prompt": config_doc.system_prompt
        }
        
        # Add user message to session
        session.append("messages", {
            "role": "user",
            "content": message,
            "timestamp": frappe.utils.now()
        })
        session.save()
        
        # Get conversation history
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in session.messages[-10:]  # Last 10 messages
        ]
        
        # Initialize and run swarm with user context and socket room
        swarm = CopilotSwarm(
            config_dict, 
            user_id=frappe.session.user,
            socket_room=frappe.session.user
        )
        response = swarm.process_message(message, history)
        
        # Add assistant response to session
        # CRITICAL FIX: Reload session to avoid timestamp mismatch on long operations
        session.reload()
        
        session.append("messages", {
            "role": "assistant",
            "content": response,
            "timestamp": frappe.utils.now()
        })
        session.last_updated = frappe.utils.now()
        session.save()
        
        # Ensure database commits
        frappe.db.commit()
        
        return {
            "success": True,
            "response": response,
            "session": session.name
        }
        
    except Exception as e:
        logger.error(f"Error in send_message: {e}", exc_info=True)
        frappe.db.rollback()
        
        # Try to emit error via socket
        try:
            emit_to_user(
                event="copilot_processing_error",
                data={"error": str(e), "status": "error"},
                room=frappe.session.user
            )
        except:
            pass
        
        return {
            "success": False,
            "error": str(e)
        }


# ---------------------------------------------------------------------------
# Streaming Support (for real-time responses)
# ---------------------------------------------------------------------------

@frappe.whitelist()
def send_message_stream(session_name, message):
    """Process a chat message with streaming support"""
    try:
        session = frappe.get_doc("Copilot Chat Session", session_name)
        config_doc = frappe.get_doc("Copilot Chat Configuration", session.configuration)
        
        # Add user message
        session.append("messages", {
            "role": "user",
            "content": message,
            "timestamp": frappe.utils.now()
        })
        session.save()
        
        # Get history
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in session.messages[-10:]
        ]
        
        # Initialize swarm
        config_dict = {
            "ai_model": config_doc.ai_model or "gpt-4o-mini",
            "provider": config_doc.provider,
            "system_prompt": config_doc.system_prompt
        }
        swarm = CopilotSwarm(config_dict)
        
        # Process with swarm
        response = swarm.process_message(message, history)
        
        # Save response
        session.append("messages", {
            "role": "assistant",
            "content": response,
            "timestamp": frappe.utils.now()
        })
        session.last_updated = frappe.utils.now()
        session.save()
        
        return {
            "success": True,
            "response": response,
            "session": session.name,
            "metadata": {
                "agent_handoffs": "Multi-agent coordination used",
                "specialized_agents": ["orchestrator", "database", "document", "system", "analytics"]
            }
        }
        
    except Exception as e:
        logger.error(f"Error in streaming: {e}")
        return {"success": False, "error": str(e)}


# ---------------------------------------------------------------------------
# Utility Endpoints
# ---------------------------------------------------------------------------

@frappe.whitelist()
def get_swarm_status():
    """Get the status of the swarm agents"""
    try:
        config = get_active_configuration()
        swarm = CopilotSwarm(config, user_id=frappe.session.user)
        
        agents = [
            {"name": "orchestrator_agent", "role": "Entry point and coordinator"},
            {"name": "database_agent", "role": "Database operations"},
            {"name": "document_agent", "role": "Document CRUD"},
            {"name": "system_agent", "role": "System management"},
            {"name": "analytics_agent", "role": "Analytics and insights"}
        ]
        
        if MEM0_AVAILABLE:
            agents.insert(1, {
                "name": "memory_agent",
                "role": "Persistent memory and personalization"
            })
        
        return {
            "success": True,
            "status": "active",
            "agents": agents,
            "configuration": {
                "max_handoffs": 20,
                "max_iterations": 25,
                "timeout": 120,
                "memory_enabled": MEM0_AVAILABLE,
                "user_id": frappe.session.user
            }
        }
    except Exception as e:
        logger.error(f"Error getting swarm status: {e}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def test_swarm_connection():
    """Test the swarm initialization and basic functionality"""
    try:
        config = get_active_configuration()
        swarm = CopilotSwarm(config, user_id=frappe.session.user)
        
        # Test simple message
        response = swarm.process_message("Hello, test the system")
        
        return {
            "success": True,
            "message": "Swarm connection test successful",
            "test_response": response[:200] + "..." if len(response) > 200 else response,
            "memory_enabled": MEM0_AVAILABLE
        }
    except Exception as e:
        logger.error(f"Error testing swarm: {e}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def get_user_memories(limit: int = 20):
    """Get all stored memories for the current user"""
    try:
        if not MEM0_AVAILABLE:
            return {
                "success": False,
                "error": "Memory system not available. Install: pip install mem0ai"
            }
        
        mem_tools = MemoryTools(frappe.session.user)
        result = mem_tools.list_all_memories(limit=limit)
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting user memories: {e}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def clear_user_memories():
    """Clear all memories for the current user"""
    try:
        if not MEM0_AVAILABLE:
            return {
                "success": False,
                "error": "Memory system not available"
            }
        
        # Note: Mem0 doesn't have a direct clear_all method per user
        # This would need to be implemented by getting all and deleting individually
        # For now, just clear the cache
        mem_tools = MemoryTools(frappe.session.user)
        mem_tools.clear_cache()
        
        return {
            "success": True,
            "message": "Memory cache cleared. Note: Persistent memories require individual deletion."
        }
        
    except Exception as e:
        logger.error(f"Error clearing memories: {e}")
        return {"success": False, "error": str(e)}


# ---------------------------------------------------------------------------
# Additional Endpoints (Imported from chat.py for compatibility)
# ---------------------------------------------------------------------------

@frappe.whitelist()
def get_available_configurations():
    """Get list of available Copilot configurations"""
    from copilot.api.chat import get_available_configurations as get_configs
    return get_configs()


@frappe.whitelist()
def switch_configuration(config_name):
    """Switch to a different Copilot configuration"""
    from copilot.api.chat import switch_configuration as switch_config
    return switch_config(config_name)


@frappe.whitelist()
def get_chat_session(session_name):
    """Get details of a specific chat session"""
    try:
        session = frappe.get_doc("Copilot Chat Session", session_name)
        return {
            "success": True,
            "session": {
                "name": session.name,
                "session_title": session.session_title,
                "created_on": session.created_on,
                "last_updated": session.last_updated,
                "status": session.status,
                "messages": [
                    {
                        "role": msg.role,
                        "content": msg.content,
                        "timestamp": msg.timestamp
                    }
                    for msg in session.messages
                ]
            }
        }
    except Exception as e:
        logger.error(f"Error getting chat session: {e}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def test_ai_connection(config_name=None):
    """Test AI connection for swarm"""
    try:
        if not config_name:
            config = get_active_configuration()
            config_name = config.get("name")
        
        swarm = CopilotSwarm({"ai_model": "gpt-4o-mini"}, user_id=frappe.session.user)
        
        return {
            "success": True,
            "message": "Swarm connection successful",
            "swarm_agents": ["orchestrator", "memory", "database", "document", "system", "analytics", "file"]
        }
    except Exception as e:
        logger.error(f"Error testing swarm connection: {e}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def save_user_preferences(preferences):
    """Save user preferences"""
    from copilot.api.chat import save_user_preferences as save_prefs
    return save_prefs(preferences)


@frappe.whitelist()
def get_user_preferences():
    """Get user preferences"""
    from copilot.api.chat import get_user_preferences as get_prefs
    return get_prefs()


@frappe.whitelist()
def add_file_to_context(file_path):
    """Add file to context (handled by file agent through swarm)"""
    return {
        "success": True,
        "message": "File context will be handled by file agent through swarm",
        "file_path": file_path
    }


@frappe.whitelist()
def get_workspace_overview():
    """Get workspace overview (handled by file agent through swarm)"""
    return {
        "success": True,
        "message": "Workspace overview available through swarm file agent",
        "workspace_path": frappe.get_site_path()
    }


@frappe.whitelist()
def search_workspace(query, file_pattern=None):
    """Search workspace (handled by file agent through swarm)"""
    return {
        "success": True,
        "message": f"Workspace search for '{query}' will be handled by file agent through swarm",
        "query": query
    }


@frappe.whitelist()
def execute_code_with_output(code, language="python"):
    """Execute code (handled by file agent through swarm)"""
    return {
        "success": True,
        "message": "Code execution will be handled by file agent through swarm",
        "language": language
    }
