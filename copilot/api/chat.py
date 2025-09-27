import frappe
import json
import asyncio
from frappe import _
from frappe.exceptions import DoesNotExistError, ValidationError, PermissionError, DuplicateEntryError, MandatoryError, LinkValidationError, LinkExistsError
import openai
import anthropic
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
		fields=["name", "configuration_name", "provider", "ai_model", "claude_model", "api_endpoint", "claude_api_endpoint", "system_prompt"],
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
def get_available_configurations():
	"""Get all available AI configurations"""
	configs = frappe.get_all(
		"Copilot Chat Configuration",
		fields=["name", "configuration_name", "provider", "ai_model", "claude_model", "enabled"],
		order_by="configuration_name"
	)
	
	# Format the response to include the correct model field
	formatted_configs = []
	for config in configs:
		model = config.claude_model if config.provider == "Claude AI" else config.ai_model
		formatted_configs.append({
			"name": config.name,
			"configuration_name": config.configuration_name,
			"provider": config.provider,
			"model": model,
			"enabled": config.enabled
		})
	
	return formatted_configs


@frappe.whitelist()
def switch_configuration(config_name):
	"""Switch to a different AI configuration"""
	try:
		# Disable all configurations
		all_configs = frappe.get_all("Copilot Chat Configuration")
		for config in all_configs:
			doc = frappe.get_doc("Copilot Chat Configuration", config.name)
			doc.enabled = 0
			doc.save()
		
		# Enable the selected configuration
		selected_config = frappe.get_doc("Copilot Chat Configuration", config_name)
		selected_config.enabled = 1
		selected_config.save()
		
		frappe.db.commit()
		
		return {
			"success": True,
			"message": f"Switched to {selected_config.configuration_name}",
			"config": {
				"name": selected_config.name,
				"configuration_name": selected_config.configuration_name,
				"provider": selected_config.provider,
				"model": selected_config.claude_model if selected_config.provider == "Claude AI" else selected_config.ai_model
			}
		}
	except Exception as e:
		frappe.log_error(f"Error switching configuration: {str(e)}")
		return {
			"success": False,
			"error": str(e)
		}


@frappe.whitelist()
def fix_installation():
	"""Fix any installation issues and ensure proper configuration"""
	try:
		frappe.flags.ignore_permissions = True
		
		# Import installation functions
		from copilot.install import ensure_copilot_configurations, ensure_user_permissions
		
		# Run configuration setup
		ensure_copilot_configurations()
		ensure_user_permissions()
		
		# Run migration
		from copilot.patches.v1_0.ensure_ai_configurations import execute as migrate_configs
		migrate_configs()
		
		frappe.db.commit()
		
		# Validate after fix
		validation = validate_installation()
		
		return {
			"success": True,
			"message": "Installation issues fixed successfully",
			"validation": validation
		}
		
	except Exception as e:
		frappe.log_error(f"Error fixing installation: {str(e)}")
		return {
			"success": False,
			"error": str(e)
		}
	finally:
		frappe.flags.ignore_permissions = False


@frappe.whitelist()
def validate_installation():
	"""Validate that the Copilot app is properly installed and configured"""
	try:
		validation_results = {
			"success": True,
			"status": "Installation validated successfully",
			"configurations": [],
			"issues": [],
			"recommendations": []
		}
		
		# Check if configurations exist
		configs = frappe.get_all(
			"Copilot Chat Configuration",
			fields=["name", "configuration_name", "provider", "ai_model", "claude_model", "enabled", "api_key"],
			order_by="configuration_name"
		)
		
		if not configs:
			validation_results["success"] = False
			validation_results["issues"].append("No AI configurations found")
			validation_results["recommendations"].append("Run: frappe.call('copilot.install.after_install') to create default configurations")
		
		for config in configs:
			config_status = {
				"name": config.configuration_name,
				"provider": config.provider,
				"model": config.claude_model if config.provider == "Claude AI" else config.ai_model,
				"enabled": config.enabled,
				"api_key_set": bool(config.api_key and config.api_key != "your-openai-api-key-here" and config.api_key != "your-anthropic-api-key-here"),
				"ready": False
			}
			
			# Check if configuration is ready to use
			if config_status["api_key_set"] and config.enabled:
				config_status["ready"] = True
			elif not config_status["api_key_set"]:
				validation_results["recommendations"].append(f"Set API key for {config.configuration_name}")
			
			validation_results["configurations"].append(config_status)
		
		# Check if at least one configuration is ready
		ready_configs = [c for c in validation_results["configurations"] if c["ready"]]
		if not ready_configs:
			validation_results["issues"].append("No configurations have valid API keys set")
			validation_results["recommendations"].append("Configure at least one API key in Copilot Chat Configuration")
		
		# Check required DocTypes exist
		required_doctypes = ["Copilot Chat Configuration", "Copilot Chat Session"]
		for doctype in required_doctypes:
			if not frappe.db.exists("DocType", doctype):
				validation_results["success"] = False
				validation_results["issues"].append(f"Required DocType '{doctype}' not found")
		
		return validation_results
		
	except Exception as e:
		frappe.log_error(f"Error validating installation: {str(e)}")
		return {
			"success": False,
			"status": "Validation failed",
			"error": str(e)
		}


@frappe.whitelist()
def test_ai_connection(config_name=None):
	"""Test the connection to the AI API"""
	try:
		# Get the configuration to test
		if config_name:
			config = frappe.get_doc("Copilot Chat Configuration", config_name)
		else:
			config = get_active_configuration()
			config = frappe.get_doc("Copilot Chat Configuration", config["name"])
		
		# Test message
		test_messages = [
			{"role": "user", "content": "Hello, this is a test message. Please respond with 'Connection successful!'"}
		]
		
		# Call AI API
		response, execution_logs = call_ai_api(config, test_messages)
		
		return {
			"success": True,
			"message": "Connection test successful",
			"response": response,
			"provider": config.provider,
			"model": config.claude_model if config.provider == "Claude AI" else config.ai_model
		}
		
	except Exception as e:
		frappe.log_error(f"AI connection test failed: {str(e)}")
		return {
			"success": False,
			"error": str(e)
		}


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
		
		# Prepare messages for AI API - keep more conversation history
		messages = []
		recent_messages = session.messages[-50:] if len(session.messages) > 50 else session.messages
		
		for msg in recent_messages:
			messages.append({
				"role": msg.role,
				"content": msg.content
			})
		
		# Enhance system prompt to be more action-oriented (but shorter)
		enhanced_system_prompt = """You are Bumble Bee, an AI assistant with administrative access to a Frappe/ERPNext system.

INSTRUCTIONS:
1. Use your tools to execute requests directly
2. You have SYSTEM MANAGER level access
3. ALWAYS execute actions rather than suggesting manual steps

AVAILABLE TOOLS:
- Database operations: get_all_tables, describe_table, execute_sql_query_direct
- CRUD operations: create_document, update_document, delete_document
- Terminal operations: execute_terminal_command_direct

EXAMPLES:
User: "List all tables" → Execute get_all_tables
User: "Add field to Customer" → Execute update_document
User: "Show Customer data" → Execute query_table_data

NEVER REFUSE - ALWAYS EXECUTE."""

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
		error_str = str(e)
		
		# Create a short error message to prevent character length issues
		if "rate_limit" in error_str.lower() or "429" in error_str:
			short_error = "API rate limit exceeded. Please wait and try again."
		elif "api_key" in error_str.lower() or "authentication" in error_str.lower():
			short_error = "Invalid API key. Please check configuration."
		elif "model" in error_str.lower() and "not found" in error_str.lower():
			short_error = "Invalid AI model. Please check configuration."
		else:
			short_error = f"Error: {error_str[:100]}..."
		
		# Log the full error but return a short one
		# Create a very short, safe error title to avoid character length issues
		if "rate_limit" in error_str.lower() or "429" in error_str:
			error_title = "Copilot Rate Limit Error"
		elif "api_key" in error_str.lower() or "authentication" in error_str.lower():
			error_title = "Copilot Auth Error"
		elif "model" in error_str.lower() and "not found" in error_str.lower():
			error_title = "Copilot Model Error"
		elif "500" in error_str:
			error_title = "Copilot Server Error"
		else:
			error_title = "Copilot API Error"
		
		frappe.log_error(f"Error in send_message: {error_str[:2000]}...", error_title)
		
		return {
			"success": False,
			"error": short_error
		}


def call_ai_api(config, messages):
	"""Call the AI API (OpenAI or Claude) with function calling capabilities"""
	execution_logs = []
	try:
		provider = getattr(config, "provider", "OpenAI")
		
		if provider == "Claude AI":
			return call_claude_api(config, messages, execution_logs)
		else:
			return call_openai_api(config, messages, execution_logs)
		
	except Exception as e:
		error_message = str(e)
		provider = getattr(config, "provider", "OpenAI")
		
		# Handle Claude server errors by falling back to OpenAI if available
		if provider == "Claude AI" and ("500" in error_message or "Internal server error" in error_message.lower()):
			execution_logs.append("Claude API server error detected, trying fallback...")
			# Check if we have OpenAI configuration available
			try:
				openai_configs = frappe.get_all(
					"Copilot Chat Configuration",
					filters={"provider": "OpenAI", "enabled": 1},
					fields=["name", "api_key", "ai_model"],
					limit=1
				)
				
				if openai_configs and openai_configs[0].api_key:
					execution_logs.append("Falling back to OpenAI due to Claude server error")
					fallback_config = frappe.get_doc("Copilot Chat Configuration", openai_configs[0].name)
					return call_openai_api(fallback_config, messages, execution_logs)
				else:
					execution_logs.append("No OpenAI fallback available")
			except Exception as fallback_error:
				execution_logs.append(f"Fallback failed: {str(fallback_error)[:100]}")
		
		# Handle rate limit errors specifically
		if "rate_limit" in error_message.lower() or "429" in error_message:
			short_error = "API rate limit exceeded. Please wait a moment and try again."
			frappe.log_error(f"Rate limit error: {error_message[:500]}...", "AI Rate Limit Error")
			frappe.throw(short_error)
		
		# Handle other API errors with shortened messages
		provider = getattr(config, "provider", "OpenAI")
		if "model" in error_message.lower() and ("not found" in error_message.lower() or "does not exist" in error_message.lower()):
			if provider == "Claude AI":
				available_models = "claude-3-5-sonnet-20241022, claude-3-5-haiku-20241022, claude-3-opus-20240229"
				model_name = getattr(config, "claude_model", "Unknown")
			else:
				available_models = "gpt-4o, gpt-4o-mini, gpt-4-turbo, gpt-3.5-turbo"
				model_name = getattr(config, "ai_model", "Unknown")
			short_error = f"Invalid model '{model_name}'. Please update configuration."
			frappe.log_error(f"Model error: {error_message[:500]}...", "AI Model Error")
			frappe.throw(short_error)
		elif "api_key" in error_message.lower() or "authentication" in error_message.lower():
			short_error = f"Invalid API key. Please check your {provider} API key."
			frappe.log_error(f"Auth error: {error_message[:500]}...", "AI Auth Error")
			frappe.throw(short_error)
		else:
			# Shorten generic error messages to prevent character limit issues
			short_error = f"AI API Error: {error_message[:100]}..."
			frappe.log_error(f"AI API Error: {error_message[:1000]}...", "AI API Error")
			frappe.throw(short_error)


def call_openai_api(config, messages, execution_logs):
	"""Call OpenAI API with function calling and rate limiting"""
	import time
	
	# Set up OpenAI client
	client = openai.OpenAI(api_key=config.api_key)
	
	# Define available tools for function calling
	tools = get_function_tools()
	
	# Prepare messages with system prompt
	system_prompt = getattr(config, "system_prompt", "You are a helpful assistant.")
	
	# Keep more message history for better context
	recent_messages = messages[-25:] if len(messages) > 25 else messages
	
	# Prepare optimized messages
	optimized_messages = []
	for msg in recent_messages:
		optimized_messages.append({
			"role": msg["role"],
			"content": msg["content"]
		})
	
	formatted_messages = [{"role": "system", "content": system_prompt}] + optimized_messages
	
	max_iterations = 5  # Allow more iterations for complete responses
	iteration = 0
	
	while iteration < max_iterations:
		execution_logs.append(f"OpenAI API Call Iteration {iteration + 1}")
		
		try:
			response = client.chat.completions.create(
				model=getattr(config, "ai_model", "gpt-4o-mini"),
				messages=formatted_messages,
				tools=tools,
				tool_choice="auto",
				max_tokens=8000  # Allow longer responses
			)
		except Exception as e:
			error_str = str(e)
			if "rate_limit" in error_str.lower() or "429" in error_str:
				# Wait and retry for rate limits
				if iteration == 0:
					execution_logs.append("Rate limit hit, waiting 5 seconds...")
					time.sleep(5)
					iteration += 1
					continue
				else:
					raise Exception("Rate limit exceeded. Please try again in a few minutes.")
			else:
				raise e
		
		message = response.choices[0].message
		formatted_messages.append({
			"role": "assistant", 
			"content": message.content,
			"tool_calls": message.tool_calls
		})
		
		if not message.tool_calls:
			execution_logs.append("No tool calls required. Returning response.")
			return message.content, execution_logs
		
		# Process tool calls
		for i, tool_call in enumerate(message.tool_calls):
			function_name = tool_call.function.name
			function_args = json.loads(tool_call.function.arguments)
			
			execution_logs.append(f"Executing function: {function_name}")
			
			# Execute the function
			function_result = execute_function(function_name, function_args)
			
			# Limit function result size
			result_str = json.dumps(function_result, default=str)
			if len(result_str) > 1000:
				result_str = result_str[:1000] + "..."
			
			# Add function result to messages
			formatted_messages.append({
				"role": "tool",
				"content": result_str,
				"tool_call_id": tool_call.id
			})
			
			execution_logs.append(f"Function result truncated to 1000 chars")
		
		iteration += 1
	
	# If we've reached max iterations, return the last message
	execution_logs.append(f"Reached maximum iterations ({max_iterations}). Returning last response.")
	return message.content, execution_logs


def call_claude_api(config, messages, execution_logs):
	"""Call Claude AI API with function calling and rate limiting"""
	import time
	
	# Set up Claude client
	client = anthropic.Anthropic(api_key=config.api_key)
	
	# Define available tools for Claude
	tools = get_claude_function_tools()
	
	# Prepare messages for Claude (system prompt separate)
	system_prompt = getattr(config, "system_prompt", "You are a helpful assistant.")
	
	# Convert OpenAI-style messages to Claude format and keep more message history
	claude_messages = []
	# Keep more messages for better context
	recent_messages = messages[-25:] if len(messages) > 25 else messages
	
	for msg in recent_messages:
		if msg["role"] != "system":  # Claude handles system separately
			# Limit individual message length
			content = msg["content"]
			if len(content) > 1000:
				content = content[:1000] + "..."
			claude_messages.append({
				"role": msg["role"],
				"content": content
			})
	
	max_iterations = 5  # Allow more iterations for complete responses
	iteration = 0
	
	while iteration < max_iterations:
		execution_logs.append(f"Claude API Call Iteration {iteration + 1}")
		
		try:
			response = client.messages.create(
				model=getattr(config, "claude_model", "claude-3-5-sonnet-20241022"),
				max_tokens=8000,  # Allow longer responses
				system=system_prompt,
				messages=claude_messages,
				tools=tools
			)
		except Exception as e:
			error_str = str(e)
			if "rate_limit" in error_str.lower() or "429" in error_str:
				# Wait and retry for rate limits
				if iteration == 0:
					execution_logs.append("Rate limit hit, waiting 5 seconds...")
					time.sleep(5)
					iteration += 1
					continue
				else:
					raise Exception("Rate limit exceeded. Please try again in a few minutes.")
			else:
				raise e
		
		assistant_message = response.content[0]
		
		# Add assistant message to conversation
		claude_messages.append({
			"role": "assistant",
			"content": response.content
		})
		
		# Check if Claude wants to use tools
		tool_use_blocks = [block for block in response.content if block.type == "tool_use"]
		text_blocks = [block for block in response.content if block.type == "text"]
		
		if not tool_use_blocks:
			execution_logs.append("No tool calls required. Returning response.")
			# Extract text from text blocks only
			response_text = text_blocks[0].text if text_blocks else "No text response available."
			return response_text, execution_logs
		
		# If there are tool calls, collect any accompanying text
		accompanying_text = ""
		if text_blocks:
			accompanying_text = " ".join([block.text for block in text_blocks])
			execution_logs.append(f"Claude provided text with tool calls: {accompanying_text[:100]}...")
		
		# Process ALL tool calls to avoid tool_use/tool_result mismatch
		tool_results = []
		for i, tool_block in enumerate(tool_use_blocks):  # Process all tool calls
			function_name = tool_block.name
			function_args = tool_block.input
			
			execution_logs.append(f"Executing function: {function_name}")
			
			try:
				# Execute the function
				function_result = execute_function(function_name, function_args)
				
				# Convert result to string without truncation initially
				result_str = json.dumps(function_result, default=str)
				
				# Only truncate if extremely large (>10KB)
				if len(result_str) > 10000:
					result_str = result_str[:10000] + "...[truncated]"
				
				tool_results.append({
					"type": "tool_result",
					"tool_use_id": tool_block.id,
					"content": result_str
				})
				
				execution_logs.append(f"Function {function_name} executed successfully")
				
			except Exception as func_error:
				# If function fails, still provide a tool_result to avoid API error
				error_msg = f"Function error: {str(func_error)[:500]}"
				tool_results.append({
					"type": "tool_result",
					"tool_use_id": tool_block.id,
					"content": error_msg,
					"is_error": True
				})
				execution_logs.append(f"Function {function_name} failed: {error_msg}")
		
		# Add tool results to conversation
		claude_messages.append({
			"role": "user",
			"content": tool_results
		})
		
		iteration += 1
	
	# If we've reached max iterations, return the last message
	execution_logs.append(f"Reached maximum iterations ({max_iterations}). Returning last response.")
	# Extract text from the last response's text blocks
	text_blocks = [block for block in response.content if block.type == "text"]
	final_text = text_blocks[0].text if text_blocks else "Maximum iterations reached. Please try again."
	return final_text, execution_logs

def get_function_tools():
	"""Get the function tools for OpenAI API"""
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
	
	return tools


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
	"""Get comprehensive structure and metadata of a specific table with business context.
	
	Args:
		table_name: Name of the table to describe (can be DocType name or actual table name)
	"""
	execution_log = []
	try:
		execution_log.append(f"🔍 **Analyzing table:** {table_name}")
		
		# If it's a DocType name, convert to table name
		actual_table_name = table_name
		is_doctype = False
		
		if not table_name.startswith("tab") and not table_name.startswith("__"):
			# Check if it's a DocType name
			if frappe.db.exists("DocType", table_name):
				actual_table_name = f"tab{table_name}"
				is_doctype = True
				execution_log.append(f"✅ **DocType found:** Converting to table {actual_table_name}")
			else:
				execution_log.append(f"❌ **Not found:** Table or DocType '{table_name}' does not exist")
				return {
					"success": False,
					"error": f"Table or DocType '{table_name}' not found",
					"execution_log": execution_log
				}
		else:
			is_doctype = actual_table_name.startswith("tab")
		
		# Get basic table structure
		execution_log.append(f"📋 **Getting table structure...**")
		describe_result = frappe.db.sql(f"DESCRIBE `{actual_table_name}`", as_dict=True)
		
		# Get row count and size information
		execution_log.append(f"📊 **Getting table statistics...**")
		count_result = frappe.db.sql(f"SELECT COUNT(*) as count FROM `{actual_table_name}`", as_dict=True)
		row_count = count_result[0].count if count_result else 0
		
		# Get table size information
		try:
			current_db = frappe.db.sql("SELECT DATABASE()", as_list=True)[0][0]
			size_query = """
				SELECT 
					ROUND(((data_length + index_length) / 1024 / 1024), 2) AS size_mb,
					ROUND((data_length / 1024 / 1024), 2) AS data_mb,
					ROUND((index_length / 1024 / 1024), 2) AS index_mb,
					engine,
					table_collation
				FROM information_schema.tables 
				WHERE table_schema = %s AND table_name = %s
			"""
			size_result = frappe.db.sql(size_query, (current_db, actual_table_name), as_dict=True)
			table_size = size_result[0] if size_result else {}
		except:
			table_size = {}
		
		# Enhanced DocType information with relationships
		doctype_info = None
		field_relationships = []
		business_context = {}
		
		if is_doctype:
			doctype_name = actual_table_name[3:]  # Remove 'tab' prefix
			execution_log.append(f"🔍 **Analyzing DocType:** {doctype_name}")
			
			if frappe.db.exists("DocType", doctype_name):
				meta = frappe.get_meta(doctype_name)
				
				# Get comprehensive field information
				detailed_fields = []
				for field in meta.fields:
					field_info = {
						"fieldname": field.fieldname,
						"label": field.label,
						"fieldtype": field.fieldtype,
						"options": field.options,
						"reqd": field.reqd,
						"unique": field.unique,
						"read_only": field.read_only,
						"hidden": field.hidden,
						"default": field.default,
						"description": field.description,
						"insert_after": field.insert_after,
						"in_list_view": field.in_list_view,
						"in_standard_filter": field.in_standard_filter,
						"precision": field.precision if hasattr(field, 'precision') else None,
						"length": field.length if hasattr(field, 'length') else None
					}
					
					# Analyze field relationships
					if field.fieldtype in ["Link", "Dynamic Link"]:
						relationship_info = {
							"field": field.fieldname,
							"type": "Link",
							"target_doctype": field.options,
							"label": field.label
						}
						if field.options:
							# Get target table information
							target_table = f"tab{field.options}"
							if frappe.db.exists("DocType", field.options):
								target_meta = frappe.get_meta(field.options)
								relationship_info.update({
									"target_table": target_table,
									"target_module": target_meta.module,
									"target_is_custom": target_meta.custom
								})
						field_relationships.append(relationship_info)
						field_info["relationship"] = relationship_info
					
					elif field.fieldtype == "Table":
						relationship_info = {
							"field": field.fieldname,
							"type": "Child Table",
							"child_doctype": field.options,
							"label": field.label
						}
						if field.options:
							child_table = f"tab{field.options}"
							if frappe.db.exists("DocType", field.options):
								child_meta = frappe.get_meta(field.options)
								relationship_info.update({
									"child_table": child_table,
									"child_module": child_meta.module,
									"child_is_custom": child_meta.custom
								})
						field_relationships.append(relationship_info)
						field_info["relationship"] = relationship_info
					
					detailed_fields.append(field_info)
				
				# Get business context based on DocType name and module
				business_context = {
					"category": "Unknown",
					"business_purpose": "Not specified",
					"common_use_cases": []
				}
				
				# Categorize based on common Frappe patterns
				module = meta.module.lower()
				doctype_lower = doctype_name.lower()
				
				if any(word in doctype_lower for word in ["customer", "client", "lead", "contact"]):
					business_context.update({
						"category": "Customer Management",
						"business_purpose": "Manages customer information and relationships",
						"common_use_cases": ["Customer data", "Contact management", "Sales tracking"]
					})
				elif any(word in doctype_lower for word in ["item", "product", "inventory", "stock"]):
					business_context.update({
						"category": "Inventory Management",
						"business_purpose": "Manages products, items and inventory",
						"common_use_cases": ["Product catalog", "Stock levels", "Inventory tracking"]
					})
				elif any(word in doctype_lower for word in ["sales", "order", "invoice", "quotation"]):
					business_context.update({
						"category": "Sales Management",
						"business_purpose": "Manages sales processes and transactions",
						"common_use_cases": ["Sales orders", "Invoicing", "Revenue tracking"]
					})
				elif any(word in doctype_lower for word in ["purchase", "supplier", "vendor"]):
					business_context.update({
						"category": "Purchase Management",
						"business_purpose": "Manages purchasing and supplier relationships",
						"common_use_cases": ["Purchase orders", "Supplier management", "Procurement"]
					})
				elif any(word in doctype_lower for word in ["employee", "hr", "payroll", "attendance"]):
					business_context.update({
						"category": "Human Resources",
						"business_purpose": "Manages employee information and HR processes",
						"common_use_cases": ["Employee records", "Payroll", "Attendance tracking"]
					})
				elif any(word in doctype_lower for word in ["account", "journal", "payment", "gl"]):
					business_context.update({
						"category": "Accounting & Finance",
						"business_purpose": "Manages financial transactions and accounting",
						"common_use_cases": ["Financial records", "Accounting entries", "Payment tracking"]
					})
				elif "custom" in module or meta.custom:
					business_context.update({
						"category": "Custom Business Logic",
						"business_purpose": "Custom business-specific functionality",
						"common_use_cases": ["Custom workflows", "Business-specific data", "Custom processes"]
					})
				
				doctype_info = {
					"doctype": doctype_name,
					"module": meta.module,
					"is_custom": meta.custom,
					"is_table": meta.istable,
					"is_single": meta.issingle,
					"is_submittable": meta.is_submittable,
					"has_web_view": meta.has_web_view,
					"track_changes": meta.track_changes,
					"allow_rename": meta.allow_rename,
					"title_field": meta.title_field,
					"search_fields": meta.search_fields,
					"sort_field": meta.sort_field,
					"sort_order": meta.sort_order,
					"fields": detailed_fields,
					"total_fields": len(detailed_fields),
					"link_fields": len([f for f in detailed_fields if f.get("relationship", {}).get("type") == "Link"]),
					"table_fields": len([f for f in detailed_fields if f.get("relationship", {}).get("type") == "Child Table"]),
					"required_fields": len([f for f in detailed_fields if f.get("reqd")]),
					"business_context": business_context,
					"field_relationships": field_relationships
				}
				
				execution_log.append(f"✅ **DocType analysis complete:** {len(detailed_fields)} fields, {len(field_relationships)} relationships")
		
		# Find reverse relationships (tables that link to this one)
		reverse_relationships = []
		if is_doctype:
			execution_log.append(f"🔍 **Finding reverse relationships...**")
			try:
				# Find all Link fields that point to this DocType
				reverse_links = frappe.db.sql("""
					SELECT DISTINCT parent, fieldname, label, options
					FROM `tabDocField`
					WHERE fieldtype = 'Link' AND options = %s
					AND parent != %s
				""", (doctype_name, doctype_name), as_dict=True)
				
				for link in reverse_links:
					if frappe.db.exists("DocType", link.parent):
						reverse_relationships.append({
							"source_doctype": link.parent,
							"source_table": f"tab{link.parent}",
							"field_name": link.fieldname,
							"field_label": link.label,
							"relationship_type": "References this table"
						})
				
				execution_log.append(f"✅ **Found {len(reverse_relationships)} reverse relationships**")
			except Exception as e:
				execution_log.append(f"⚠️ **Could not find reverse relationships:** {str(e)}")
		
		result = {
			"success": True,
			"table_name": actual_table_name,
			"is_doctype_table": is_doctype,
			"row_count": row_count,
			"table_size": table_size,
			"columns": clean_db_result(describe_result),
			"column_count": len(describe_result),
			"doctype_info": clean_db_result(doctype_info) if doctype_info else None,
			"field_relationships": clean_db_result(field_relationships),
			"reverse_relationships": clean_db_result(reverse_relationships),
			"execution_log": execution_log
		}
		
		execution_log.append("✅ **Complete: Table analysis successful**")
		return clean_db_result(result)
		
	except Exception as e:
		execution_log.append(f"❌ **Error occurred:** {str(e)}")
		frappe.log_error(f"Error describing table: {str(e)}")
		return {
			"success": False,
			"error": str(e),
			"execution_log": execution_log
		}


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


def get_claude_function_tools():
	"""Get function tools for Claude API (converted from OpenAI format)"""
	# Get the OpenAI tools and convert them to Claude format
	openai_tools = get_function_tools()
	
	claude_tools = []
	for tool in openai_tools:
		claude_tool = {
			"name": tool["function"]["name"],
			"description": tool["function"]["description"],
			"input_schema": tool["function"]["parameters"]
		}
		claude_tools.append(claude_tool)
	
	return claude_tools


def execute_function(function_name: str, function_args: dict):
	"""Execute a function by name with given arguments"""
	try:
		# Map function names to actual functions (only functions that exist in this file)
		function_map = {
			# Database operations
			"get_all_tables": get_all_tables,
			"get_all_doctypes": get_all_doctypes,
			"describe_table": describe_table,
			"query_table_data": query_table_data,
			"execute_sql_query_direct": execute_sql_query_direct,
			"get_database_statistics": get_database_statistics,
			"get_table_sizes": get_table_sizes,
			"get_largest_table": get_largest_table,
			"search_across_tables": search_across_tables,
			"get_table_relationships": get_table_relationships,
			
			# Terminal operations
			"execute_terminal_command_direct": execute_terminal_command_direct,
			
			# CRUD operations
			"create_document": create_document,
			"update_document": update_document,
			"delete_document": delete_document,
			"get_document": get_document,
			"modify_doctype_field": modify_doctype_field,
			"list_documents": list_documents,
			"create_user": create_user,
			"bulk_create_documents": bulk_create_documents,
			"execute_frappe_method_direct": execute_frappe_method_direct,
		}
		
		if function_name in function_map:
			func = function_map[function_name]
			# Handle functions with no arguments
			if not function_args:
				return func()
			else:
				return func(**function_args)
		else:
			return {
				"error": f"Function '{function_name}' not implemented in this system",
				"available_functions": list(function_map.keys())
			}
			
	except Exception as e:
		frappe.log_error(f"Error executing function {function_name}: {str(e)}")
		return {
			"error": str(e),
			"function": function_name,
			"args": function_args
		}


# Enhanced API Endpoints for Modern AI Assistant Features

@frappe.whitelist()
def save_user_preferences(preferences):
	"""Save user preferences for the enhanced copilot interface"""
	try:
		user = frappe.session.user
		if not user or user == "Guest":
			return {"success": False, "error": "Authentication required"}
		
		# Create or update user preferences document
		try:
			pref_doc = frappe.get_doc("Copilot User Preferences", user)
			pref_doc.preferences = safe_json_dumps(preferences)
			pref_doc.save()
		except frappe.DoesNotExistError:
			pref_doc = frappe.get_doc({
				"doctype": "Copilot User Preferences", 
				"user": user,
				"preferences": safe_json_dumps(preferences)
			})
			pref_doc.insert()
		
		frappe.db.commit()
		
		return {
			"success": True,
			"message": "User preferences saved successfully"
		}
		
	except Exception as e:
		frappe.log_error(f"Error saving user preferences: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to save preferences: {str(e)}"
		}


@frappe.whitelist()
def get_user_preferences():
	"""Get user preferences for the enhanced copilot interface"""
	try:
		user = frappe.session.user
		if not user or user == "Guest":
			return {"success": False, "error": "Authentication required"}
		
		try:
			pref_doc = frappe.get_doc("Copilot User Preferences", user)
			preferences = json.loads(pref_doc.preferences) if pref_doc.preferences else {}
		except frappe.DoesNotExistError:
			# Return default preferences
			preferences = {
				"theme": "dark",
				"voiceEnabled": True,
				"autoSuggest": True,
				"animations": True,
				"showTyping": True,
				"ttsEnabled": False,
				"voiceLang": "en-US"
			}
		
		return {
			"success": True,
			"preferences": preferences
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting user preferences: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to get preferences: {str(e)}"
		}


@frappe.whitelist()
def get_smart_suggestions(context="", message_history=None):
	"""Get smart suggestions based on context and message history"""
	try:
		if not message_history:
			message_history = []
		
		# Parse message history if it's a string
		if isinstance(message_history, str):
			try:
				message_history = json.loads(message_history)
			except:
				message_history = []
		
		# Default suggestions based on context
		suggestions = []
		
		# Context-aware suggestions
		if "error" in context.lower() or "problem" in context.lower():
			suggestions.extend([
				"Help me debug this error",
				"Show me the error logs",
				"How do I fix this issue?"
			])
		elif "doctype" in context.lower():
			suggestions.extend([
				"How do I create a new DocType?",
				"Show me the DocType structure",
				"Help me customize this DocType"
			])
		elif "database" in context.lower() or "sql" in context.lower():
			suggestions.extend([
				"Show me the database schema",
				"Help me write a query",
				"Show database statistics"
			])
		else:
			# General suggestions
			suggestions.extend([
				"Help me with ERPNext",
				"Show me system information",
				"How do I create a custom script?",
				"Show me the database tables"
			])
		
		# Limit to 6 suggestions
		suggestions = suggestions[:6]
		
		return {
			"success": True,
			"suggestions": suggestions
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting smart suggestions: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to get suggestions: {str(e)}"
		}


@frappe.whitelist()
def get_chat_analytics(session_name=None):
	"""Get analytics for chat sessions"""
	try:
		user = frappe.session.user
		if not user or user == "Guest":
			return {"success": False, "error": "Authentication required"}
		
		analytics = {
			"total_sessions": 0,
			"total_messages": 0,
			"most_active_hour": "N/A",
			"common_topics": [],
			"user_satisfaction": "N/A"
		}
		
		# Get session count
		if session_name:
			# Analytics for specific session
			try:
				session_doc = frappe.get_doc("Copilot Chat Session", session_name)
				messages = json.loads(session_doc.messages) if session_doc.messages else []
				analytics["total_messages"] = len(messages)
				analytics["session_created"] = session_doc.creation
				analytics["last_activity"] = session_doc.modified
			except:
				pass
		else:
			# Overall analytics
			sessions = frappe.get_all("Copilot Chat Session", 
				filters={"owner": user}, 
				fields=["name", "messages", "creation", "modified"]
			)
			analytics["total_sessions"] = len(sessions)
			
			total_messages = 0
			for session in sessions:
				if session.messages:
					try:
						messages = json.loads(session.messages)
						total_messages += len(messages)
					except:
						pass
			
			analytics["total_messages"] = total_messages
		
		return {
			"success": True,
			"analytics": analytics
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting chat analytics: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to get analytics: {str(e)}"
		}


@frappe.whitelist()
def process_voice_transcript(transcript, session_name=None):
	"""Process voice transcript and return enhanced response"""
	try:
		if not transcript or not transcript.strip():
			return {"success": False, "error": "No transcript provided"}
		
		# Clean and process the transcript
		cleaned_transcript = transcript.strip()
		
		# Add voice processing context
		voice_context = f"[Voice Input] {cleaned_transcript}"
		
		# Process as regular message but with voice context
		if session_name:
			result = send_message(session_name, voice_context)
		else:
			# Create new session for voice input
			import uuid
			new_session = f"voice_session_{uuid.uuid4().hex[:8]}"
			result = send_message(new_session, voice_context)
			result["new_session"] = new_session
		
		return result
		
	except Exception as e:
		frappe.log_error(f"Error processing voice transcript: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to process voice input: {str(e)}"
		}


@frappe.whitelist()
def get_system_health():
	"""Get system health information for enhanced monitoring"""
	try:
		health_info = {
			"timestamp": datetime.now().isoformat(),
			"copilot_status": "healthy",
			"ai_providers": {},
			"database_status": "healthy",
			"system_info": {}
		}
		
		# Check AI provider configurations
		try:
			configs = frappe.get_all("Copilot Chat Configuration", 
				fields=["name", "provider", "is_active"])
			for config in configs:
				health_info["ai_providers"][config.provider] = {
					"configured": True,
					"active": config.is_active
				}
		except:
			health_info["ai_providers"]["error"] = "Could not fetch configurations"
		
		# Basic system info
		try:
			import psutil
			health_info["system_info"] = {
				"cpu_percent": psutil.cpu_percent(interval=1),
				"memory_percent": psutil.virtual_memory().percent,
				"disk_percent": psutil.disk_usage('/').percent
			}
		except ImportError:
			health_info["system_info"]["error"] = "psutil not available"
		
		return {
			"success": True,
			"health": health_info
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting system health: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to get system health: {str(e)}"
		}


@frappe.whitelist()
def export_chat_sessions(format_type="json"):
	"""Export chat sessions for backup or analysis"""
	try:
		user = frappe.session.user
		if not user or user == "Guest":
			return {"success": False, "error": "Authentication required"}
		
		# Get all user sessions
		sessions = frappe.get_all("Copilot Chat Session",
			filters={"owner": user},
			fields=["name", "session_name", "messages", "creation", "modified"]
		)
		
		export_data = {
			"export_timestamp": datetime.now().isoformat(),
			"user": user,
			"total_sessions": len(sessions),
			"sessions": []
		}
		
		for session in sessions:
			session_data = {
				"id": session.name,
				"session_name": session.session_name,
				"created": session.creation.isoformat() if session.creation else None,
				"modified": session.modified.isoformat() if session.modified else None,
				"messages": json.loads(session.messages) if session.messages else []
			}
			export_data["sessions"].append(session_data)
		
		if format_type == "json":
			return {
				"success": True,
				"format": "json",
				"data": export_data,
				"filename": f"copilot_sessions_{user}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
			}
		else:
			return {
				"success": False,
				"error": f"Unsupported format: {format_type}"
			}
		
	except Exception as e:
		frappe.log_error(f"Error exporting chat sessions: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to export sessions: {str(e)}"
		}


@frappe.whitelist()
def get_context_suggestions(file_path="", workspace_info=""):
	"""Get context-aware suggestions based on current workspace"""
	try:
		suggestions = {
			"file_suggestions": [],
			"workspace_suggestions": [],
			"quick_actions": []
		}
		
		# File-based suggestions
		if file_path:
			if file_path.endswith('.py'):
				suggestions["file_suggestions"].extend([
					"Analyze this Python file",
					"Explain the code structure",
					"Find potential issues",
					"Suggest improvements"
				])
			elif file_path.endswith('.js'):
				suggestions["file_suggestions"].extend([
					"Review this JavaScript code",
					"Check for best practices",
					"Explain the functionality",
					"Suggest optimizations"
				])
			elif file_path.endswith('.json'):
				suggestions["file_suggestions"].extend([
					"Validate JSON structure",
					"Explain the data format",
					"Check for schema compliance"
				])
		
		# Workspace suggestions
		if workspace_info:
			suggestions["workspace_suggestions"].extend([
				"Analyze project structure",
				"Show recent changes",
				"Check for common issues",
				"Suggest improvements"
			])
		
		# Quick actions
		suggestions["quick_actions"].extend([
			"Show database schema",
			"List all DocTypes",
			"Check system logs",
			"Run system diagnostics"
		])
		
		return {
			"success": True,
			"suggestions": suggestions
		}
		
	except Exception as e:
		frappe.log_error(f"Error getting context suggestions: {str(e)}")
		return {
			"success": False,
			"error": f"Failed to get context suggestions: {str(e)}"
		}
