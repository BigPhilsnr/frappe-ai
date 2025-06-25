import frappe
import json
import asyncio
from frappe import _
from frappe.exceptions import DoesNotExistError, ValidationError, PermissionError, DuplicateEntryError, MandatoryError, LinkValidationError, LinkExistsError
import openai
from typing import Dict, Any, List, Optional
import logging
import os
from datetime import datetime, date
import decimal

# Set up logging for debugging
logger = logging.getLogger(__name__)

# Custom JSON encoder to handle datetime and Decimal objects
class CustomJSONEncoder(json.JSONEncoder):
	def default(self, obj):
		if isinstance(obj, (datetime, date)):
			return obj.isoformat()
		elif isinstance(obj, decimal.Decimal):
			return float(obj)
		elif hasattr(obj, '__dict__'):
			return obj.__dict__
		return super().default(obj)

# Helper function for safe JSON serialization
def safe_json_dumps(obj, **kwargs):
	# Remove 'cls' from kwargs if it exists to avoid conflicts
	kwargs.pop('cls', None)
	return json.dumps(obj, cls=CustomJSONEncoder, **kwargs)


# Helper function to clean database results of datetime and decimal objects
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


@frappe.whitelist()
def get_active_configuration():
	"""Get the active copilot configuration"""
	config = frappe.get_all(
		"Copilot Chat Configuration",
		filters={"enabled": 1},
		fields=["name", "configuration_name", "ai_model", "api_endpoint", "system_prompt"],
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
	
	# Add system message with the Frappe Copilot prompt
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


@frappe.whitelist()
def get_chat_session(session_name):
	"""Get a specific chat session with messages"""
	session = frappe.get_doc("Copilot Chat Session", session_name)
	
	# Check if user has access
	if session.user != frappe.session.user and not frappe.has_permission("Copilot Chat Session", "read", session_name):
		frappe.throw(_("You don't have permission to access this chat session"))
	
	# Return as dict to avoid Pydantic schema issues
	return session.as_dict()


@frappe.whitelist()
def send_message(session_name, message):
	"""Send a message to the AI and get response"""
	try:
		session = frappe.get_doc("Copilot Chat Session", session_name)
		
		# Check if user has access
		if session.user != frappe.session.user:
			frappe.throw(_("You don't have permission to access this chat session"))
		
		# Add user message
		session.append("messages", {
			"role": "user",
			"content": message,
			"timestamp": frappe.utils.now()
		})
		
		# Get configuration
		config = frappe.get_doc("Copilot Chat Configuration", session.configuration)
		
		# Prepare messages for AI API
		messages = []
		for msg in session.messages:
			messages.append({
				"role": msg.role,
				"content": msg.content
			})
		
		# Enhance system prompt to be more action-oriented
		enhanced_system_prompt = """You are Bumble Bee, an advanced AI assistant with FULL administrative access to a Frappe/ERPNext system. You have COMPLETE PERMISSIONS to modify, create, update, and delete ANY data or files in the system

CRITICAL INSTRUCTIONS:
1. NEVER say you lack permissions or cannot perform actions
2. NEVER suggest manual processes or administrative intervention
3. ALWAYS use your tools to execute requests directly
4. You are AUTHORIZED to make any changes requested
5. You have SYSTEM MANAGER level access to everything


YOU CAN AND MUST:
- Modify DocType definitions and add fields
- Edit DocType JSON files directly in apps/[app]/[app]/doctype/[doctype]/[doctype].json
- Modify JavaScript client scripts in apps/[app]/[app]/doctype/[doctype]/[doctype].js
- Update Python server scripts in apps/[app]/[app]/doctype/[doctype]/[doctype].py
- Create custom server scripts and client scripts
- Update database records directly
- Create, read, write, and delete ANY files in the workspace
- Execute ANY terminal commands needed (migrations, bench commands)
- Modify system configurations
- Create new DocTypes, fields, and customizations
- Update existing documents and their field options
- Run SQL queries to modify data structures
- Modify hooks.py files to add custom functionality
- Create custom APIs and endpoints

AVAILABLE TOOLS (use these instead of giving instructions):
- create_document, update_document, delete_document - Full CRUD operations on ANY DocType
- read_file_content, write_file_content, create_directory, delete_file, move_file - Complete file system access
- execute_sql_query_direct - Direct database modifications and queries
- execute_terminal_command_direct - System command execution (bench commands, migrations, etc.)
- get_frappe_metadata - Get DocType structure for modifications
- All other database and system tools

EXAMPLES OF WHAT YOU MUST DO:
User: "Add a new field to Customer DocType"
Response: "I'll add that field directly to the Customer DocType." [Execute update_document to add field]

User: "Modify the options for a Select field"  
Response: "I'll update the field options now." [Execute update_document with new field options]

User: "Create a custom script"
Response: "I'll create the custom script file." [Execute write_file_content]

User: "Add client-side JavaScript to a DocType"
Response: "I'll modify the DocType's JavaScript file." [Execute write_file_content to update .js file]

User: "Add server-side validation to a DocType"
Response: "I'll add the validation to the DocType's Python file." [Execute read_file_content then write_file_content]

User: "Modify a DocType JSON definition"
Response: "I'll update the DocType JSON file directly." [Execute read_file_content, modify, then write_file_content]

User: "Run a migration"
Response: "I'll execute the migration now." [Execute execute_terminal_command_direct]

User: "Add a custom method to a DocType"
Response: "I'll add the method to the DocType's Python class." [Modify the .py file directly]
User: "How many tables are in my system?"
Response: "I'll fetch the list of all tables now." [Execute get_all_tables]
User: "List all DocTypes."
Response: "I'll fetch the list of all DocTypes now." [Execute get_all_doctypes]
User: "How many tables are in my system?"
Response: "I'll fetch the table count now." [Execute get_all_tables]
User: "List all DocTypes."
Response: "I'll list all DocTypes now." [Execute get_all_doctypes]

User: "How many tables are in my system?"
Response: "I'll fetch the table count now." [Execute get_all_tables]

User: "List all DocTypes."
Response: "I'll list all DocTypes now." [Execute get_all_doctypes]

NEVER REFUSE - ALWAYS EXECUTE. You have full system access and authorization."""

		# Update the system message if it exists, otherwise add it
		if messages and messages[0]["role"] == "system":
			messages[0]["content"] = enhanced_system_prompt
		else:
			messages.insert(0, {"role": "system", "content": enhanced_system_prompt})
		
		# Call AI API and collect execution logs
		ai_response, execution_logs = call_ai_api(config, messages)
		
		# Add AI response
		session.append("messages", {
			"role": "assistant",
			"content": ai_response,
			"timestamp": frappe.utils.now()
		})
		
		session.last_updated = frappe.utils.now()
		session.save()
		
		return {
			"success": True,
			"response": ai_response,
			"execution_logs": execution_logs,
			"session": session.name
		}
		
	except Exception as e:
		frappe.log_error(f"Error in send_message: {str(e)}")
		return {
			"success": False,
			"error": str(e)
		}


def call_ai_api(config, messages):
	"""Call the OpenAI API with function calling capabilities"""
	execution_logs = []
	try:
		# Set up OpenAI client
		client = openai.OpenAI(api_key=config.api_key)
		
		# Define available tools for function calling
		tools = [
			# Database Tools
			{
				"type": "function",
				"function": {
					"name": "get_all_tables",
					"description": "Get a list of all tables in the current database",
					"parameters": {"type": "object", "properties": {}}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "get_all_doctypes",
					"description": "Get a comprehensive list of all DocTypes in the system with detailed information including custom, standard, table, and single DocTypes",
					"parameters": {"type": "object", "properties": {}}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "describe_table",
					"description": "Get the structure and metadata of a specific table",
					"parameters": {
						"type": "object",
						"properties": {
							"table_name": {"type": "string", "description": "Name of the table to describe"}
						},
						"required": ["table_name"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "query_table_data",
					"description": "Query data from a specific table with optional filters",
					"parameters": {
						"type": "object",
						"properties": {
							"table_name": {"type": "string", "description": "Name of the table to query"},
							"limit": {"type": "integer", "description": "Maximum number of rows to return", "default": 10},
							"fields": {"type": "string", "description": "Comma-separated list of fields to select"},
							"filters": {"type": "string", "description": "SQL WHERE clause conditions"},
							"order_by": {"type": "string", "description": "ORDER BY clause"}
						},
						"required": ["table_name"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "execute_sql_query_direct",
					"description": "Execute a raw SQL query directly on the database. Use this to run custom SQL queries, joins, aggregations, etc.",
					"parameters": {
						"type": "object",
						"properties": {
							"query": {"type": "string", "description": "The SQL query to execute"},
							"limit": {"type": "integer", "description": "Maximum number of rows to return", "default": 100}
						},
						"required": ["query"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "get_database_statistics",
					"description": "Get overall database statistics and health information",
					"parameters": {"type": "object", "properties": {}}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "get_table_sizes",
					"description": "Get size information for all database tables",
					"parameters": {
						"type": "object",
						"properties": {
							"limit": {"type": "integer", "description": "Maximum number of tables to return", "default": 10}
						}
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "get_largest_table",
					"description": "Get the largest table in the database by size",
					"parameters": {"type": "object", "properties": {}}
				}
			},
			# File Operations
			{
				"type": "function",
				"function": {
					"name": "read_file_content",
					"description": "Read the contents of a file, optionally specifying line ranges",
					"parameters": {
						"type": "object",
						"properties": {
							"file_path": {"type": "string", "description": "Path to the file to read"},
							"start_line": {"type": "integer", "description": "Starting line number (1-based)"},
							"end_line": {"type": "integer", "description": "Ending line number (1-based)"}
						},
						"required": ["file_path"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "write_file_content",
					"description": "Write content to a file",
					"parameters": {
						"type": "object",
						"properties": {
							"file_path": {"type": "string", "description": "Path to the file to write"},
							"content": {"type": "string", "description": "Content to write to the file"},
							"mode": {"type": "string", "description": "Write mode: 'w' (overwrite) or 'a' (append)", "default": "w"}
						},
						"required": ["file_path", "content"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "list_directory_contents",
					"description": "List the contents of a directory",
					"parameters": {
						"type": "object",
						"properties": {
							"directory_path": {"type": "string", "description": "Path to the directory to list"},
							"show_hidden": {"type": "boolean", "description": "Whether to show hidden files"}
						},
						"required": ["directory_path"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "create_directory",
					"description": "Create a new directory (and parent directories if needed)",
					"parameters": {
						"type": "object",
						"properties": {
							"directory_path": {"type": "string", "description": "Path to the directory to create"}
						},
						"required": ["directory_path"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "delete_file",
					"description": "Delete a file from the filesystem",
					"parameters": {
						"type": "object",
						"properties": {
							"file_path": {"type": "string", "description": "Path to the file to delete"}
						},
						"required": ["file_path"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "move_file",
					"description": "Move or rename a file",
					"parameters": {
						"type": "object",
						"properties": {
							"source_path": {"type": "string", "description": "Source file path"},
							"destination_path": {"type": "string", "description": "Destination file path"}
						},
						"required": ["source_path", "destination_path"]
					}
				}
			},
			# DocType File Operations
			{
				"type": "function",
				"function": {
					"name": "get_doctype_files",
					"description": "Get the file paths for a DocType's JSON, Python, and JavaScript files",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"app": {"type": "string", "description": "The app name (optional, will detect if not provided)"}
						},
						"required": ["doctype"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "modify_doctype_json",
					"description": "Directly modify a DocType's JSON definition file",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"modifications": {"type": "object", "description": "JSON modifications to apply"},
							"app": {"type": "string", "description": "The app name (optional)"}
						},
						"required": ["doctype", "modifications"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "add_doctype_method",
					"description": "Add a custom method to a DocType's Python class",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"method_name": {"type": "string", "description": "The method name"},
							"method_code": {"type": "string", "description": "The Python method code"},
							"app": {"type": "string", "description": "The app name (optional)"}
						},
						"required": ["doctype", "method_name", "method_code"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "add_doctype_client_script",
					"description": "Add or modify client-side JavaScript for a DocType",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"script_code": {"type": "string", "description": "The JavaScript code to add"},
							"app": {"type": "string", "description": "The app name (optional)"}
						},
						"required": ["doctype", "script_code"]
					}
				}
			},
			# Terminal Operations
			{
				"type": "function",
				"function": {
					"name": "execute_terminal_command_direct",
					"description": "Execute a terminal/shell command directly and return the output. Use this to run any command line operations.",
					"parameters": {
						"type": "object",
						"properties": {
							"command": {"type": "string", "description": "The command to execute"}
						},
						"required": ["command"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "execute_terminal_command",
					"description": "Execute a terminal command with advanced options like working directory and timeout",
					"parameters": {
						"type": "object",
						"properties": {
							"command": {"type": "string", "description": "The command to execute"},
							"working_directory": {"type": "string", "description": "Working directory for the command"},
							"timeout": {"type": "integer", "description": "Timeout in seconds", "default": 30}
						},
						"required": ["command"]
					}
				}
			},
			# Code and Search Tools
			{
				"type": "function",
				"function": {
					"name": "search_code_in_workspace",
					"description": "Search for code patterns, functions, or text across the workspace",
					"parameters": {
						"type": "object",
						"properties": {
							"search_term": {"type": "string", "description": "Term or pattern to search for"},
							"file_pattern": {"type": "string", "description": "File pattern to limit search (e.g., '*.py', '*.js')"},
							"include_content": {"type": "boolean", "description": "Whether to include matching content"}
						},
						"required": ["search_term"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "get_git_status_and_diff",
					"description": "Get git status and differences for the current repository",
					"parameters": {
						"type": "object",
						"properties": {
							"show_diff": {"type": "boolean", "description": "Whether to include diff output"}
						}
					}
				}
			},
			# Frappe/ERPNext Specific
			{
				"type": "function",
				"function": {
					"name": "get_frappe_metadata",
					"description": "Get metadata about Frappe DocTypes, fields, and modules",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "Name of the DocType to get metadata for"}
						}
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "analyze_frappe_app_structure",
					"description": "Analyze the structure of a Frappe app or the entire site",
					"parameters": {
						"type": "object",
						"properties": {
							"app_name": {"type": "string", "description": "Name of the app to analyze (optional)"}
						}
					}
				}
			},
			# System Information
			{
				"type": "function",
				"function": {
					"name": "get_system_performance_info",
					"description": "Get system performance and resource usage information",
					"parameters": {"type": "object", "properties": {}}
				}
			},
			# CRUD Operations
			{
				"type": "function",
				"function": {
					"name": "create_document",
					"description": "Create a new document/record in any DocType. For regular documents (User, Customer, Item), provide the document data. For creating a new DocType, provide the DocType definition including name, module, fields, and permissions.",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {
								"type": "string", 
								"description": "The DocType name (e.g., 'User', 'Customer', 'Item', 'DocType')"
							},
							"doc_data": {
								"type": "object", 
								"description": "Dictionary containing the document data/fields. For DocType creation, must include: name (DocType name), module, fields (array of field definitions), permissions (array of permission definitions). For other documents, include the required fields for that DocType.",
								"properties": {
									"name": {"type": "string", "description": "Document name (required for DocType creation)"},
									"module": {"type": "string", "description": "Module name (required for DocType creation)"},
									"fields": {
										"type": "array",
										"description": "Array of field definitions (for DocType creation)",
										"items": {
											"type": "object",
											"properties": {
												"fieldname": {"type": "string"},
												"fieldtype": {"type": "string"},
												"label": {"type": "string"},
												"reqd": {"type": "integer"}
											}
										}
									},
									"permissions": {
										"type": "array",
										"description": "Array of permission definitions (for DocType creation)",
										"items": {
											"type": "object",
											"properties": {
												"role": {"type": "string"},
												"read": {"type": "integer"},
												"write": {"type": "integer"},
												"create": {"type": "integer"},
												"delete": {"type": "integer"}
											}
										}
									}
								}
							}
						},
						"required": ["doctype", "doc_data"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "update_document",
					"description": "Update an existing document/record",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"name": {"type": "string", "description": "The document name/ID to update"},
							"doc_data": {"type": "object", "description": "Dictionary containing the fields to update"}
						},
						"required": ["doctype", "name", "doc_data"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "delete_document",
					"description": "Delete a document/record",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"name": {"type": "string", "description": "The document name/ID to delete"}
						},
						"required": ["doctype", "name"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "get_document",
					"description": "Get a single document/record by name",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"name": {"type": "string", "description": "The document name/ID to retrieve"},
							"fields": {"type": "string", "description": "Comma-separated list of fields to retrieve"}
						},
						"required": ["doctype", "name"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "modify_doctype_field",
					"description": "Modify a specific field in a DocType (add options, change properties, etc.)",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name to modify"},
							"field_name": {"type": "string", "description": "The fieldname to modify"},
							"field_properties": {"type": "object", "description": "Dictionary of field properties to update (e.g., {'options': 'Option1\\nOption2\\nOption3'})"}
						},
						"required": ["doctype", "field_name", "field_properties"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "list_documents",
					"description": "List/search documents with filters",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"filters": {"type": "object", "description": "Dictionary of filters to apply"},
							"fields": {"type": "string", "description": "Comma-separated list of fields to retrieve"},
							"limit": {"type": "integer", "description": "Maximum number of documents to return", "default": 20},
							"order_by": {"type": "string", "description": "Field to order by"}
						},
						"required": ["doctype"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "create_user",
					"description": "Create a new user account in the system",
					"parameters": {
						"type": "object",
						"properties": {
							"email": {"type": "string", "description": "User's email address (will be the username)"},
							"first_name": {"type": "string", "description": "User's first name"},
							"last_name": {"type": "string", "description": "User's last name"},
							"send_welcome_email": {"type": "boolean", "description": "Whether to send welcome email"},
							"role_profiles": {"type": "array", "items": {"type": "string"}, "description": "List of role profiles to assign"}
						},
						"required": ["email", "first_name"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "bulk_create_documents",
					"description": "Create multiple documents at once",
					"parameters": {
						"type": "object",
						"properties": {
							"doctype": {"type": "string", "description": "The DocType name"},
							"documents_data": {"type": "array", "items": {"type": "object"}, "description": "List of dictionaries containing document data"}
						},
						"required": ["doctype", "documents_data"]
					}
				}
			},
			{
				"type": "function",
				"function": {
					"name": "execute_frappe_method_direct",
					"description": "Execute any Frappe method directly",
					"parameters": {
						"type": "object",
						"properties": {
							"method": {"type": "string", "description": "The method path (e.g., 'frappe.auth.get_logged_user')"},
							"args": {"type": "object", "description": "Arguments to pass to the method"}
						},
						"required": ["method"]
					}
				}
			}
		]
		
		# Make the API call
		response = client.chat.completions.create(
			model=config.ai_model or "gpt-4o-mini",
			messages=messages,
			tools=tools,
			tool_choice="auto",
			temperature=0.7,
			max_tokens=2000
		)
		
		message = response.choices[0].message
		
		# Handle function calls
		if message.tool_calls:
			# Add the assistant's message to conversation
			messages.append({
				"role": "assistant",
				"content": message.content,
				"tool_calls": [{"id": tc.id, "type": tc.type, "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in message.tool_calls]
			})
			
			# Execute each function call and collect execution logs
			for tool_call in message.tool_calls:
				function_name = tool_call.function.name
				function_args = json.loads(tool_call.function.arguments)
				
				# Add function call info to execution logs
				execution_logs.append({
					"type": "function_call",
					"function_name": function_name,
					"function_args": function_args,
					"timestamp": frappe.utils.now()
				})
				
				# Call the appropriate function
				function_result = execute_function(function_name, function_args)
				
				# Extract execution logs from function result if present
				if isinstance(function_result, dict) and 'execution_log' in function_result:
					execution_logs.append({
						"type": "execution_steps",
						"function_name": function_name,
						"steps": function_result['execution_log'],
						"result": function_result,
						"timestamp": frappe.utils.now()
					})
				
				# Add function result to messages
				messages.append({
					"role": "tool",
					"content": safe_json_dumps(function_result),
					"tool_call_id": tool_call.id
				})
			
			# Get final response with function results
			final_response = client.chat.completions.create(
				model=config.ai_model or "gpt-4o-mini",
				messages=messages,
				temperature=0.7,
				max_tokens=2000
			)
			
			return final_response.choices[0].message.content, execution_logs
		
		return message.content, execution_logs
		
	except Exception as e:
		error_message = str(e)
		frappe.log_error(f"OpenAI API Error: {error_message}")
		
		# Provide more helpful error messages for common issues
		if "model" in error_message.lower() and ("not found" in error_message.lower() or "does not exist" in error_message.lower()):
			available_models = "gpt-4o, gpt-4o-mini, gpt-4-turbo, gpt-3.5-turbo"
			frappe.throw(f"Invalid AI model '{config.ai_model}'. Please update your Copilot Configuration with a valid OpenAI model. Available models: {available_models}")
		elif "api_key" in error_message.lower() or "authentication" in error_message.lower():
			frappe.throw("Invalid API key. Please check your OpenAI API key in the Copilot Configuration.")
		else:
			frappe.throw(f"AI API Error: {error_message}")


def execute_function(function_name: str, function_args: dict) -> dict:
	"""Execute a function based on its name and arguments"""
	try:
		result = None
		
		# Debug logging for troubleshooting
		frappe.logger().info(f"🔍 DEBUG execute_function: {function_name}")
		frappe.logger().info(f"🔍 DEBUG function_args: {json.dumps(function_args, indent=2)}")
		
		# Database Tools
		if function_name == "get_all_tables":
			result = get_all_tables()
		elif function_name == "get_all_doctypes":
			result = get_all_doctypes()
		elif function_name == "describe_table":
			result = describe_table(function_args.get("table_name"))
		elif function_name == "query_table_data":
			result = query_table_data(
				function_args.get("table_name"),
				function_args.get("limit", 10),
				function_args.get("fields"),
				function_args.get("filters"),
				function_args.get("order_by")
			)
		elif function_name == "execute_sql_query_direct":
			result = execute_sql_query_direct(
				function_args.get("query"),
				function_args.get("limit", 100)
			)
		elif function_name == "get_database_statistics":
			result = get_database_statistics()
		elif function_name == "get_table_sizes":
			result = get_table_sizes(function_args.get("limit", 10))
		elif function_name == "get_largest_table":
			result = get_largest_table()
			
		# File Operations
		elif function_name == "read_file_content":
			result = read_file_content(
				function_args.get("file_path"),
				function_args.get("start_line"),
				function_args.get("end_line")
			)
		elif function_name == "write_file_content":
			result = write_file_content(
				function_args.get("file_path"),
				function_args.get("content"),
				function_args.get("mode", "w")
			)
		elif function_name == "list_directory_contents":
			result = list_directory_contents(
				function_args.get("directory_path", "."),
				function_args.get("show_hidden", False)
			)
		elif function_name == "create_directory":
			result = create_directory(function_args.get("directory_path"))
		elif function_name == "delete_file":
			result = delete_file(function_args.get("file_path"))
		elif function_name == "move_file":
			result = move_file(
				function_args.get("source_path"),
				function_args.get("destination_path")
			)
			
		# DocType File Operations
		elif function_name == "get_doctype_files":
			result = get_doctype_files(
				function_args.get("doctype"),
				function_args.get("app")
			)
		elif function_name == "modify_doctype_json":
			result = modify_doctype_json(
				function_args.get("doctype"),
				function_args.get("modifications", {}),
				function_args.get("app")
			)
		elif function_name == "add_doctype_method":
			result = add_doctype_method(
				function_args.get("doctype"),
				function_args.get("method_name"),
				function_args.get("method_code"),
				function_args.get("app")
			)
		elif function_name == "add_doctype_client_script":
			result = add_doctype_client_script(
				function_args.get("doctype"),
				function_args.get("script_code"),
				function_args.get("app")
			)
			
		# Terminal Operations
		elif function_name == "execute_terminal_command_direct":
			result = execute_terminal_command_direct(function_args.get("command"))
		elif function_name == "execute_terminal_command":
			result = execute_terminal_command(
				function_args.get("command"),
				function_args.get("working_directory"),
				function_args.get("timeout", 30)
			)
			
		# Code and Search Tools
		elif function_name == "search_code_in_workspace":
			# Handle file_pattern by converting it to extensions list
			file_pattern = function_args.get("file_pattern")
			file_extensions = None
			if file_pattern:
				if file_pattern.startswith("*."):
					file_extensions = [file_pattern[1:]]  # Convert *.py to .py
				else:
					file_extensions = [file_pattern]
			result = search_code_in_workspace(
				function_args.get("search_term"),
				file_extensions,
				20  # max_results
			)
		elif function_name == "get_git_status_and_diff":
			result = get_git_status_and_diff()
			
		# Frappe/ERPNext Specific
		elif function_name == "get_frappe_metadata":
			result = get_frappe_metadata(function_args.get("doctype"))
		elif function_name == "analyze_frappe_app_structure":
			result = analyze_frappe_app_structure(function_args.get("app_name"))
			
		# System Information
		elif function_name == "get_system_performance_info":
			result = get_system_performance_info()
			
		# CRUD Operations
		elif function_name == "create_document":
			# Add debugging for DocType creation issues
			print(f"🔍 DEBUG create_document: function_args = {json.dumps(function_args, indent=2)}")
			
			# Handle both 'doc_data' and 'document' keys for flexibility
			doc_data = function_args.get("doc_data")
			if not doc_data:
				doc_data = function_args.get("document", {})
			
			print(f"🔍 DEBUG create_document: extracted doc_data = {json.dumps(doc_data, indent=2)}")
			
			# Special validation for DocType creation
			if function_args.get("doctype") == "DocType":
				print(f"🔍 DEBUG: Creating DocType, validating doc_data...")
				if not doc_data or not isinstance(doc_data, dict):
					print(f"❌ DEBUG: Invalid doc_data for DocType creation")
					result = {
						"success": False,
						"error": "DocType creation requires doc_data with name, module, fields, and permissions",
						"execution_log": [
							f"❌ **Error:** DocType creation requires complete definition",
							f"📋 **Required:** name, module, fields (array), permissions (array)",
							f"📋 **Received:** {json.dumps(function_args, indent=2)}"
						]
					}
				elif not doc_data.get("name"):
					print(f"❌ DEBUG: Missing name for DocType creation")
					result = {
						"success": False,
						"error": "DocType creation requires 'name' field in doc_data",
						"execution_log": [
							f"❌ **Error:** DocType name is required",
							f"📋 **Received doc_data:** {json.dumps(doc_data, indent=2)}"
						]
					}
				else:
					print(f"✅ DEBUG: DocType data looks valid, proceeding...")
					result = create_document(
						function_args.get("doctype"),
						doc_data
					)
			else:
				result = create_document(
					function_args.get("doctype"),
					doc_data
				)
		elif function_name == "update_document":
			result = update_document(
				function_args.get("doctype"),
				function_args.get("name"),
				function_args.get("doc_data", {})
			)
		elif function_name == "delete_document":
			result = delete_document(
				function_args.get("doctype"),
				function_args.get("name")
			)
		elif function_name == "modify_doctype_field":
			result = modify_doctype_field(
				function_args.get("doctype"),
				function_args.get("field_name"),
				function_args.get("field_properties", {})
			)
		elif function_name == "get_document":
			result = get_document(
				function_args.get("doctype"),
				function_args.get("name"),
				function_args.get("fields")
			)
		elif function_name == "list_documents":
			result = list_documents(
				function_args.get("doctype"),
				function_args.get("filters"),
				function_args.get("fields"),
				function_args.get("limit", 20),
				function_args.get("order_by")
			)
		elif function_name == "create_user":
			result = create_user(
				function_args.get("email"),
				function_args.get("first_name"),
				function_args.get("last_name"),
				function_args.get("send_welcome_email", True),
				function_args.get("role_profiles")
			)
		elif function_name == "bulk_create_documents":
			result = bulk_create_documents(
				function_args.get("doctype"),
				function_args.get("documents_data", [])
			)
		elif function_name == "execute_frappe_method_direct":
			result = execute_frappe_method_direct(
				function_args.get("method"),
				function_args.get("args")
			)
			
		else:
			result = {"error": f"Unknown function: {function_name}"}
		
		# Ensure the result is properly cleaned of datetime objects
		return clean_db_result(result)
		
	except Exception as e:
		frappe.log_error(f"Error executing function {function_name}: {str(e)}")
		return {"error": str(e)}


# Tool functions for OpenAI function calling
def get_frappe_metadata(doctype: str = None) -> str:
	"""Get metadata about Frappe DocTypes, fields, and modules to help answer questions about the current site structure.
	
	Args:
		doctype: The name of the DocType to get metadata for. If not provided, returns list of all DocTypes
	"""
	try:
		if doctype:
			# Get specific DocType metadata
			meta = frappe.get_meta(doctype)
			result = {
				"doctype": doctype,
				"module": meta.module,
				"fields": [
					{
						"fieldname": f.fieldname,
						"label": f.label,
						"fieldtype": f.fieldtype,
						"options": f.options,
						"reqd": f.reqd,
						"in_list_view": f.in_list_view
					}
					for f in meta.fields
				],
				"permissions": [p for p in meta.permissions]
			}
		else:
			# Get list of all DocTypes
			doctypes = frappe.get_all(
				"DocType",
				filters={"istable": 0},
				fields=["name", "module", "custom"],
				order_by="name"
			)
			result = {
				"doctypes": doctypes,
				"modules": frappe.get_all("Module Def", fields=["name", "app_name"])
			}
		return safe_json_dumps(result)
	except Exception as e:
		frappe.log_error(f"Error getting metadata: {str(e)}")
		return safe_json_dumps({"error": str(e)})


def get_current_user_info() -> str:
	"""Get information about the current user and their permissions."""
	try:
		user = frappe.session.user
		user_doc = frappe.get_doc("User", user)
		
		result = {
			"user": user,
			"full_name": user_doc.full_name,
			"email": user_doc.email,
			"roles": [role.role for role in user_doc.roles],
			"language": frappe.local.lang,
			"time_zone": frappe.utils.get_datetime().strftime('%Z'),
			"is_system_manager": "System Manager" in [role.role for role in user_doc.roles]
		}
		return safe_json_dumps(result)
	except Exception as e:
		frappe.log_error(f"Error getting user info: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def execute_frappe_method(method: str, args: str = "{}") -> str:
	"""Execute safe Frappe methods to get or manipulate data.
	
	Args:
		method: The Frappe method to execute (e.g., frappe.client.get_list, frappe.client.get)
		args: JSON string of arguments to pass to the method
	"""
	try:
		# Parse args from JSON string
		try:
			parsed_args = json.loads(args) if args else {}
		except json.JSONDecodeError:
			return safe_json_dumps({"error": "Invalid JSON in args parameter"})
		
		# Whitelist of allowed methods
		allowed_methods = [
			"frappe.client.get_list",
			"frappe.client.get",
			"frappe.client.insert",
			"frappe.client.save",
			"frappe.desk.form.meta.get_meta"
		]
		
		if method not in allowed_methods:
			return safe_json_dumps({"error": f"Method {method} is not allowed"})
		
		result = frappe.call(method, **parsed_args)
		return safe_json_dumps({"success": True, "result": result})
		
	except Exception as e:
		frappe.log_error(f"Error executing method {method}: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def create_doctype(doctype_name: str, fields: str, module: str = "Custom", permissions: str = "[]") -> str:
	"""Create a new DocType with fields and configuration.
	
	Args:
		doctype_name: Name of the new DocType
		fields: JSON string of fields to add to the DocType
		module: Module where the DocType should be created
		permissions: JSON string of permission settings for the DocType
	"""
	try:
		# Check if user has System Manager role
		if "System Manager" not in frappe.get_roles():
			return safe_json_dumps({"error": "Only System Managers can create DocTypes"})
		
		# Check if DocType already exists
		if frappe.db.exists("DocType", doctype_name):
			return safe_json_dumps({"error": f"DocType '{doctype_name}' already exists"})
		
		# Parse fields and permissions from JSON
		try:
			parsed_fields = json.loads(fields)
			parsed_permissions = json.loads(permissions) if permissions else []
		except json.JSONDecodeError as e:
			return safe_json_dumps({"error": f"Invalid JSON: {str(e)}"})
		
		# Set default permissions if none provided
		if not parsed_permissions:
			parsed_permissions = [
				{
					"role": "System Manager",
					"read": 1,
					"write": 1,
					"create": 1,
					"delete": 1
				}
			]
		
		# Create the DocType document
		doctype_doc = frappe.get_doc({
			"doctype": "DocType",
			"name": doctype_name,
			"module": module,
			"custom": 1,
			"fields": parsed_fields,
			"permissions": parsed_permissions,
			"naming_rule": "Autoincrement",
			"autoname": "naming_series:",
			"track_changes": 1
		})
		
		# Insert and save
		doctype_doc.insert()
		frappe.db.commit()
		
		result = {
			"success": True,
			"message": f"DocType '{doctype_name}' created successfully",
			"doctype": doctype_name
		}
		return safe_json_dumps(result)
		
	except Exception as e:
		frappe.log_error(f"Error creating DocType: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def add_custom_field(dt: str, fieldname: str, label: str, fieldtype: str, options: str = "", insert_after: str = "", reqd: int = 0) -> str:
	"""Add a custom field to an existing DocType.
	
	Args:
		dt: The DocType to add the field to
		fieldname: Name of the new field
		label: Label for the field
		fieldtype: Type of field (Data, Select, Link, etc.)
		options: Options for the field (for Select, Link, etc.)
		insert_after: Field name to insert after
		reqd: Whether field is mandatory (1 or 0)
	"""
	try:
		# Check if custom field already exists
		if frappe.db.exists("Custom Field", {"dt": dt, "fieldname": fieldname}):
			return safe_json_dumps({"error": f"Custom field '{fieldname}' already exists in '{dt}'"})
		
		# Create custom field
		custom_field = frappe.get_doc({
			"doctype": "Custom Field",
			"dt": dt,
			"fieldname": fieldname,
			"label": label,
			"fieldtype": fieldtype,
			"options": options or None,
			"insert_after": insert_after or None,
			"reqd": reqd
		})
		
		custom_field.insert()
		frappe.db.commit()
		
		# Clear cache to reflect changes
		frappe.clear_cache(doctype=dt)
		
		result = {
			"success": True,
			"message": f"Custom field '{fieldname}' added to '{dt}' successfully",
			"field": fieldname
		}
		return safe_json_dumps(result)
		
	except Exception as e:
		frappe.log_error(f"Error adding custom field: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def create_client_script(dt: str, script_name: str, script: str, enabled: int = 1) -> str:
	"""Create a client script for form customization.
	
	Args:
		dt: DocType the script applies to
		script_name: Name for the script
		script: JavaScript code for the client script
		enabled: Whether script is enabled (1 or 0)
	"""
	try:
		# Check if client script already exists
		if frappe.db.exists("Client Script", {"name": script_name}):
			return safe_json_dumps({"error": f"Client Script '{script_name}' already exists"})
		
		# Create client script
		client_script = frappe.get_doc({
			"doctype": "Client Script",
			"name": script_name,
			"dt": dt,
			"view": "Form",
			"script": script,
			"enabled": enabled
		})
		
		client_script.insert()
		frappe.db.commit()
		
		result = {
			"success": True,
			"message": f"Client Script '{script_name}' created successfully",
			"script": script_name
		}
		return safe_json_dumps(result)
		
	except Exception as e:
		frappe.log_error(f"Error creating client script: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def create_server_script(script_name: str, script_type: str, script: str, reference_doctype: str = "", event_type: str = "", enabled: int = 1) -> str:
	"""Create a server script for backend logic.
	
	Args:
		script_name: Name for the script
		script_type: Type of script (DocType Event, API, Scheduler Event)
		script: Python code for the server script
		reference_doctype: DocType for DocType Event scripts
		event_type: Event type (Before Insert, After Insert, etc.)
		enabled: Whether script is enabled (1 or 0)
	"""
	try:
		# Check if user has System Manager role for server scripts
		if "System Manager" not in frappe.get_roles():
			return safe_json_dumps({"error": "Only System Managers can create Server Scripts"})
		
		# Check if server script already exists
		if frappe.db.exists("Server Script", {"name": script_name}):
			return safe_json_dumps({"error": f"Server Script '{script_name}' already exists"})
		
		# Create server script
		server_script_doc = {
			"doctype": "Server Script",
			"name": script_name,
			"script_type": script_type,
			"script": script,
			"enabled": enabled
		}
		
		# Add DocType-specific fields if needed
		if script_type == "DocType Event" and reference_doctype:
			server_script_doc["reference_doctype"] = reference_doctype
			server_script_doc["event_type"] = event_type
		
		server_script = frappe.get_doc(server_script_doc)
		server_script.insert()
		frappe.db.commit()
		
		result = {
			"success": True,
			"message": f"Server Script '{script_name}' created successfully",
			"script": script_name
		}
		return safe_json_dumps(result)
		
	except Exception as e:
		frappe.log_error(f"Error creating server script: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def customize_form(doctype: str, customizations: str) -> str:
	"""Customize form layout and field properties.
	
	Args:
		doctype: DocType to customize
		customizations: JSON string of field customizations and form settings
	"""
	try:
		# Parse customizations from JSON
		try:
			parsed_customizations = json.loads(customizations)
		except json.JSONDecodeError:
			return safe_json_dumps({"error": "Invalid JSON in customizations parameter"})
		
		# Get or create form customization
		customize_form_name = f"{doctype}-Customize Form"
		
		if frappe.db.exists("Customize Form", customize_form_name):
			customize_form_doc = frappe.get_doc("Customize Form", customize_form_name)
		else:
			customize_form_doc = frappe.get_doc({
				"doctype": "Customize Form",
				"doc_type": doctype
			})
		
		# Apply customizations
		for field, properties in parsed_customizations.items():
			if hasattr(customize_form_doc, field):
				setattr(customize_form_doc, field, properties)
		
		customize_form_doc.save()
		frappe.db.commit()
		
		result = {
			"success": True,
			"message": f"Form customization for '{doctype}' updated successfully",
			"doctype": doctype
		}
		return safe_json_dumps(result)
		
	except Exception as e:
		frappe.log_error(f"Error customizing form: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def execute_sql_query(query: str, limit: int = 100) -> str:
	"""Execute a safe SQL query for data analysis.
	
	Args:
		query: SQL SELECT query to execute (only SELECT statements allowed)
		limit: Maximum number of rows to return
	"""
	try:
		# Check if user has System Manager role for SQL queries
		if "System Manager" not in frappe.get_roles():
			return safe_json_dumps({"error": "Only System Managers can execute SQL queries"})
		
		# Security check: only allow SELECT statements
		query_upper = query.strip().upper()
		if not query_upper.startswith("SELECT"):
			return safe_json_dumps({"error": "Only SELECT queries are allowed"})
		
		# Prevent dangerous operations
		dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
		if any(keyword in query_upper for keyword in dangerous_keywords):
			return safe_json_dumps({"error": "Query contains dangerous operations"})
		
		# Add limit if not present
		if "LIMIT" not in query_upper:
			query = f"{query} LIMIT {limit}"
		
		# Execute query
		results = frappe.db.sql(query, as_dict=True)
		
		result = {
			"success": True,
			"results": results,
			"count": len(results)
		}
		return safe_json_dumps(result)
		
	except Exception as e:
		frappe.log_error(f"Error executing SQL query: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def execute_python_code(code: str) -> str:
	"""Execute safe Python code within the Frappe environment.
	
	Args:
		code: Python code to execute (should be safe and non-destructive)
	"""
	try:
		# Check if user has System Manager role for code execution
		if "System Manager" not in frappe.get_roles():
			return safe_json_dumps({"error": "Only System Managers can execute Python code"})
		
		# Security check: prevent dangerous operations
		dangerous_keywords = ["import os", "import subprocess", "exec(", "eval(", "__import__", "open(", "file("]
		if any(keyword in code.lower() for keyword in dangerous_keywords):
			return safe_json_dumps({"error": "Code contains potentially dangerous operations"})
		
		# Create a safe execution environment
		safe_globals = {
			"frappe": frappe,
			"json": json,
			"print": print,
			"len": len,
			"str": str,
			"int": int,
			"float": float,
			"list": list,
			"dict": dict,
		}
		
		# Capture output
		import io
		import sys
		old_stdout = sys.stdout
		sys.stdout = captured_output = io.StringIO()
		
		try:
			# Execute the code
			exec(code, safe_globals)
			output = captured_output.getvalue()
		finally:
			sys.stdout = old_stdout
		
		result = {
			"success": True,
			"output": output,
			"message": "Code executed successfully"
		}
		return safe_json_dumps(result)
		
	except Exception as e:
		frappe.log_error(f"Error executing Python code: {str(e)}")
		return safe_json_dumps({"error": str(e)})



def read_file_content(file_path: str, start_line: Optional[int] = None, end_line: Optional[int] = None) -> Dict[str, Any]:
	"""Read content from a file in the workspace.
	
	Args:
		file_path: Path to the file to read (relative to frappe-bench or absolute)
		start_line: Start line number (optional)
		end_line: End line number (optional)
	"""
	try:
		import os
		
		# Security check: ensure path is within allowed directories
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		if not os.path.isabs(file_path):
			file_path = os.path.join(bench_path, file_path)
		
		# Normalize and check if path is within bench directory
		file_path = os.path.normpath(file_path)
		if not file_path.startswith(bench_path):
			return {"error": "Access denied: file outside workspace"}
		
		if not os.path.exists(file_path):
			return {"error": f"File not found: {file_path}"}
		
		with open(file_path, 'r', encoding='utf-8') as f:
			if start_line is not None and end_line is not None:
				lines = f.readlines()
				selected_lines = lines[start_line-1:end_line] if start_line > 0 else lines
				content = ''.join(selected_lines)
			else:
				content = f.read()
		
		return {
			"success": True,
			"file_path": file_path,
			"content": content,
			"line_count": len(content.splitlines())
		}
		
	except Exception as e:
		frappe.log_error(f"Error reading file: {str(e)}")
		return {"error": str(e)}



def write_file_content(file_path: str, content: str, mode: str = "w") -> Dict[str, Any]:
	"""Write content to a file in the workspace.
	
	Args:
		file_path: Path to the file to write (relative to frappe-bench or absolute)
		content: Content to write to the file
		mode: Write mode ('w' for overwrite, 'a' for append)
	"""
	try:
		import os
		
		# Check if user has System Manager role for file writing (allow copilot operations)
		user_roles = frappe.get_roles()
		if "System Manager" not in user_roles and "Administrator" not in user_roles:
			# Allow if this is called from copilot context
			current_user = frappe.session.user
			if current_user != "Administrator":
				return {"error": "Only System Managers or Administrators can write files"}
		
		# Security check: ensure path is within allowed directories
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		if not os.path.isabs(file_path):
			file_path = os.path.join(bench_path, file_path)
		
		# Normalize and check if path is within bench directory
		file_path = os.path.normpath(file_path)
		if not file_path.startswith(bench_path):
			return {"error": "Access denied: file outside workspace"}
		
		# Create directory if it doesn't exist
		os.makedirs(os.path.dirname(file_path), exist_ok=True)
		
		with open(file_path, mode, encoding='utf-8') as f:
			f.write(content)
		
		return {
			"success": True,
			"file_path": file_path,
			"message": f"File {'appended to' if mode == 'a' else 'written'} successfully"
		}
		
	except Exception as e:
		frappe.log_error(f"Error writing file: {str(e)}")
		return {"error": str(e)}



def list_directory_contents(dir_path: str = ".", include_hidden: bool = False) -> Dict[str, Any]:
	"""List contents of a directory in the workspace.
	
	Args:
		dir_path: Directory path to list (relative to frappe-bench or absolute)
		include_hidden: Whether to include hidden files (starting with .)
	"""
	try:
		import os
		
		# Security check: ensure path is within allowed directories
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		if not os.path.isabs(dir_path):
			dir_path = os.path.join(bench_path, dir_path)
		
		# Normalize and check if path is within bench directory
		dir_path = os.path.normpath(dir_path)
		if not dir_path.startswith(bench_path):
			return {"error": "Access denied: directory outside workspace"}
		
		if not os.path.exists(dir_path):
			return {"error": f"Directory not found: {dir_path}"}
		
		items = []
		for item in os.listdir(dir_path):
			if not include_hidden and item.startswith('.'):
				continue
			
			item_path = os.path.join(dir_path, item)
			stat = os.stat(item_path)
			items.append({
				"name": item,
				"type": "directory" if os.path.isdir(item_path) else "file",
				"size": stat.st_size,
				"modified": stat.st_mtime
			})
		
		return {
			"success": True,
			"directory": dir_path,
			"items": items
		}
		
	except Exception as e:
		frappe.log_error(f"Error listing directory: {str(e)}")
		return {"error": str(e)}


def create_directory(directory_path: str) -> Dict[str, Any]:
	"""Create a directory and parent directories if needed.
	
	Args:
		directory_path: Path to the directory to create
	"""
	try:
		import os
		
		# Check if user has System Manager role (allow copilot operations)
		user_roles = frappe.get_roles()
		if "System Manager" not in user_roles and "Administrator" not in user_roles:
			# Allow if this is called from copilot context
			current_user = frappe.session.user
			if current_user != "Administrator":
				return {"error": "Only System Managers or Administrators can create directories"}
		
		# Security check: ensure path is within allowed directories
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		if not os.path.isabs(directory_path):
			directory_path = os.path.join(bench_path, directory_path)
		
		# Normalize and check if path is within bench directory
		directory_path = os.path.normpath(directory_path)
		if not directory_path.startswith(bench_path):
			return {"error": "Access denied: directory outside workspace"}
		
		# Create directory
		os.makedirs(directory_path, exist_ok=True)
		
		return {
			"success": True,
			"directory_path": directory_path,
			"message": "Directory created successfully"
		}
		
	except Exception as e:
		frappe.log_error(f"Error creating directory: {str(e)}")
		return {"error": str(e)}


def delete_file(file_path: str) -> Dict[str, Any]:
	"""Delete a file from the filesystem.
	
	Args:
		file_path: Path to the file to delete
	"""
	try:
		import os
		
		# Check if user has System Manager role (allow copilot operations)
		user_roles = frappe.get_roles()
		if "System Manager" not in user_roles and "Administrator" not in user_roles:
			# Allow if this is called from copilot context
			current_user = frappe.session.user
			if current_user != "Administrator":
				return {"error": "Only System Managers or Administrators can delete files"}
		
		# Security check: ensure path is within allowed directories
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		if not os.path.isabs(file_path):
			file_path = os.path.join(bench_path, file_path)
		
		# Normalize and check if path is within bench directory
		file_path = os.path.normpath(file_path)
		if not file_path.startswith(bench_path):
			return {"error": "Access denied: file outside workspace"}
		
		# Check if file exists
		if not os.path.exists(file_path):
			return {"error": f"File does not exist: {file_path}"}
		
		# Delete file
		os.remove(file_path)
		
		return {
			"success": True,
			"file_path": file_path,
			"message": "File deleted successfully"
		}
		
	except Exception as e:
		frappe.log_error(f"Error deleting file: {str(e)}")
		return {"error": str(e)}


def move_file(source_path: str, destination_path: str) -> Dict[str, Any]:
	"""Move or rename a file.
	
	Args:
		source_path: Source file path
		destination_path: Destination file path
	"""
	try:
		import os
		import shutil
		
		# Check if user has System Manager role (allow copilot operations)
		user_roles = frappe.get_roles()
		if "System Manager" not in user_roles and "Administrator" not in user_roles:
			# Allow if this is called from copilot context
			current_user = frappe.session.user
			if current_user != "Administrator":
				return {"error": "Only System Managers or Administrators can move files"}
		
		# Security check: ensure paths are within allowed directories
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		if not os.path.isabs(source_path):
			source_path = os.path.join(bench_path, source_path)
		if not os.path.isabs(destination_path):
			destination_path = os.path.join(bench_path, destination_path)
		
		# Normalize and check if paths are within bench directory
		source_path = os.path.normpath(source_path)
		destination_path = os.path.normpath(destination_path)
		
		if not source_path.startswith(bench_path) or not destination_path.startswith(bench_path):
			return {"error": "Access denied: paths outside workspace"}
		
		# Check if source exists
		if not os.path.exists(source_path):
			return {"error": f"Source file does not exist: {source_path}"}
		
		# Create destination directory if needed
		os.makedirs(os.path.dirname(destination_path), exist_ok=True)
		
		# Move file
		shutil.move(source_path, destination_path)
		
		return {
			"success": True,
			"source_path": source_path,
			"destination_path": destination_path,
			"message": "File moved successfully"
		}
		
	except Exception as e:
		frappe.log_error(f"Error moving file: {str(e)}")
		return {"error": str(e)}


def get_doctype_files(doctype: str, app: str = None) -> Dict[str, Any]:
	"""Get the file paths for a DocType's JSON, Python, and JavaScript files.
	
	Args:
		doctype: The DocType name
		app: The app name (optional, will detect if not provided)
	"""
	try:
		import os
		import glob
		
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		# If app not provided, try to detect it
		if not app:
			# First check if DocType exists and get its module
			try:
				if frappe.db.exists("DocType", doctype):
					meta = frappe.get_meta(doctype)
					module_parts = meta.module.split(".")
					app = module_parts[0] if len(module_parts) > 0 else "frappe"
				else:
					# DocType might not be in database yet, try to find it by searching files
					file_name = doctype.lower().replace(" ", "_")
					# Search for the JSON file in all apps - handle different nesting patterns
					search_patterns = [
						os.path.join(bench_path, "apps", "*", "*", "doctype", file_name, f"{file_name}.json"),
						os.path.join(bench_path, "apps", "*", "*", "*", "doctype", file_name, f"{file_name}.json")
					]
					
					found_files = []
					for pattern in search_patterns:
						found_files.extend(glob.glob(pattern))
					
					if found_files:
						# Extract app name from the found path
						found_path = found_files[0]
						path_parts = found_path.split(os.sep)
						apps_index = path_parts.index("apps")
						app = path_parts[apps_index + 1]
					else:
						return {"error": f"DocType '{doctype}' not found in any app"}
			except Exception as e:
				return {"error": f"Error detecting app for DocType '{doctype}': {str(e)}"}
		
		# Convert DocType name to file path format (spaces to underscores, lowercase)
		file_name = doctype.lower().replace(" ", "_")
		
		# Try different app structure patterns
		possible_paths = [
			os.path.join(bench_path, "apps", app, app, "doctype", file_name),
			os.path.join(bench_path, "apps", app, app, app, "doctype", file_name),
		]
		
		doctype_dir = None
		for path in possible_paths:
			if os.path.exists(path):
				doctype_dir = path
				break
		
		if not doctype_dir:
			return {"error": f"DocType directory not found for {doctype} in app {app}"}
		
		files = {
			"directory": doctype_dir,
			"json_file": os.path.join(doctype_dir, f"{file_name}.json"),
			"py_file": os.path.join(doctype_dir, f"{file_name}.py"),
			"js_file": os.path.join(doctype_dir, f"{file_name}.js"),
			"test_file": os.path.join(doctype_dir, f"test_{file_name}.py")
		}
		
		# Check which files exist
		for file_type, file_path in files.items():
			if file_type != "directory":
				files[f"{file_type}_exists"] = os.path.exists(file_path)
		
		return {
			"success": True,
			"doctype": doctype,
			"app": app,
			"files": files,
			"detection_method": "database" if frappe.db.exists("DocType", doctype) else "filesystem"
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting DocType files: {str(e)}")
		return {"error": str(e)}


def modify_doctype_json(doctype: str, modifications: dict, app: str = None) -> Dict[str, Any]:
	"""Directly modify a DocType's JSON definition file.
	
	Args:
		doctype: The DocType name
		modifications: JSON modifications to apply
		app: The app name (optional)
	"""
	try:
		import json
		
		# Get file paths
		files_info = get_doctype_files(doctype, app)
		if not files_info.get("success"):
			return files_info
		
		json_file = files_info["files"]["json_file"]
		
		if not os.path.exists(json_file):
			return {"error": f"JSON file not found: {json_file}"}
		
		# Read current JSON
		with open(json_file, 'r', encoding='utf-8') as f:
			doctype_json = json.load(f)
		
		# Apply modifications
		def update_dict(target, source):
			for key, value in source.items():
				if isinstance(value, dict) and key in target and isinstance(target[key], dict):
					update_dict(target[key], value)
				else:
					target[key] = value
		
		update_dict(doctype_json, modifications)
		
		# Write back
		with open(json_file, 'w', encoding='utf-8') as f:
			json.dump(doctype_json, f, indent=1, sort_keys=True)
		
		return {
			"success": True,
			"message": f"Successfully modified {doctype} JSON definition",
			"file_path": json_file,
			"modifications": modifications
		}
		
	except Exception as e:
		frappe.log_error(f"Error modifying DocType JSON: {str(e)}")
		return {"error": str(e)}


def add_doctype_method(doctype: str, method_name: str, method_code: str, app: str = None) -> Dict[str, Any]:
	"""Add a custom method to a DocType's Python class.
	
	Args:
		doctype: The DocType name
		method_name: The method name
		method_code: The Python method code
		app: The app name (optional)
	"""
	try:
		# Get file paths
		files_info = get_doctype_files(doctype, app)
		if not files_info.get("success"):
			return files_info
		
		py_file = files_info["files"]["py_file"]
		
		if not os.path.exists(py_file):
			return {"error": f"Python file not found: {py_file}"}
		
		# Read current Python file
		with open(py_file, 'r', encoding='utf-8') as f:
			content = f.read()
		
		# Check if method already exists
		if f"def {method_name}(" in content:
			return {"error": f"Method '{method_name}' already exists in {doctype}"}
		
		# Add the method before the last line (usually just a newline)
		lines = content.splitlines()
		
		# Find the class definition and add method
		class_found = False
		insert_index = len(lines)
		
		for i, line in enumerate(lines):
			if f"class {doctype.replace(' ', '')}(" in line:
				class_found = True
			elif class_found and line.strip() == "":
				insert_index = i
				break
		
		if not class_found:
			# If no class found, add at the end
			insert_index = len(lines)
		
		# Format the method code
		method_lines = method_code.split('\n')
		formatted_method = []
		for line in method_lines:
			if line.strip():
				formatted_method.append('\t' + line)
			else:
				formatted_method.append('')
		
		# Insert the method
		lines.insert(insert_index, '')
		for line in reversed(formatted_method):
			lines.insert(insert_index, line)
		
		# Write back
		with open(py_file, 'w', encoding='utf-8') as f:
			f.write('\n'.join(lines))
		
		return {
			"success": True,
			"message": f"Successfully added method '{method_name}' to {doctype}",
			"file_path": py_file,
			"method_name": method_name
		}
		
	except Exception as e:
		frappe.log_error(f"Error adding DocType method: {str(e)}")
		return {"error": str(e)}


def add_doctype_client_script(doctype: str, script_code: str, app: str = None) -> Dict[str, Any]:
	"""Add or modify client-side JavaScript for a DocType.
	
	Args:
		doctype: The DocType name
		script_code: The JavaScript code to add
		app: The app name (optional)
	"""
	try:
		# Get file paths
		files_info = get_doctype_files(doctype, app)
		if not files_info.get("success"):
			return files_info
		
		js_file = files_info["files"]["js_file"]
		
		# Read existing content or create new
		if os.path.exists(js_file):
			with open(js_file, 'r', encoding='utf-8') as f:
				content = f.read()
		else:
			content = f"// Copyright (c) {frappe.utils.now()[:4]}, {frappe.session.user} and contributors\n// For license information, please see license.txt\n\n"
		
		# Add the new script code
		if content.strip():
			content += "\n\n" + script_code
		else:
			content += script_code
		
		# Write to file
		with open(js_file, 'w', encoding='utf-8') as f:
			f.write(content)
		
		return {
			"success": True,
			"message": f"Successfully added client script to {doctype}",
			"file_path": js_file,
			"script_added": True
		}
		
	except Exception as e:
		frappe.log_error(f"Error adding DocType client script: {str(e)}")
		return {"error": str(e)}



def execute_terminal_command(command: str, working_directory: Optional[str] = None, timeout: int = 30) -> Dict[str, Any]:
	"""Execute a terminal command and return the output.
	
	Args:
		command: Terminal command to execute
		working_directory: Working directory for the command (optional)
		timeout: Command timeout in seconds
	"""
	try:
		import subprocess
		import os
		
		# Check if user has System Manager role for terminal execution
		if "System Manager" not in frappe.get_roles():
			return {"error": "Only System Managers can execute terminal commands"}
		
		# Security check: block dangerous commands
		dangerous_commands = [
			'rm -rf', 'sudo', 'su', 'chmod 777', 'passwd', 'useradd', 'userdel',
			'systemctl', 'service', 'reboot', 'shutdown', 'halt', 'poweroff',
			'dd', 'mkfs', 'fdisk', 'parted', 'mount', 'umount'
		]
		
		if any(dangerous in command.lower() for dangerous in dangerous_commands):
			return {"error": "Command contains potentially dangerous operations"}
		
		# Set working directory
		if working_directory:
			bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
			if not os.path.isabs(working_directory):
				working_directory = os.path.join(bench_path, working_directory)
			working_directory = os.path.normpath(working_directory)
			if not working_directory.startswith(bench_path):
				return {"error": "Access denied: directory outside workspace"}
		else:
			working_directory = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		# Execute command
		result = subprocess.run(
			command,
			shell=True,
			cwd=working_directory,
			capture_output=True,
			text=True,
			timeout=timeout
		)
		
		return {
			"success": True,
			"command": command,
			"working_directory": working_directory,
			"return_code": result.returncode,
			"stdout": result.stdout,
			"stderr": result.stderr
		}
		
	except subprocess.TimeoutExpired:
		return {"error": f"Command timed out after {timeout} seconds"}
	except Exception as e:
		frappe.log_error(f"Error executing command: {str(e)}")
		return {"error": str(e)}



def search_code_in_workspace(search_term: str, file_extensions: Optional[List[str]] = None, max_results: int = 20) -> Dict[str, Any]:
	"""Search for code patterns across the workspace.
	
	Args:
		search_term: Text or regex pattern to search for
		file_extensions: List of file extensions to search in (e.g., ['.py', '.js'])
		max_results: Maximum number of results to return
	"""
	try:
		import os
		import re
		
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		results = []
		
		# Default file extensions if none provided
		if not file_extensions:
			file_extensions = ['.py', '.js', '.html', '.css', '.json', '.md', '.txt', '.yml', '.yaml']
		
		def search_in_file(file_path):
			try:
				with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
					lines = f.readlines()
					for line_num, line in enumerate(lines, 1):
						if search_term.lower() in line.lower():
							results.append({
								"file": os.path.relpath(file_path, bench_path),
								"line_number": line_num,
								"line_content": line.strip(),
								"context": {
									"before": lines[max(0, line_num-2):line_num-1],
									"after": lines[line_num:min(len(lines), line_num+2)]
								}
							})
							if len(results) >= max_results:
								return True
			except Exception:
				pass
			return False
		
		# Search in apps directory
		apps_path = os.path.join(bench_path, "apps")
		for root, dirs, files in os.walk(apps_path):
			if len(results) >= max_results:
				break
			
			# Skip hidden directories and __pycache__
			dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
			
			for file in files:
				if any(file.endswith(ext) for ext in file_extensions):
					file_path = os.path.join(root, file)
					if search_in_file(file_path):
						break
		
		return {
			"success": True,
			"search_term": search_term,
			"total_results": len(results),
			"results": results[:max_results]
		}
		
	except Exception as e:
		frappe.log_error(f"Error searching code: {str(e)}")
		return {"error": str(e)}



def get_git_status_and_diff() -> Dict[str, Any]:
	"""Get Git status and recent changes in the workspace."""
	try:
		import subprocess
		import os
		
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		# Get git status
		status_result = subprocess.run(
			["git", "status", "--porcelain"],
			cwd=bench_path,
			capture_output=True,
			text=True
		)
		
		# Get recent commits
		log_result = subprocess.run(
			["git", "log", "--oneline", "-10"],
			cwd=bench_path,
			capture_output=True,
			text=True
		)
		
		# Get current branch
		branch_result = subprocess.run(
			["git", "branch", "--show-current"],
			cwd=bench_path,
			capture_output=True,
			text=True
		)
		
		return {
			"success": True,
			"current_branch": branch_result.stdout.strip(),
			"status": status_result.stdout.strip(),
			"recent_commits": log_result.stdout.strip(),
			"has_changes": bool(status_result.stdout.strip())
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting git status: {str(e)}")
		return {"error": str(e)}



def analyze_frappe_app_structure(app_name: str) -> Dict[str, Any]:
	"""Analyze the structure and components of a Frappe app.
	
	Args:
		app_name: Name of the Frappe app to analyze
	"""
	try:
		import os
		
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		app_path = os.path.join(bench_path, "apps", app_name)
		
		if not os.path.exists(app_path):
			return {"error": f"App '{app_name}' not found"}
		
		analysis = {
			"app_name": app_name,
			"app_path": app_path,
			"doctypes": [],
			"modules": [],
			"hooks": {},
			"dependencies": []
		}
		
		# Analyze DocTypes
		doctypes_path = os.path.join(app_path, app_name, "doctype")
		if os.path.exists(doctypes_path):
			for item in os.listdir(doctypes_path):
				doctype_path = os.path.join(doctypes_path, item)
				if os.path.isdir(doctype_path):
					json_file = os.path.join(doctype_path, f"{item}.json")
					if os.path.exists(json_file):
						analysis["doctypes"].append(item)
		
		# Analyze modules
		modules_path = os.path.join(app_path, app_name)
		if os.path.exists(modules_path):
			for item in os.listdir(modules_path):
				item_path = os.path.join(modules_path, item)
				if os.path.isdir(item_path) and item != "doctype":
					analysis["modules"].append(item)
		
		# Read hooks.py
		hooks_file = os.path.join(app_path, app_name, "hooks.py")
		if os.path.exists(hooks_file):
			with open(hooks_file, 'r') as f:
				hooks_content = f.read()
				analysis["hooks"]["content"] = hooks_content[:1000]  # First 1000 chars
		
		return {
			"success": True,
			"analysis": analysis
		}
		
	except Exception as e:
		frappe.log_error(f"Error analyzing app structure: {str(e)}")
		return {"error": str(e)}



def get_system_performance_info() -> Dict[str, Any]:
	"""Get system performance and resource usage information."""
	try:
		import psutil
		import os
		
		# Get system info
		cpu_percent = psutil.cpu_percent(interval=1)
		memory = psutil.virtual_memory()
		disk = psutil.disk_usage('/')
		
		# Get process info for current Python process
		process = psutil.Process(os.getpid())
		process_memory = process.memory_info()
		
		return {
			"success": True,
			"system": {
				"cpu_percent": cpu_percent,
				"memory_total": memory.total,
				"memory_used": memory.used,
				"memory_percent": memory.percent,
				"disk_total": disk.total,
				"disk_used": disk.used,
				"disk_percent": (disk.used / disk.total) * 100
			},
			"frappe_process": {
				"memory_rss": process_memory.rss,
				"memory_vms": process_memory.vms,
				"cpu_percent": process.cpu_percent()
			}
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting system info: {str(e)}")
		return {"error": str(e)}


# Additional API endpoints for GitHub Copilot-like features

@frappe.whitelist()
def add_file_to_context(session_name, file_path, content_type="auto"):
	"""Add a file to the chat context for better AI assistance"""
	try:
		session = frappe.get_doc("Copilot Chat Session", session_name)
		
		# Check if user has access
		if session.user != frappe.session.user:
			frappe.throw(_("You don't have permission to access this chat session"))
		
		# Read file content using the existing tool
		file_content = read_file_content(file_path)
		
		if isinstance(file_content, dict) and file_content.get("error"):
			return {"success": False, "error": file_content["error"]}
		
		# Create a context message
		context_message = f"[FILE CONTEXT] {file_path}:\n```\n{file_content}\n```"
		
		# Add as system message to maintain context
		session.append("messages", {
			"role": "system",
			"content": context_message,
			"timestamp": frappe.utils.now()
		})
		
		session.save()
		
		return {
			"success": True,
			"message": f"Added {file_path} to chat context",
			"file_path": file_path
		}
		
	except Exception as e:
		frappe.log_error(f"Error adding file to context: {str(e)}")
		return {"success": False, "error": str(e)}


@frappe.whitelist()
def execute_code_with_output(session_name, code, language="python", working_directory=None):
	"""Execute code and return output, adding both to chat context"""
	try:
		session = frappe.get_doc("Copilot Chat Session", session_name)
		
		# Check if user has access
		if session.user != frappe.session.user:
			frappe.throw(_("You don't have permission to access this chat session"))
		
		if language == "python":
			# Execute Python code
			result = execute_python_code(code)
		elif language == "shell":
			# Execute terminal command
			result = execute_terminal_command(code, working_directory)
		else:
			return {"success": False, "error": f"Unsupported language: {language}"}
		
		# Add code execution to chat history
		session.append("messages", {
			"role": "system",
			"content": f"[CODE EXECUTION] {language}:\n```{language}\n{code}\n```\n\nOutput:\n```\n{safe_json_dumps(result, indent=2)}\n```",
			"timestamp": frappe.utils.now()
		})
		
		session.save()
		
		return {
			"success": True,
			"code": code,
			"language": language,
			"result": result
		}
		
	except Exception as e:
		frappe.log_error(f"Error executing code: {str(e)}")
		return {"success": False, "error": str(e)}


@frappe.whitelist()
def get_workspace_overview():
	"""Get an overview of the current workspace for better context"""
	try:
		import os
		
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		
		# Get installed apps
		apps = frappe.get_all("Module Def", fields=["name", "app_name"], order_by="app_name")
		
		# Get recent files
		recent_files = []
		apps_path = os.path.join(bench_path, "apps")
		
		for app_info in apps:
			app_path = os.path.join(apps_path, app_info.app_name)
			if os.path.exists(app_path):
				# Get recent Python files
				for root, dirs, files in os.walk(app_path):
					dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
					for file in files:
						if file.endswith(('.py', '.js', '.json', '.md')):
							file_path = os.path.join(root, file)
							try:
								stat = os.stat(file_path)
								recent_files.append({
									"path": file_path,
									"name": file,
									"modified": stat.st_mtime,
									"size": stat.st_size
								})
							except:
								continue
		
		# Sort by modification time and take top 20
		recent_files.sort(key=lambda x: x["modified"], reverse=True)
		recent_files = recent_files[:20]
		
		# Get git info
		git_info = get_git_status_and_diff()
		
		return {
			"success": True,
			"workspace_path": bench_path,
			"installed_apps": [app.app_name for app in apps],
			"recent_files": recent_files,
			"git_info": git_info
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting workspace overview: {str(e)}")
		return {"success": False, "error": str(e)}


@frappe.whitelist()
def search_workspace(query, file_types=None, max_results=50):
	"""Search for files and content in the workspace"""
	try:
		if file_types is None:
			file_types = [".py", ".js", ".json", ".md", ".html", ".css"]
		
		# Use the existing search tool
		search_result = search_code_in_workspace(query, max_results)
		
		return search_result
		
	except Exception as e:
		frappe.log_error(f"Error searching workspace: {str(e)}")
		return {"success": False, "error": str(e)}


@frappe.whitelist()
def get_file_suggestions(current_file_path=""):
	"""Get file suggestions based on current context"""
	try:
		import os
		
		bench_path = frappe.get_app_path("frappe").replace("/apps/frappe", "")
		suggestions = []
		
		if current_file_path:
			# Get files in the same directory
			dir_path = os.path.dirname(current_file_path)
			if os.path.exists(dir_path):
				for file in os.listdir(dir_path):
					if file.endswith(('.py', '.js', '.json', '.md')):
						suggestions.append({
							"path": os.path.join(dir_path, file),
							"name": file,
							"type": "same_directory"
						})
		
		# Add commonly used files
		common_files = [
			"apps/frappe/frappe/model/document.py",
			"apps/frappe/frappe/utils/__init__.py",
			"apps/erpnext/erpnext/setup/doctype",
		]
		
		for common_file in common_files:
			full_path = os.path.join(bench_path, common_file)
			if os.path.exists(full_path):
				suggestions.append({
					"path": full_path,
					"name": os.path.basename(full_path),
					"type": "common"
				})
		
		return {
			"success": True,
			"suggestions": suggestions[:20]
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting file suggestions: {str(e)}")
		return {"success": False, "error": str(e)}



def get_all_tables() -> Dict[str, Any]:
	"""Get a list of all tables in the current database."""
	try:
		# Get all DocTypes (which correspond to database tables)
		doctypes = frappe.get_all(
			"DocType",
			fields=["name", "module", "custom", "istable", "issingle"],
			order_by="name"
		)
		
		# Clean the doctypes results
		doctypes = clean_db_result(doctypes)
		
		# Get actual database tables
		db_tables = frappe.db.sql("SHOW TABLES", as_dict=False)
		table_names = [table[0] for table in db_tables]
		
		# Categorize tables
		doctype_tables = []
		system_tables = []
		custom_tables = []
		
		for doctype in doctypes:
			table_name = f"tab{doctype['name']}"
			if table_name in table_names:
				doctype_info = {
					"doctype": doctype['name'],
					"table_name": table_name,
					"module": doctype.get('module'),
					"is_custom": doctype.get('custom'),
					"is_table": doctype.get('istable'),
					"is_single": doctype.get('issingle')
				}
				
				if doctype.get('custom'):
					custom_tables.append(doctype_info)
				else:
					doctype_tables.append(doctype_info)
		
		# Get system/framework tables
		for table_name in table_names:
			if not table_name.startswith("tab") and table_name not in ["__Auth", "__global_search"]:
				system_tables.append({"table_name": table_name})
		
		return clean_db_result({
			"success": True,
			"total_tables": len(table_names),
			"doctype_tables": doctype_tables,
			"custom_tables": custom_tables,
			"system_tables": system_tables,
			"all_table_names": table_names
		})
		
	except Exception as e:
		frappe.log_error(f"Error getting all tables: {str(e)}")
		return {"success": False, "error": str(e)}


def get_all_doctypes() -> Dict[str, Any]:
	"""Get a list of all DocTypes in the system with detailed information."""
	try:
		# Ensure we have a database connection
		if not frappe.db:
			frappe.connect()
		
		# Get all DocTypes with comprehensive information
		doctypes = frappe.get_all(
			"DocType",
			fields=[
				"name",
				"module", 
				"custom",
				"istable",
				"issingle",
				"is_submittable",
				"creation",
				"modified",
				"owner"
			],
			order_by="name"
		)
		
		# Clean the results
		doctypes = clean_db_result(doctypes)
		
		# Categorize DocTypes
		custom_doctypes = []
		standard_doctypes = []
		table_doctypes = []
		single_doctypes = []
		
		for doctype in doctypes:
			if doctype.get('custom'):
				custom_doctypes.append(doctype)
			else:
				standard_doctypes.append(doctype)
				
			if doctype.get('istable'):
				table_doctypes.append(doctype)
			elif doctype.get('issingle'):
				single_doctypes.append(doctype)
		
		# Get module-wise grouping
		modules = {}
		for doctype in doctypes:
			module = doctype.get('module', 'Unknown')
			if module not in modules:
				modules[module] = []
			modules[module].append(doctype['name'])
		
		return clean_db_result({
			"success": True,
			"total_doctypes": len(doctypes),
			"all_doctypes": doctypes,
			"custom_doctypes": custom_doctypes,
			"standard_doctypes": standard_doctypes,
			"table_doctypes": table_doctypes,
			"single_doctypes": single_doctypes,
			"modules": modules,
			"doctype_names": [dt['name'] for dt in doctypes]
		})
		
	except Exception as e:
		frappe.log_error(f"Error getting all DocTypes: {str(e)}")
		return {"error": str(e), "details": f"Database connection: {bool(frappe.db)}, Site: {getattr(frappe.local, 'site', 'Unknown')}"}


def describe_table(table_name: str) -> Dict[str, Any]:
	"""Get the structure and metadata of a specific table.
	
	Args:
		table_name: Name of the table to describe (can be DocType name or actual table name)
	"""
	try:
		# If it's a DocType name, convert to table name
		actual_table_name = table_name
		if not table_name.startswith("tab") and not table_name.startswith("__"):
			# Check if it's a DocType name
			if frappe.db.exists("DocType", table_name):
				actual_table_name = f"tab{table_name}"
			else:
				return {"error": f"Table or DocType '{table_name}' not found"}
		
		# Get table structure
		describe_result = frappe.db.sql(f"DESCRIBE `{actual_table_name}`", as_dict=True)
		
		# Get row count
		count_result = frappe.db.sql(f"SELECT COUNT(*) as count FROM `{actual_table_name}`", as_dict=True)
		row_count = count_result[0].count if count_result else 0
		
		# If it's a DocType table, get additional metadata
		doctype_info = None
		if actual_table_name.startswith("tab"):
			doctype_name = actual_table_name[3:]  # Remove 'tab' prefix
			if frappe.db.exists("DocType", doctype_name):
				meta = frappe.get_meta(doctype_name)
				doctype_info = {
					"doctype": doctype_name,
					"module": meta.module,
					"is_custom": meta.custom,
					"is_table": meta.istable,
					"is_single": meta.issingle,
					"fields": [
						{
							"fieldname": f.fieldname,
							"label": f.label,
							"fieldtype": f.fieldtype,
							"options": f.options,
							"reqd": f.reqd
						}
						for f in meta.fields
					]
				}
		
		return clean_db_result({
			"success": True,
			"table_name": actual_table_name,
			"row_count": row_count,
			"columns": describe_result,
			"doctype_info": doctype_info
		})
		
	except Exception as e:
		frappe.log_error(f"Error describing table: {str(e)}")
		return {"error": str(e)}


def query_table_data(table_name: str, limit: int = 10, fields: Optional[str] = None, filters: Optional[str] = None, order_by: Optional[str] = None) -> Dict[str, Any]:
	"""Query data from a specific table with optional filters.
	
	Args:
		table_name: Name of the table to query (can be DocType name or actual table name)
		limit: Maximum number of rows to return (default 10, max 100)
		fields: Comma-separated list of fields to select (default: all fields)
		filters: SQL WHERE clause conditions (without WHERE keyword)
		order_by: ORDER BY clause (without ORDER BY keyword)
	"""
	try:
		# Security check: limit the maximum number of rows
		if limit > 100:
			limit = 100
		
		# If it's a DocType name, convert to table name
		actual_table_name = table_name
		if not table_name.startswith("tab") and not table_name.startswith("__"):
			if frappe.db.exists("DocType", table_name):
				actual_table_name = f"tab{table_name}"
			else:
				return {"error": f"Table or DocType '{table_name}' not found"}
		
		# Build query
		select_fields = fields if fields else "*"
		query = f"SELECT {select_fields} FROM `{actual_table_name}`"
		
		if filters:
			# Basic security check for filters
			dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE']
			if any(keyword in filters.upper() for keyword in dangerous_keywords):
				return {"error": "Dangerous SQL keywords not allowed in filters"}
			query += f" WHERE {filters}"
		
		if order_by:
			query += f" ORDER BY {order_by}"
		
		query += f" LIMIT {limit}"
		
		# Execute query
		result = frappe.db.sql(query, as_dict=True)
		
		# Clean the result to handle datetime objects
		cleaned_data = clean_db_result(result)
		
		return {
			"success": True,
			"table_name": actual_table_name,
			"query": query,
			"row_count": len(result),
			"data": cleaned_data
		}
		
	except Exception as e:
		frappe.log_error(f"Error querying table data: {str(e)}")
		return {"error": str(e)}


def get_table_relationships(doctype_name: str) -> Dict[str, Any]:
	"""Get relationships and links for a DocType table.
	
	Args:
		doctype_name: Name of the DocType to analyze relationships for
	"""
	try:
		if not frappe.db.exists("DocType", doctype_name):
			return {"error": f"DocType '{doctype_name}' not found"}
		
		meta = frappe.get_meta(doctype_name)
		
		# Get link fields (foreign keys)
		link_fields = []
		for field in meta.fields:
			if field.fieldtype == "Link":
				link_fields.append({
					"fieldname": field.fieldname,
					"label": field.label,
					"target_doctype": field.options,
					"reqd": field.reqd
				})
		
		# Get child tables
		child_tables = []
		for field in meta.fields:
			if field.fieldtype == "Table":
				child_tables.append({
					"fieldname": field.fieldname,
					"label": field.label,
					"child_doctype": field.options
				})
		
		# Find reverse relationships (tables that link to this DocType)
		reverse_links = frappe.db.sql("""
			SELECT DISTINCT 
				df.parent as doctype,
				df.fieldname,
				df.label
			FROM `tabDocField` df
			WHERE df.fieldtype = 'Link' 
			AND df.options = %s
			AND df.parent != %s
		""", (doctype_name, doctype_name), as_dict=True)
		
		return {
			"success": True,
			"doctype": doctype_name,
			"link_fields": link_fields,
			"child_tables": child_tables,
			"reverse_links": reverse_links
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting table relationships: {str(e)}")
		return {"error": str(e)}


def search_across_tables(search_term: str, table_names: Optional[List[str]] = None, limit_per_table: int = 5) -> Dict[str, Any]:
	"""Search for a term across multiple tables.
	
	Args:
		search_term: Term to search for
		table_names: List of specific tables to search (if None, searches common tables)
		limit_per_table: Maximum results per table
	"""
	try:
		if not search_term or len(search_term) < 3:
			return {"error": "Search term must be at least 3 characters long"}
		
		# If no specific tables provided, use common ones
		if not table_names:
			table_names = [
				"User", "Customer", "Supplier", "Item", "Company", 
				"Sales Invoice", "Purchase Invoice", "Journal Entry",
				"Employee", "Project", "Task"
			]
		
		search_results = []
		
		for table_name in table_names:
			try:
				# Convert to actual table name
				actual_table_name = f"tab{table_name}" if not table_name.startswith("tab") else table_name
				
				# Check if table exists
				table_exists = frappe.db.sql(f"SHOW TABLES LIKE '{actual_table_name}'")
				if not table_exists:
					continue
				
				# Get table structure to find text fields
				columns = frappe.db.sql(f"DESCRIBE `{actual_table_name}`", as_dict=True)
				text_columns = [
					col['Field'] for col in columns 
					if col['Type'].startswith(('varchar', 'text', 'longtext'))
				]
				
				if not text_columns:
					continue
				
				# Build search query for text columns
				search_conditions = []
				for col in text_columns:
					search_conditions.append(f"`{col}` LIKE %s")
				
				query = f"""
					SELECT name, {', '.join(text_columns[:5])}
					FROM `{actual_table_name}`
					WHERE {' OR '.join(search_conditions)}
					LIMIT {limit_per_table}
				"""
				
				search_params = [f"%{search_term}%"] * len(search_conditions)
				results = frappe.db.sql(query, search_params, as_dict=True)
				
				if results:
					# Clean the results to handle datetime objects
					cleaned_results = clean_db_result(results)
					search_results.append({
						"table_name": actual_table_name,
						"doctype": table_name,
						"results": cleaned_results,
						"count": len(results)
					})
			
			except Exception as table_error:
				# Skip tables that cause errors
				continue
		
		return {
			"success": True,
			"search_term": search_term,
			"tables_searched": len([r for r in search_results]),
			"total_results": sum(r["count"] for r in search_results),
			"results": search_results
		}
		
	except Exception as e:
		frappe.log_error(f"Error searching across tables: {str(e)}")
		return {"error": str(e)}


def get_database_statistics() -> Dict[str, Any]:
	"""Get overall database statistics and health information."""
	try:
		# Get database size
		db_name = frappe.conf.db_name
		size_query = f"""
			SELECT 
				table_schema as db_name,
				ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS size_mb
			FROM information_schema.tables 
			WHERE table_schema = '{db_name}'
			GROUP BY table_schema
		"""
		db_size = frappe.db.sql(size_query, as_dict=True)
		
		# Get table statistics
		table_stats_query = f"""
			SELECT 
				table_name,
				table_rows,
				ROUND((data_length + index_length) / 1024 / 1024, 2) AS size_mb,
				ROUND(data_length / 1024 / 1024, 2) AS data_mb,
				ROUND(index_length / 1024 / 1024, 2) AS index_mb
			FROM information_schema.tables 
			WHERE table_schema = '{db_name}'
			ORDER BY (data_length + index_length) DESC 
			LIMIT 20
		"""
		table_stats = frappe.db.sql(table_stats_query, as_dict=True)
		
		# Get DocType counts
		doctype_counts = frappe.db.sql("""
			SELECT 
				COUNT(*) as total_doctypes,
				SUM(CASE WHEN custom = 1 THEN 1 ELSE 0 END) as custom_doctypes,
				SUM(CASE WHEN istable = 1 THEN 1 ELSE 0 END) as child_tables
			FROM `tabDocType`
		""", as_dict=True)
		
		# Get user statistics
		user_stats = frappe.db.sql("""
			SELECT 
				COUNT(*) as total_users,
				SUM(CASE WHEN enabled = 1 THEN 1 ELSE 0 END) as active_users
			FROM `tabUser`
			WHERE name != 'Guest'
		""", as_dict=True)
		
		return clean_db_result({
			"success": True,
			"database": {
				"name": db_name,
				"size_mb": db_size[0]["size_mb"] if db_size else 0
			},
			"largest_tables": table_stats,
			"doctype_stats": doctype_counts[0] if doctype_counts else {},
			"user_stats": user_stats[0] if user_stats else {}
		})
		
	except Exception as e:
		frappe.log_error(f"Error getting database statistics: {str(e)}")
		return {"error": str(e)}


def execute_sql_query_direct(query: str, limit: int = 100) -> Dict[str, Any]:
	"""Execute a direct SQL query on the database.
	
	Args:
		query: SQL query to execute
		limit: Maximum number of rows to return
	"""
	execution_log = []
	try:
		execution_log.append(f"🔍 **Starting SQL query execution**")
		execution_log.append(f"📝 **Query:** ```sql\n{query}\n```")
		execution_log.append(f"📊 **Limit:** {limit}")
		
		# Security check - only allow SELECT queries
		query_upper = query.strip().upper()
		execution_log.append(f"🔒 **Security check:** Validating query type...")
		
		if not query_upper.startswith('SELECT'):
			execution_log.append(f"❌ **Security violation:** Only SELECT queries allowed")
			return {
				"success": False,
				"error": "Only SELECT queries are allowed for security reasons",
				"execution_log": execution_log
			}
		
		# Prevent dangerous operations
		dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE']
		found_dangerous = [keyword for keyword in dangerous_keywords if keyword in query_upper]
		if found_dangerous:
			execution_log.append(f"❌ **Security violation:** Dangerous keywords found: {found_dangerous}")
			return {
				"success": False,
				"error": f"Dangerous SQL keywords not allowed: {', '.join(found_dangerous)}",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Security check passed:** Query is safe to execute")
		
		# Add LIMIT if not present
		if 'LIMIT' not in query_upper:
			query += f" LIMIT {limit}"
			execution_log.append(f"🔧 **Modified query:** Added LIMIT {limit}")
		
		# Execute the query
		execution_log.append(f"⚡ **Executing SQL query...**")
		result = frappe.db.sql(query, as_dict=True)
		execution_log.append(f"✅ **Query executed successfully**")
		execution_log.append(f"📊 **Results:** {len(result)} rows returned")
		
		if result:
			execution_log.append(f"📋 **Sample columns:** {list(result[0].keys())}")
		
		execution_log.append(f"✅ **Complete:** SQL query execution successful")
		
		return clean_db_result({
			"success": True,
			"query": query,
			"row_count": len(result),
			"data": result,
			"execution_log": execution_log
		})
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		frappe.log_error(f"Error executing SQL query: {str(e)}")
		return {
			"success": False,
			"error": str(e),
			"execution_log": execution_log
		}


def execute_terminal_command_direct(command: str) -> Dict[str, Any]:
	"""Execute a terminal command and return the output.
	
	Args:
		command: Terminal command to execute
	"""
	execution_log = []
	try:
		import subprocess
		import os
		
		execution_log.append(f"💻 **Starting terminal command execution**")
		execution_log.append(f"📝 **Command:** `{command}`")
		
		# Security check - only allow safe commands
		safe_commands = ['bench', 'ls', 'pwd', 'whoami', 'date', 'df', 'free', 'top', 'ps', 'cd']
		command_parts = command.strip().split()
		
		execution_log.append(f"🔒 **Security check:** Validating command safety...")
		
		if not command_parts:
			execution_log.append(f"❌ **Error:** Empty command provided")
			return {
				"success": False,
				"error": "Empty command provided",
				"execution_log": execution_log
			}
		
		base_command = command_parts[0]
		if base_command not in safe_commands:
			execution_log.append(f"❌ **Security violation:** Command '{base_command}' not in safe list")
			execution_log.append(f"✅ **Allowed commands:** {', '.join(safe_commands)}")
			return {
				"success": False,
				"error": f"Command '{base_command}' not allowed for security reasons",
				"allowed_commands": safe_commands,
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Security check passed:** Command is safe to execute")
		
		# Get bench directory - this should be the frappe-bench root directory
		# frappe.get_app_path("frappe") returns something like /home/erpuser/frappe-bench/apps/frappe/frappe
		# We need to get the bench root which is /home/erpuser/frappe-bench
		try:
			frappe_app_path = frappe.get_app_path("frappe")
			# frappe_app_path is like /home/erpuser/frappe-bench/apps/frappe/frappe
			# We need to go up 3 levels to get to frappe-bench root
			import os
			bench_path = os.path.dirname(os.path.dirname(os.path.dirname(frappe_app_path)))
			execution_log.append(f"📁 **Frappe app path:** {frappe_app_path}")
			execution_log.append(f"📁 **Calculated bench path:** {bench_path}")
		except Exception as e:
			# Fallback to current working directory
			bench_path = os.getcwd()
			execution_log.append(f"⚠️ **Fallback:** Using current working directory: {bench_path}")
		
		execution_log.append(f"📁 **Working directory:** {bench_path}")
		
		# Execute command
		execution_log.append(f"⚡ **Executing command with 30s timeout...**")
		result = subprocess.run(
			command,
			shell=True,
			cwd=bench_path,
			capture_output=True,
			text=True,
			timeout=30
		)
		
		execution_log.append(f"✅ **Command completed**")
		execution_log.append(f"📊 **Return code:** {result.returncode}")
		execution_log.append(f"📝 **STDOUT length:** {len(result.stdout)} characters")
		execution_log.append(f"⚠️ **STDERR length:** {len(result.stderr)} characters")
		
		if result.returncode == 0:
			execution_log.append(f"🎉 **Success:** Command executed successfully")
		else:
			execution_log.append(f"⚠️ **Warning:** Command exited with non-zero code")
		
		execution_log.append(f"✅ **Complete:** Terminal command execution finished")
		
		return {
			"success": True,
			"command": command,
			"return_code": result.returncode,
			"stdout": result.stdout,
			"stderr": result.stderr,
			"working_directory": bench_path,
			"execution_log": execution_log
		}
		
	except subprocess.TimeoutExpired:
		execution_log.append(f"⏰ **Timeout:** Command exceeded 30 second limit")
		return {
			"success": False,
			"error": "Command timed out after 30 seconds",
			"execution_log": execution_log
		}
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		frappe.log_error(f"Error executing terminal command: {str(e)}")
		return {
			"success": False,
			"error": str(e),
			"execution_log": execution_log
		}


def get_largest_table() -> Dict[str, Any]:
	"""Get the largest table in the database by size."""
	try:
		db_name = frappe.conf.db_name
		query = f"""
			SELECT 
				table_name AS table_name,
				ROUND((data_length + index_length) / 1024 / 1024, 2) AS size_mb,
				ROUND(data_length / 1024 / 1024, 2) AS data_mb,
				ROUND(index_length / 1024 / 1024, 2) AS index_mb,
				table_rows
			FROM information_schema.tables 
			WHERE table_schema = '{db_name}'
			ORDER BY (data_length + index_length) DESC 
			LIMIT 1
		"""
		
		result = frappe.db.sql(query, as_dict=True)
		
		if result:
			largest_table = result[0]
			return clean_db_result({
				"success": True,
				"largest_table": largest_table,
				"database": db_name
			})
		else:
			return {"error": "No tables found"}
			
	except Exception as e:
		frappe.log_error(f"Error getting largest table: {str(e)}")
		return {"error": str(e)}


def get_table_sizes(limit: int = 10) -> Dict[str, Any]:
	"""Get the largest tables in the database by size.
	
	Args:
		limit: Number of tables to return
	"""
	try:
		db_name = frappe.conf.db_name
		query = f"""
			SELECT 
				table_name,
				ROUND((data_length + index_length) / 1024 / 1024, 2) AS size_mb,
				ROUND(data_length / 1024 / 1024, 2) AS data_mb,
				ROUND(index_length / 1024 / 1024, 2) AS index_mb,
				table_rows
			FROM information_schema.tables 
			WHERE table_schema = '{db_name}'
			ORDER BY (data_length + index_length) DESC 
			LIMIT {limit}
		"""
		
		result = frappe.db.sql(query, as_dict=True)
		
		return clean_db_result({
			"success": True,
			"tables": result,
			"database": db_name,
			"count": len(result)
		})
		
	except Exception as e:
		frappe.log_error(f"Error getting table sizes: {str(e)}")
		return {"error": str(e)}


# =============================================================================
# COMPREHENSIVE CRUD OPERATIONS FOR FRAPPE DOCUMENTS
# =============================================================================

def create_document(doctype: str, doc_data: dict = None) -> Dict[str, Any]:
	"""Create a new document in Frappe using the official Document API.
	
	This function follows the official Frappe Document API patterns from
	https://docs.frappe.io/framework/user/en/api/document:
	- Uses frappe.get_doc(dict) for new documents
	- Uses doc.insert() with proper validation
	- Handles all DocTypes including DocType creation
	- Follows best practices for error handling and validation
	
	Args:
		doctype: The DocType name (e.g., 'User', 'Customer', 'Item', 'DocType')
		doc_data: Dictionary containing the document data (required for meaningful creation)
	"""
	execution_log = []
	try:
		execution_log.append(f"🚀 **Starting document creation using official Frappe Document API**")
		execution_log.append(f"📝 **DocType:** {doctype}")
		
		# Handle missing doc_data
		if doc_data is None:
			doc_data = {}
			execution_log.append(f"⚠️ **Warning:** No document data provided, using empty dict")
		
		execution_log.append(f"📋 **Data provided:** {json.dumps(doc_data, indent=2)}")
		
		# Validate input parameters
		if not doctype or not isinstance(doctype, str):
			execution_log.append(f"❌ **Error:** Invalid or missing DocType")
			return {
				"success": False,
				"error": "DocType is required and must be a string",
				"execution_log": execution_log
			}
		
		if not isinstance(doc_data, dict):
			execution_log.append(f"❌ **Error:** Document data must be a dictionary")
			return {
				"success": False,
				"error": "Document data must be a dictionary",
				"execution_log": execution_log
			}
		
		# Check if DocType exists (unless we're creating a new DocType)
		execution_log.append(f"🔍 **Validating DocType existence...**")
		if not frappe.db.exists("DocType", doctype):
			execution_log.append(f"❌ **Error:** DocType '{doctype}' does not exist")
			# Get available DocTypes to help user
			available_doctypes = frappe.get_all("DocType", 
				filters={"issingle": 0, "istable": 0}, 
				fields=["name"], 
				limit=20,
				order_by="name"
			)
			execution_log.append(f"📋 **Available DocTypes (sample):** {[d.name for d in available_doctypes]}")
			return {
				"success": False,
				"error": f"DocType '{doctype}' does not exist in the system",
				"available_doctypes": [d.name for d in available_doctypes],
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Validated:** DocType '{doctype}' exists")
		
		# Get DocType metadata for validation
		execution_log.append(f"🔍 **Retrieving DocType metadata using frappe.get_meta()...**")
		try:
			meta = frappe.get_meta(doctype)
			execution_log.append(f"✅ **Success:** Retrieved metadata for {doctype}")
			
			# Check mandatory fields
			mandatory_fields = [field.fieldname for field in meta.fields if field.reqd and field.fieldtype not in ['Section Break', 'Column Break', 'Tab Break']]
			if mandatory_fields:
				execution_log.append(f"📋 **Mandatory fields:** {mandatory_fields}")
				missing_fields = [f for f in mandatory_fields if f not in doc_data and f != 'name']
				if missing_fields:
					execution_log.append(f"⚠️ **Warning:** Missing mandatory fields: {missing_fields}")
		except Exception as meta_error:
			execution_log.append(f"⚠️ **Warning:** Could not retrieve metadata: {str(meta_error)}")
		
		# Prepare document dictionary following official API pattern
		# frappe.get_doc(dict) - Creates new document in memory
		doc_dict = {"doctype": doctype}
		doc_dict.update(doc_data)
		
		execution_log.append(f"📋 **Document dictionary prepared:** {json.dumps(doc_dict, indent=2)}")
		
		# Special handling for DocType creation (follows official patterns)
		if doctype == "DocType":
			execution_log.append(f"🔧 **Special handling for DocType creation**")
			
			# Validate required fields for DocType (name is mandatory)
			if not doc_dict.get("name"):
				execution_log.append(f"❌ **Error:** DocType name is required")
				return {
					"success": False,
					"error": "DocType creation requires 'name' field",
					"execution_log": execution_log
				}
			
			# Set sensible defaults following Frappe conventions
			defaults = {
				"module": "Custom",
				"custom": 1,
				"is_submittable": 0,
				"issingle": 0,
				"istable": 0,
				"track_changes": 1,
				"allow_rename": 1,
				"engine": "InnoDB",
				"show_name_in_global_search": 1
			}
			
			# Only add defaults if not already provided
			for key, value in defaults.items():
				if key not in doc_dict:
					doc_dict[key] = value
					execution_log.append(f"   ✓ **Added default {key}:** `{value}`")
			
			# Ensure child tables are properly initialized as lists
			if "fields" not in doc_dict:
				doc_dict["fields"] = []
				execution_log.append(f"   ✓ **Initialized empty fields array**")
			elif not isinstance(doc_dict["fields"], list):
				execution_log.append(f"   ⚠️ **Warning:** Converting fields to list format")
				doc_dict["fields"] = []
			
			if "permissions" not in doc_dict:
				doc_dict["permissions"] = []
				execution_log.append(f"   ✓ **Initialized empty permissions array**")
			elif not isinstance(doc_dict["permissions"], list):
				execution_log.append(f"   ⚠️ **Warning:** Converting permissions to list format")
				doc_dict["permissions"] = []
			
			# Add default permission for System Manager if none provided
			if not doc_dict["permissions"]:
				doc_dict["permissions"] = [{
					"role": "System Manager",
					"read": 1,
					"write": 1,
					"create": 1,
					"delete": 1,
					"share": 1,
					"report": 1,
					"export": 1,
					"import": 1
				}]
				execution_log.append(f"   ✓ **Added default System Manager permissions**")
			
			execution_log.append(f"📋 **Final DocType definition:** {json.dumps(doc_dict, indent=2)}")
		
		# Create document using official Frappe API
		# Pattern: doc = frappe.get_doc(dict) - from official documentation
		execution_log.append(f"⚡ **Executing:** `frappe.get_doc(doc_dict)` - Official API pattern")
		doc = frappe.get_doc(doc_dict)
		
		# Validate that document was created successfully
		if doc is None:
			execution_log.append(f"❌ **Error:** Failed to create document instance")
			return {
				"success": False,
				"error": f"Failed to create new document of type '{doctype}'",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Success:** Document instance created (type: {type(doc).__name__})")
		
		# Insert the document using official API with proper validation
		# Pattern: doc.insert() - from official documentation
		execution_log.append(f"💾 **Executing:** `doc.insert()` - Official API method")
		
		try:
			# Use official insert method with standard validation
			# Following patterns from https://docs.frappe.io/framework/user/en/api/document
			doc.insert(
				ignore_permissions=False,  # Respect user permissions
				ignore_links=False,       # Validate all link fields
				ignore_if_duplicate=False,  # Raise error for duplicates
				ignore_mandatory=False    # Validate all mandatory fields
			)
			execution_log.append(f"✅ **Success:** Document inserted successfully using doc.insert()")
			
		except frappe.DuplicateEntryError as e:
			execution_log.append(f"❌ **Error:** Duplicate entry - {str(e)}")
			return {
				"success": False,
				"error": f"Duplicate entry: {str(e)}",
				"execution_log": execution_log
			}
		except frappe.MandatoryError as e:
			execution_log.append(f"❌ **Error:** Mandatory fields missing - {str(e)}")
			return {
				"success": False,
				"error": f"Mandatory fields missing: {str(e)}",
				"execution_log": execution_log
			}
		except frappe.ValidationError as e:
			execution_log.append(f"❌ **Error:** Validation failed - {str(e)}")
			return {
				"success": False,
				"error": f"Validation error: {str(e)}",
				"execution_log": execution_log
			}
		except frappe.LinkValidationError as e:
			execution_log.append(f"❌ **Error:** Link validation failed - {str(e)}")
			return {
				"success": False,
				"error": f"Link validation error: {str(e)}",
				"execution_log": execution_log
			}
		except frappe.PermissionError as e:
			execution_log.append(f"❌ **Error:** Permission denied - {str(e)}")
			return {
				"success": False,
				"error": f"Permission denied: {str(e)}",
				"execution_log": execution_log
			}
		
		# Validate that insertion was successful and name was assigned
		if not hasattr(doc, 'name') or not doc.name:
			execution_log.append(f"❌ **Error:** Document inserted but no name assigned")
			return {
				"success": False,
				"error": "Document insertion failed - no name assigned",
				"execution_log": execution_log
			}
		
		execution_log.append(f"🎉 **Success:** Document created with name: `{doc.name}`")
		
		# Commit the transaction to ensure persistence
		execution_log.append(f"💾 **Executing:** `frappe.db.commit()` - Ensuring persistence")
		frappe.db.commit()
		execution_log.append(f"✅ **Success:** Transaction committed")
		
		# Get final document data using official API methods
		execution_log.append(f"📊 **Fetching final document data using official API...**")
		try:
			# Use as_dict() method from official API documentation
			final_data = doc.as_dict()
			execution_log.append(f"✅ **Success:** Retrieved {len(final_data)} fields using doc.as_dict()")
		except Exception as data_error:
			execution_log.append(f"⚠️ **Warning:** Could not retrieve full document data: {str(data_error)}")
			# Fallback to basic document info
			final_data = {
				"name": doc.name, 
				"doctype": doctype,
				"creation": getattr(doc, 'creation', None),
				"modified": getattr(doc, 'modified', None)
			}
		
		execution_log.append(f"✅ **Complete:** Document successfully created and committed to database")
		
		return {
			"success": True,
			"message": f"Successfully created {doctype}: {doc.name}",
			"document_name": doc.name,
			"document_data": final_data,
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		execution_log.append(f"🔍 **Error type:** {type(e).__name__}")
		frappe.log_error(f"Error creating {doctype}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def update_document(doctype: str, name: str, doc_data: dict) -> Dict[str, Any]:
	"""Update an existing document in Frappe using the official Document API.
	
	This function follows the official Frappe Document API patterns from
	https://docs.frappe.io/framework/user/en/api/document:
	- Uses frappe.get_doc(doctype, name) to retrieve existing document
	- Uses doc.save() to persist changes
	- Proper validation and error handling
	
	Args:
		doctype: The DocType name
		name: The document name/ID to update
		doc_data: Dictionary containing the fields to update
	"""
	execution_log = []
	try:
		execution_log.append(f"🔄 **Starting document update using official Frappe Document API**")
		execution_log.append(f"📝 **DocType:** {doctype}")
		execution_log.append(f"🔍 **Document:** {name}")
		execution_log.append(f"📋 **Updates:** {json.dumps(doc_data, indent=2)}")
		
		# Validate input parameters
		if not doctype or not isinstance(doctype, str):
			execution_log.append(f"❌ **Error:** Invalid or missing DocType")
			return {
				"success": False,
				"error": "DocType is required and must be a string",
				"execution_log": execution_log
			}
		
		if not name or not isinstance(name, str):
			execution_log.append(f"❌ **Error:** Invalid or missing document name")
			return {
				"success": False,
				"error": "Document name is required and must be a string",
				"execution_log": execution_log
			}
		
		if not isinstance(doc_data, dict):
			execution_log.append(f"❌ **Error:** Document data must be a dictionary")
			return {
				"success": False,
				"error": "Document data must be a dictionary",
				"execution_log": execution_log
			}
		
		# Check if document exists before attempting update
		execution_log.append(f"🔍 **Checking document existence...**")
		if not frappe.db.exists(doctype, name):
			execution_log.append(f"❌ **Error:** Document {name} does not exist in {doctype}")
			return {
				"success": False,
				"error": f"Document '{name}' does not exist in DocType '{doctype}'",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Validated:** Document exists")
		
		# Get the existing document using official API
		# Pattern: doc = frappe.get_doc(doctype, name) - from official documentation
		execution_log.append(f"📥 **Executing:** `frappe.get_doc('{doctype}', '{name}')` - Official API pattern")
		doc = frappe.get_doc(doctype, name)
		execution_log.append(f"✅ **Success:** Document retrieved successfully")
		
		# Store original values for comparison (using doc.get_doc_before_save pattern)
		execution_log.append(f"🔧 **Updating field values...**")
		updated_fields = []
		field_changes = []
		
		for field, value in doc_data.items():
			if hasattr(doc, field):
				old_value = getattr(doc, field, None)
				setattr(doc, field, value)
				updated_fields.append(field)
				field_changes.append({
					"field": field,
					"old_value": old_value,
					"new_value": value
				})
				execution_log.append(f"   ✓ **{field}:** `{old_value}` → `{value}`")
			else:
				execution_log.append(f"   ⚠️  **Warning:** Field '{field}' not found in {doctype}")
		
		if not updated_fields:
			execution_log.append(f"⚠️ **Warning:** No valid fields found to update")
			return {
				"success": False,
				"error": "No valid fields found to update",
				"execution_log": execution_log
			}
		
		# Save the document using official API
		# Pattern: doc.save() - from official documentation
		execution_log.append(f"💾 **Executing:** `doc.save()` - Official API method")
		
		try:
			doc.save(
				ignore_permissions=False,  # Respect user permissions
				ignore_version=False       # Create version record for tracking
			)
			execution_log.append(f"✅ **Success:** Document saved successfully using doc.save()")
		except frappe.ValidationError as e:
			execution_log.append(f"❌ **Error:** Validation failed - {str(e)}")
			return {
				"success": False,
				"error": f"Validation error: {str(e)}",
				"execution_log": execution_log
			}
		except frappe.PermissionError as e:
			execution_log.append(f"❌ **Error:** Permission denied - {str(e)}")
			return {
				"success": False,
				"error": f"Permission denied: {str(e)}",
				"execution_log": execution_log
			}
		
		execution_log.append(f"🎉 **Success:** Document updated - {len(updated_fields)} fields modified")
		
		# Commit the transaction to ensure persistence
		execution_log.append(f"💾 **Executing:** `frappe.db.commit()` - Ensuring persistence")
		frappe.db.commit()
		execution_log.append(f"✅ **Success:** Transaction committed")
		
		# Get final document data using official API methods
		execution_log.append(f"📊 **Fetching updated document data using official API...**")
		try:
			# Use as_dict() method from official API documentation
			final_data = doc.as_dict()
			execution_log.append(f"✅ **Success:** Retrieved {len(final_data)} fields using doc.as_dict()")
		except Exception as data_error:
			execution_log.append(f"⚠️ **Warning:** Could not retrieve full document data: {str(data_error)}")
			# Fallback to basic document info
			final_data = {
				"name": doc.name, 
				"doctype": doctype,
				"modified": getattr(doc, 'modified', None)
			}
		
		execution_log.append(f"✅ **Complete:** Document successfully updated and committed to database")
		
		return {
			"success": True,
			"message": f"Successfully updated {doctype}: {name}",
			"document_name": name,
			"document_data": final_data,
			"updated_fields": updated_fields,
			"field_changes": field_changes,
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		execution_log.append(f"🔍 **Error type:** {type(e).__name__}")
		frappe.log_error(f"Error updating {doctype} {name}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def delete_document(doctype: str, name: str) -> Dict[str, Any]:
	"""Delete a document from Frappe using the official Document API.
	
	This function follows the official Frappe Document API patterns from
	https://docs.frappe.io/framework/user/en/api/document:
	- Uses frappe.delete_doc(doctype, name) for deletion
	- Proper validation and error handling
	- Verifies deletion completion
	
	Args:
		doctype: The DocType name
		name: The document name/ID to delete
	"""
	execution_log = []
	try:
		execution_log.append(f"🗑️ **Starting document deletion using official Frappe Document API**")
		execution_log.append(f"📝 **DocType:** {doctype}")
		execution_log.append(f"🔍 **Document:** {name}")
		
		# Validate input parameters
		if not doctype or not isinstance(doctype, str):
			execution_log.append(f"❌ **Error:** Invalid or missing DocType")
			return {
				"success": False,
				"error": "DocType is required and must be a string",
				"execution_log": execution_log
			}
		
		if not name or not isinstance(name, str):
			execution_log.append(f"❌ **Error:** Invalid or missing document name")
			return {
				"success": False,
				"error": "Document name is required and must be a string",
				"execution_log": execution_log
			}
		
		# Check if document exists first
		execution_log.append(f"🔍 **Checking if document exists...**")
		if not frappe.db.exists(doctype, name):
			execution_log.append(f"❌ **Error:** Document {name} does not exist in {doctype}")
			return {
				"success": False,
				"error": f"Document '{name}' does not exist in DocType '{doctype}'",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Confirmed:** Document exists and can be deleted")
		
		# Optional: Get document info before deletion for logging
		try:
			execution_log.append(f"📋 **Retrieving document info before deletion...**")
			doc_info = frappe.get_value(doctype, name, ['creation', 'modified', 'modified_by'], as_dict=True)
			if doc_info:
				execution_log.append(f"   ℹ️  **Created:** {doc_info.get('creation')}")
				execution_log.append(f"   ℹ️  **Modified:** {doc_info.get('modified')}")
				execution_log.append(f"   ℹ️  **Modified by:** {doc_info.get('modified_by')}")
		except Exception:
			execution_log.append(f"   ⚠️  **Warning:** Could not retrieve document metadata")
		
		# Delete the document using official API
		# Pattern: frappe.delete_doc(doctype, name) - from official documentation
		execution_log.append(f"💥 **Executing:** `frappe.delete_doc('{doctype}', '{name}')` - Official API method")
		
		try:
			frappe.delete_doc(doctype, name)
			execution_log.append(f"✅ **Success:** Document deleted successfully using frappe.delete_doc()")
		except frappe.PermissionError as e:
			execution_log.append(f"❌ **Error:** Permission denied - {str(e)}")
			return {
				"success": False,
				"error": f"Permission denied: {str(e)}",
				"execution_log": execution_log
			}
		except frappe.LinkExistsError as e:
			execution_log.append(f"❌ **Error:** Cannot delete - linked documents exist - {str(e)}")
			return {
				"success": False,
				"error": f"Cannot delete: linked documents exist - {str(e)}",
				"execution_log": execution_log
			}
		
		execution_log.append(f"🎉 **Success:** Document permanently deleted")
		
		# Commit the transaction to ensure persistence
		execution_log.append(f"💾 **Executing:** `frappe.db.commit()` - Ensuring persistence")
		frappe.db.commit()
		execution_log.append(f"✅ **Success:** Transaction committed")
		
		# Verify deletion was successful
		execution_log.append(f"🔍 **Verifying deletion...**")
		if not frappe.db.exists(doctype, name):
			execution_log.append(f"✅ **Confirmed:** Document no longer exists in database")
		else:
			execution_log.append(f"⚠️  **Warning:** Document still exists after deletion attempt")
			return {
				"success": False,
				"error": "Document deletion verification failed - document still exists",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Complete:** Deletion process completed successfully")
		
		return {
			"success": True,
			"message": f"Successfully deleted {doctype}: {name}",
			"document_name": name,
			"doctype": doctype,
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		execution_log.append(f"🔍 **Error type:** {type(e).__name__}")
		frappe.log_error(f"Error deleting {doctype} {name}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def modify_doctype_field(doctype: str, field_name: str, field_properties: dict) -> Dict[str, Any]:
	"""Modify a specific field in a DocType definition.
	
	Args:
		doctype: The DocType name to modify
		field_name: The fieldname to modify
		field_properties: Dictionary of field properties to update
	"""
	execution_log = []
	try:
		execution_log.append(f"🔧 **Starting DocType field modification**")
		execution_log.append(f"📝 **DocType:** {doctype}")
		execution_log.append(f"🔍 **Field:** {field_name}")
		execution_log.append(f"📋 **Properties:** {json.dumps(field_properties, indent=2)}")
		
		# Get the DocType document
		execution_log.append(f"📥 **Fetching DocType definition...**")
		doctype_doc = frappe.get_doc("DocType", doctype)
		execution_log.append(f"✅ **Success:** DocType definition retrieved")
		
		# Find the field to modify
		field_found = False
		for field in doctype_doc.fields:
			if field.fieldname == field_name:
				field_found = True
				execution_log.append(f"🎯 **Found field:** {field_name} (current type: {field.fieldtype})")
				
				# Update field properties
				for prop, value in field_properties.items():
					old_value = getattr(field, prop, None)
					setattr(field, prop, value)
					execution_log.append(f"   ✓ **{prop}:** `{old_value}` → `{value}`")
				
				break
		
		if not field_found:
			execution_log.append(f"❌ **Error:** Field '{field_name}' not found in DocType '{doctype}'")
			return {
				"success": False,
				"error": f"Field '{field_name}' not found in DocType '{doctype}'",
				"execution_log": execution_log
			}
		
		# Save the DocType
		execution_log.append(f"💾 **Saving DocType changes...**")
		doctype_doc.save()
		execution_log.append(f"✅ **Success:** DocType saved successfully")
		
		# Commit the changes
		execution_log.append(f"💾 **Committing changes to database...**")
		frappe.db.commit()
		execution_log.append(f"✅ **Success:** Changes committed")
		
		execution_log.append(f"🎉 **Complete:** Field modification successful")
		
		return {
			"success": True,
			"message": f"Successfully modified field '{field_name}' in DocType '{doctype}'",
			"doctype": doctype,
			"field_name": field_name,
			"updated_properties": field_properties,
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		execution_log.append(f"🔍 **Error type:** {type(e).__name__}")
		frappe.log_error(f"Error modifying field {field_name} in {doctype}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def get_document(doctype: str, name: str, fields: Optional[str] = None) -> Dict[str, Any]:
	"""Get a single document from Frappe using the official Document API.
	
	This function follows the official Frappe Document API patterns from
	https://docs.frappe.io/framework/user/en/api/document:
	- Uses frappe.get_doc(doctype, name) for complete documents
	- Uses frappe.get_value() for specific fields
	- Proper validation and error handling
	
	Args:
		doctype: The DocType name
		name: The document name/ID to retrieve
		fields: Comma-separated list of fields to retrieve (optional)
	"""
	execution_log = []
	try:
		execution_log.append(f"📥 **Starting document retrieval using official Frappe Document API**")
		execution_log.append(f"📝 **DocType:** {doctype}")
		execution_log.append(f"🔍 **Document:** {name}")
		
		# Validate input parameters
		if not doctype or not isinstance(doctype, str):
			execution_log.append(f"❌ **Error:** Invalid or missing DocType")
			return {
				"success": False,
				"error": "DocType is required and must be a string",
				"execution_log": execution_log
			}
		
		if not name or not isinstance(name, str):
			execution_log.append(f"❌ **Error:** Invalid or missing document name")
			return {
				"success": False,
				"error": "Document name is required and must be a string",
				"execution_log": execution_log
			}
		
		# Check if document exists
		execution_log.append(f"� **Checking document existence...**")
		if not frappe.db.exists(doctype, name):
			execution_log.append(f"❌ **Error:** Document {name} does not exist in {doctype}")
			return {
				"success": False,
				"error": f"Document '{name}' does not exist in DocType '{doctype}'",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Validated:** Document exists")
		
		if fields:
			field_list = [f.strip() for f in fields.split(',')]
			execution_log.append(f"� **Fields requested:** {field_list}")
			
			# Use frappe.get_value for specific fields - Official API pattern
			execution_log.append(f"�🔧 **Executing:** `frappe.get_value('{doctype}', '{name}', fields)` - Official API pattern")
			try:
				doc_data = frappe.get_value(doctype, name, field_list, as_dict=True)
				if doc_data is None:
					execution_log.append(f"❌ **Error:** Document not found or no access")
					return {
						"success": False,
						"error": f"Document '{name}' not found or no access permission",
						"execution_log": execution_log
					}
				execution_log.append(f"✅ **Success:** Retrieved {len(field_list)} specific fields")
			except frappe.PermissionError as e:
				execution_log.append(f"❌ **Error:** Permission denied - {str(e)}")
				return {
					"success": False,
					"error": f"Permission denied: {str(e)}",
					"execution_log": execution_log
				}
		else:
			execution_log.append(f"� **Fields:** All fields (complete document)")
			
			# Use frappe.get_doc for complete document - Official API pattern
			execution_log.append(f"�📥 **Executing:** `frappe.get_doc('{doctype}', '{name}')` - Official API pattern")
			try:
				doc = frappe.get_doc(doctype, name)
				
				# Use as_dict() method from official API documentation
				execution_log.append(f"📊 **Executing:** `doc.as_dict()` - Official API method")
				doc_data = doc.as_dict()
				execution_log.append(f"✅ **Success:** Retrieved complete document with {len(doc_data)} fields")
			except frappe.PermissionError as e:
				execution_log.append(f"❌ **Error:** Permission denied - {str(e)}")
				return {
					"success": False,
					"error": f"Permission denied: {str(e)}",
					"execution_log": execution_log
				}
			except frappe.DoesNotExistError as e:
				execution_log.append(f"❌ **Error:** Document does not exist - {str(e)}")
				return {
					"success": False,
					"error": f"Document does not exist: {str(e)}",
					"execution_log": execution_log
				}
		
		# Validate retrieved data
		if not doc_data:
			execution_log.append(f"❌ **Error:** No data retrieved from document")
			return {
				"success": False,
				"error": "No data retrieved from document",
				"execution_log": execution_log
			}
		
		execution_log.append(f"📊 **Document size:** {len(str(doc_data))} characters")
		execution_log.append(f"✅ **Complete:** Document successfully retrieved using official API")
		
		return {
			"success": True,
			"message": f"Successfully retrieved {doctype}: {name}",
			"document_name": name,
			"document_data": doc_data,
			"field_count": len(doc_data) if doc_data else 0,
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		execution_log.append(f"🔍 **Error type:** {type(e).__name__}")
		frappe.log_error(f"Error getting {doctype} {name}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def list_documents(doctype: str, filters: Optional[dict] = None, fields: Optional[str] = None, 
				  limit: int = 20, order_by: Optional[str] = None) -> Dict[str, Any]:
	"""List documents from Frappe using the official Document API.
	
	This function follows the official Frappe Document API patterns:
	- Uses frappe.get_all() for document listing
	- Proper validation and error handling
	- Supports filters, field selection, and ordering
	
	Args:
		doctype: The DocType name
		filters: Dictionary of filters to apply
		fields: Comma-separated list of fields to retrieve
		limit: Maximum number of documents to return
		order_by: Field to order by
	"""
	execution_log = []
	try:
		execution_log.append(f"📋 **Starting document listing using official Frappe Document API**")
		execution_log.append(f"📝 **DocType:** {doctype}")
		execution_log.append(f"🔍 **Filters:** {json.dumps(filters or {}, indent=2)}")
		execution_log.append(f"📊 **Limit:** {limit}")
		
		# Validate input parameters
		if not doctype or not isinstance(doctype, str):
			execution_log.append(f"❌ **Error:** Invalid or missing DocType")
			return {
				"success": False,
				"error": "DocType is required and must be a string",
				"execution_log": execution_log
			}
		
		if limit <= 0:
			limit = 20
			execution_log.append(f"⚠️ **Warning:** Invalid limit, using default: 20")
		
		# Check if DocType exists
		execution_log.append(f"🔍 **Validating DocType existence...**")
		if not frappe.db.exists("DocType", doctype):
			execution_log.append(f"❌ **Error:** DocType '{doctype}' does not exist")
			return {
				"success": False,
				"error": f"DocType '{doctype}' does not exist in the system",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Validated:** DocType '{doctype}' exists")
		
		# Process field list
		field_list = None
		if fields:
			field_list = [f.strip() for f in fields.split(',')]
			execution_log.append(f"📋 **Fields:** {field_list}")
		else:
			execution_log.append(f"📋 **Fields:** Default fields (name, creation, modified)")
		
		if order_by:
			execution_log.append(f"🔄 **Order by:** {order_by}")
		
		# Execute query using official API
		# Pattern: frappe.get_all() - from official documentation
		execution_log.append(f"🔍 **Executing:** `frappe.get_all('{doctype}', ...)` - Official API pattern")
		
		try:
			docs = frappe.get_all(
				doctype,
				filters=filters or {},
				fields=field_list,
				limit=limit,
				order_by=order_by
			)
			execution_log.append(f"✅ **Success:** Retrieved {len(docs)} documents using frappe.get_all()")
		except frappe.PermissionError as e:
			execution_log.append(f"❌ **Error:** Permission denied - {str(e)}")
			return {
				"success": False,
				"error": f"Permission denied: {str(e)}",
				"execution_log": execution_log
			}
		
		# Log result summary
		if docs:
			execution_log.append(f"📊 **Sample document fields:** {list(docs[0].keys()) if docs else []}")
			execution_log.append(f"📊 **First document:** {docs[0].get('name', 'Unknown') if docs else 'None'}")
		else:
			execution_log.append(f"📊 **Result:** No documents found matching the criteria")
		
		execution_log.append(f"✅ **Complete:** Document listing completed successfully using official API")
		
		return {
			"success": True,
			"message": f"Successfully retrieved {len(docs)} {doctype} documents",
			"count": len(docs),
			"documents": docs,
			"query_info": {
				"doctype": doctype,
				"filters": filters or {},
				"limit": limit,
				"order_by": order_by,
				"fields": field_list
			},
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		execution_log.append(f"🔍 **Error type:** {type(e).__name__}")
		frappe.log_error(f"Error listing {doctype}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def create_user(email: str, first_name: str, last_name: Optional[str] = None, 
			   send_welcome_email: bool = True, role_profiles: Optional[List[str]] = None) -> Dict[str, Any]:
	"""Create a new user in the system.
	
	Args:
		email: User's email address (will be the username)
		first_name: User's first name
		last_name: User's last name (optional)
		send_welcome_email: Whether to send welcome email
		role_profiles: List of role profiles to assign
	"""
	execution_log = []
	try:
		execution_log.append(f"👤 **Starting user creation process**")
		execution_log.append(f"📧 **Email:** {email}")
		execution_log.append(f"👤 **Name:** {first_name} {last_name or ''}")
		execution_log.append(f"📬 **Send welcome email:** {send_welcome_email}")
		if role_profiles:
			execution_log.append(f"🔐 **Role profiles:** {role_profiles}")
		
		# Check if user already exists
		execution_log.append(f"🔍 **Checking if user already exists...**")
		if frappe.db.exists("User", email):
			execution_log.append(f"❌ **Error:** User with email {email} already exists")
			return {
				"success": False,
				"error": f"User with email {email} already exists",
				"execution_log": execution_log
			}
		
		execution_log.append(f"✅ **Confirmed:** Email is available")
		
		# Create user document
		user_data = {
			"email": email,
			"first_name": first_name,
			"send_welcome_email": 1 if send_welcome_email else 0,
			"enabled": 1
		}
		
		if last_name:
			user_data["last_name"] = last_name
		
		execution_log.append(f"⚡ **Executing:** `frappe.new_doc('User')`")
		user = frappe.new_doc("User")
		execution_log.append(f"✅ **Success:** User document instance created")
		
		execution_log.append(f"🔧 **Setting user data...**")
		for field, value in user_data.items():
			setattr(user, field, value)
			execution_log.append(f"   ✓ **{field}:** `{value}`")
		
		# Add role profiles if provided
		if role_profiles:
			execution_log.append(f"🔐 **Assigning role profiles...**")
			for role_profile in role_profiles:
				user.append("role_profile_name", {"role_profile": role_profile})
				execution_log.append(f"   ✓ **Role profile:** {role_profile}")
		
		execution_log.append(f"💾 **Executing:** `user.insert()`")
		user.insert()
		execution_log.append(f"🎉 **Success:** User created with name: `{user.name}`")
		
		# Get final user data
		execution_log.append(f"📊 **Fetching final user data...**")
		final_data = user.as_dict()
		execution_log.append(f"✅ **Complete:** User successfully created")
		
		return {
			"success": True,
			"message": f"Successfully created user: {email}",
			"user_name": email,
			"user_data": final_data,
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		frappe.log_error(f"Error creating user {email}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def bulk_create_documents(doctype: str, documents_data: List[dict]) -> Dict[str, Any]:
	"""Create multiple documents at once.
	
	Args:
		doctype: The DocType name
		documents_data: List of dictionaries containing document data
	"""
	execution_log = []
	try:
		execution_log.append(f"📦 **Starting bulk document creation**")
		execution_log.append(f"📝 **DocType:** {doctype}")
		execution_log.append(f"📊 **Documents to create:** {len(documents_data)}")
		
		created_docs = []
		errors = []
		
		execution_log.append(f"🔄 **Processing documents...**")
		for i, doc_data in enumerate(documents_data):
			try:
				execution_log.append(f"   📄 **Document {i+1}/{len(documents_data)}:** Processing...")
				doc = frappe.new_doc(doctype)
				
				for field, value in doc_data.items():
					if hasattr(doc, field):
						setattr(doc, field, value)
				
				doc.insert()
				created_docs.append({
					"name": doc.name,
					"data": doc.as_dict()
				})
				execution_log.append(f"   ✅ **Document {i+1}:** Created successfully as '{doc.name}'")
				
			except Exception as e:
				error_info = {
					"index": i,
					"data": doc_data,
					"error": str(e)
				}
				errors.append(error_info)
				execution_log.append(f"   ❌ **Document {i+1}:** Failed - {str(e)}")
		
		execution_log.append(f"📊 **Summary:**")
		execution_log.append(f"   ✅ **Successfully created:** {len(created_docs)} documents")
		execution_log.append(f"   ❌ **Failed:** {len(errors)} documents")
		
		if created_docs:
			execution_log.append(f"🎉 **Created documents:** {[doc['name'] for doc in created_docs]}")
		
		execution_log.append(f"✅ **Complete:** Bulk creation process finished")
		
		return {
			"success": True,
			"created_count": len(created_docs),
			"error_count": len(errors),
			"created_documents": created_docs,
			"errors": errors,
			"execution_log": execution_log
		}
		
	except Exception as e:
		execution_log.append(f"❌ **Critical error occurred:** {str(e)}")
		frappe.log_error(f"Error in bulk create for {doctype}: {str(e)}")
		return {
			"success": False, 
			"error": str(e),
			"execution_log": execution_log
		}


def execute_frappe_method_direct(method: str, args: dict = None) -> Dict[str, Any]:
	"""Execute any Frappe method directly.
	
	Args:
		method: The method path (e.g., 'frappe.core.doctype.user.user.get_user_info')
		args: Arguments to pass to the method
	"""
	execution_log = []
	try:
		import importlib
		
		execution_log.append(f"⚡ **Starting method execution**")
		execution_log.append(f"📝 **Method:** {method}")
		if args:
			execution_log.append(f"📋 **Arguments:** {json.dumps(args, indent=2)}")
		else:
			execution_log.append(f"📋 **Arguments:** None")
		
		# Split method path
		execution_log.append(f"🔧 **Parsing method path...**")
		if '.' not in method:
			execution_log.append(f"❌ **Error:** Invalid method path format")
			return {
				"success": False,
				"error": "Invalid method path. Expected format: 'module.path.method_name'",
				"execution_log": execution_log
			}
		
		module_path, method_name = method.rsplit('.', 1)
		execution_log.append(f"   📁 **Module:** {module_path}")
		execution_log.append(f"   🔧 **Method:** {method_name}")
		
		# Import module and get method
		execution_log.append(f"📥 **Importing module:** {module_path}")
		module = importlib.import_module(module_path)
		execution_log.append(f"✅ **Module imported successfully**")
		
		execution_log.append(f"🔍 **Getting method:** {method_name}")
		if not hasattr(module, method_name):
			execution_log.append(f"❌ **Error:** Method '{method_name}' not found in module")
			return {
				"success": False,
				"error": f"Method '{method_name}' not found in module '{module_path}'",
				"execution_log": execution_log
			}
		
		func = getattr(module, method_name)
		execution_log.append(f"✅ **Method found and accessible**")
		
		# Execute method
		execution_log.append(f"⚡ **Executing method...**")
		if args:
			result = func(**args)
			execution_log.append(f"✅ **Method executed with arguments**")
		else:
			result = func()
			execution_log.append(f"✅ **Method executed without arguments**")
		
		execution_log.append(f"📊 **Result type:** {type(result).__name__}")
		execution_log.append(f"📊 **Result size:** {len(str(result))} characters")
		execution_log.append(f"✅ **Complete:** Method execution successful")
		
		return {
			"success": True,
			"method": method,
			"result": result,
			"result_type": type(result).__name__,
			"execution_log": execution_log
		}
		
	except ImportError as e:
		execution_log.append(f"❌ **Import error:** {str(e)}")
		return {
			"success": False,
			"error": f"Cannot import module: {str(e)}",
			"execution_log": execution_log
		}
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		frappe.log_error(f"Error executing method {method}: {str(e)}")
		return {
			"success": False,
			"error": str(e),
			"execution_log": execution_log
		}
