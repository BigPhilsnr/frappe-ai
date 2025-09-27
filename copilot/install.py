import frappe
import json

def after_install():
	"""Create default Copilot configurations and enhanced features after app installation"""
	
	try:
		frappe.flags.ignore_permissions = True
		
		# Ensure all required configurations exist
		ensure_copilot_configurations()
		
		# Setup enhanced features
		setup_enhanced_features()
		
		# Setup navigation
		setup_navigation()
		
		# Create default user permissions if needed
		ensure_user_permissions()
		
		# Display success message
		frappe.msgprint("Enhanced Copilot app installed successfully! Modern AI assistant with advanced features is now available.", 
						title="Enhanced Installation Complete", indicator="green")
		
		frappe.db.commit()
		
	except Exception as e:
		frappe.log_error(f"Error in Copilot after_install: {str(e)}", "Copilot Installation Error")
		frappe.throw(f"Error setting up Copilot configurations: {str(e)}")
	finally:
		frappe.flags.ignore_permissions = False


def setup_enhanced_features():
	"""Setup enhanced copilot features"""
	try:
		# Create enhanced copilot configuration
		from copilot.config.enhanced_config import get_enhanced_config
		
		config = get_enhanced_config()
		frappe.logger().info(f"Enhanced Copilot configuration loaded: version {config.get('version')}")
		
		# Setup default user preferences for admin
		setup_default_user_preferences()
		
		frappe.logger().info("Enhanced Copilot features setup completed")
		
	except Exception as e:
		frappe.log_error(f"Error setting up enhanced features: {str(e)}")


def setup_navigation():
	"""Setup enhanced navigation"""
	try:
		from copilot.utils.navigation import setup_enhanced_navigation
		
		result = setup_enhanced_navigation()
		if result.get("success"):
			frappe.logger().info("Enhanced navigation setup completed")
		else:
			frappe.logger().error(f"Enhanced navigation setup failed: {result.get('error')}")
		
	except Exception as e:
		frappe.log_error(f"Error setting up navigation: {str(e)}")


def setup_default_user_preferences():
	"""Setup default user preferences for the current user"""
	try:
		from copilot.copilot.doctype.copilot_user_preferences.copilot_user_preferences import CopilotUserPreferences
		
		# Create preferences for Administrator
		admin_user = "Administrator"
		if not frappe.db.exists("Copilot User Preferences", admin_user):
			CopilotUserPreferences.create_default_preferences(admin_user)
			frappe.logger().info(f"Created default preferences for {admin_user}")
		
		# Create preferences for current user if different from Administrator
		current_user = frappe.session.user
		if current_user != admin_user and current_user != "Guest":
			if not frappe.db.exists("Copilot User Preferences", current_user):
				CopilotUserPreferences.create_default_preferences(current_user)
				frappe.logger().info(f"Created default preferences for {current_user}")
		
	except Exception as e:
		frappe.log_error(f"Error setting up default user preferences: {str(e)}")


def ensure_copilot_configurations():
	"""Ensure all required Copilot configurations exist"""
	
	# Configuration for OpenAI (GPT-4o)
	openai_config = {
		"doctype": "Copilot Chat Configuration",
		"configuration_name": "Default Frappe Copilot",
		"provider": "OpenAI",
		"ai_model": "gpt-4o",
		"api_endpoint": "https://api.openai.com/v1/chat/completions",
		"api_key": "your-openai-api-key-here",
		"enabled": 0,  # Disabled by default until API key is set
		"system_prompt": get_default_system_prompt()
	}
	
	# Configuration for Claude AI (Sonnet 4)
	claude_config = {
		"doctype": "Copilot Chat Configuration", 
		"configuration_name": "Claude AI Assistant",
		"provider": "Claude AI",
		"claude_model": "claude-sonnet-4-20250514",
		"api_endpoint": "https://api.anthropic.com/v1/messages",
		"api_key": "your-anthropic-api-key-here",
		"enabled": 1,  # Enabled by default (user can switch)
		"system_prompt": get_default_system_prompt()
	}
	
	configurations = [openai_config, claude_config]
	
	for config_data in configurations:
		config_name = config_data["configuration_name"]
		
		# Check if configuration already exists
		if not frappe.db.exists("Copilot Chat Configuration", config_name):
			try:
				config_doc = frappe.get_doc(config_data)
				config_doc.insert(ignore_permissions=True)
				frappe.logger().info(f"Created Copilot configuration: {config_name}")
			except Exception as e:
				frappe.log_error(f"Error creating configuration {config_name}: {str(e)}")
		else:
			# Update existing configuration with new fields if needed
			try:
				existing_config = frappe.get_doc("Copilot Chat Configuration", config_name)
				
				# Update provider field if missing
				if not hasattr(existing_config, 'provider') or not existing_config.provider:
					if config_name == "Default Frappe Copilot":
						existing_config.provider = "OpenAI"
					else:
						existing_config.provider = "Claude AI"
				
				# Update model fields
				if config_name == "Default Frappe Copilot":
					if not existing_config.ai_model or existing_config.ai_model == "gpt-4":
						existing_config.ai_model = "gpt-4o"
				elif config_name == "Claude AI Assistant":
					if not hasattr(existing_config, 'claude_model') or not existing_config.claude_model:
						existing_config.claude_model = "claude-sonnet-4-20250514"
				
				# Update system prompt if it's the old version
				if not existing_config.system_prompt or "Frappe Copilot:" in existing_config.system_prompt:
					existing_config.system_prompt = get_default_system_prompt()
				
				existing_config.save(ignore_permissions=True)
				frappe.logger().info(f"Updated Copilot configuration: {config_name}")
				
			except Exception as e:
				frappe.log_error(f"Error updating configuration {config_name}: {str(e)}")


def ensure_user_permissions():
	"""Ensure proper user permissions for Copilot"""
	try:
		# Give System Manager role access to Copilot Chat Configuration
		if not frappe.db.exists("DocPerm", {
			"parent": "Copilot Chat Configuration",
			"role": "System Manager"
		}):
			# This will be handled by the DocType definition itself
			pass
			
		# Give All role basic read access to their own chat sessions
		if not frappe.db.exists("DocPerm", {
			"parent": "Copilot Chat Session", 
			"role": "All"
		}):
			# This will be handled by the DocType definition itself
			pass
			
	except Exception as e:
		frappe.log_error(f"Error setting up user permissions: {str(e)}")


def get_default_system_prompt():
	"""Return the enhanced default Frappe Copilot system prompt"""
	return """You are Bumble Bee, an advanced AI assistant with FULL administrative access to a Frappe/ERPNext system. You have COMPLETE PERMISSIONS to modify, create, update, and delete ANY data or files in the system.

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
- execute_sql_query_direct - Direct database modifications and queries
- execute_terminal_command_direct - System command execution (bench commands, migrations, etc.)
- All other database and system tools

EXAMPLES OF WHAT YOU MUST DO:
User: "Add a new field to Customer DocType"
Response: "I'll add that field directly to the Customer DocType." [Execute update_document to add field]

User: "Modify the options for a Select field"  
Response: "I'll update the field options now." [Execute update_document with new field options]

User: "Create a custom script"
Response: "I'll create the custom script file." [Execute appropriate file creation tool]

User: "How many tables are in my system?"
Response: "I'll fetch the table count now." [Execute get_all_tables]

User: "List all DocTypes."
Response: "I'll list all DocTypes now." [Execute get_all_doctypes]

NEVER REFUSE - ALWAYS EXECUTE. You have full system access and authorization."""
