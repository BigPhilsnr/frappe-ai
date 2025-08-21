import frappe
import json

def execute():
	"""Ensure all required AI configurations exist and are properly set up"""
	
	try:
		frappe.flags.ignore_permissions = True
		
		# Run the same setup as installation
		from copilot.install import ensure_copilot_configurations, ensure_user_permissions
		
		print("Starting AI configuration migration...")
		
		# Check if we should copy from master site
		current_site = frappe.local.site
		master_site = "develop.bluescript.pro"
		
		if current_site == master_site:
			# Master site - ensure all configurations exist
			ensure_copilot_configurations()
			ensure_user_permissions()
			migrate_legacy_configurations()
		else:
			# Other sites - copy configurations from master site if they exist
			copy_configurations_from_master_site(master_site)
		
		frappe.db.commit()
		print(f"AI configuration migration completed successfully for {current_site}")
		
	except Exception as e:
		frappe.log_error(f"Error in AI configuration migration: {str(e)}", "Copilot Migration Error")
		# Don't raise - fall back to defaults
		print(f"Migration error, falling back to defaults: {str(e)}")
		fallback_to_defaults()
	finally:
		frappe.flags.ignore_permissions = False


def copy_configurations_from_master_site(master_site):
	"""Copy AI configurations from master site to current site"""
	
	try:
		# Use the standard templates as fallback
		config_templates = get_standard_config_templates()
		
		print(f"Using standard configuration templates for {frappe.local.site}")
		
		# Apply configurations to current site
		for template in config_templates:
			config_name = template["configuration_name"]
			
			if not frappe.db.exists("Copilot Chat Configuration", config_name):
				# Create new configuration
				clean_template = {k: v for k, v in template.items() 
								if k not in ['name', 'creation', 'modified', 'modified_by', 'owner']}
				clean_template['doctype'] = 'Copilot Chat Configuration'
				
				config_doc = frappe.get_doc(clean_template)
				config_doc.insert(ignore_permissions=True)
				print(f"Created configuration: {config_name}")
			else:
				# Update existing configuration
				existing_config = frappe.get_doc("Copilot Chat Configuration", config_name)
				
				# Update key fields from template
				update_fields = ['provider', 'ai_model', 'claude_model', 'api_endpoint', 'system_prompt']
				for field in update_fields:
					if field in template and template[field]:
						setattr(existing_config, field, template[field])
				
				existing_config.save(ignore_permissions=True)
				print(f"Updated configuration: {config_name}")
		
		# Ensure user permissions
		from copilot.install import ensure_user_permissions
		ensure_user_permissions()
		
	except Exception as e:
		frappe.log_error(f"Error copying configurations from master site: {str(e)}")
		# Fall back to default setup
		fallback_to_defaults()


def get_standard_config_templates():
	"""Get standard configuration templates"""
	
	return [
		{
			"doctype": "Copilot Chat Configuration",
			"configuration_name": "Default Frappe Copilot",
			"provider": "OpenAI",
			"ai_model": "gpt-4o",
			"api_endpoint": "https://api.openai.com/v1/chat/completions",
			"api_key": "your-openai-api-key-here",
			"enabled": 0,
			"system_prompt": get_default_system_prompt()
		},
		{
			"doctype": "Copilot Chat Configuration",
			"configuration_name": "Claude AI Assistant",
			"provider": "Claude AI",
			"claude_model": "claude-sonnet-4-20250514",
			"api_endpoint": "https://api.anthropic.com/v1/messages",
			"api_key": "your-anthropic-api-key-here",
			"enabled": 1,
			"system_prompt": get_default_system_prompt()
		}
	]


def fallback_to_defaults():
	"""Fallback to default configuration setup"""
	
	try:
		from copilot.install import ensure_copilot_configurations, ensure_user_permissions
		ensure_copilot_configurations()
		ensure_user_permissions()
		print("Applied fallback default configurations")
	except Exception as e:
		frappe.log_error(f"Error in fallback configuration: {str(e)}")
		print(f"Fallback configuration failed: {str(e)}")


def get_default_system_prompt():
	"""Return the enhanced default system prompt"""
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


def migrate_legacy_configurations():
	"""Migrate old configurations to new format"""
	
	# Get all existing configurations
	existing_configs = frappe.get_all("Copilot Chat Configuration", fields=["name", "configuration_name", "ai_model"])
	
	for config in existing_configs:
		try:
			config_doc = frappe.get_doc("Copilot Chat Configuration", config.name)
			
			# Set provider field if missing
			if not hasattr(config_doc, 'provider') or not config_doc.provider:
				if config.configuration_name == "Claude AI Assistant":
					config_doc.provider = "Claude AI"
				else:
					config_doc.provider = "OpenAI"
			
			# Update model names
			if config_doc.provider == "OpenAI":
				if config_doc.ai_model in ["gpt-4", "gpt-4-turbo"]:
					config_doc.ai_model = "gpt-4o"
			elif config_doc.provider == "Claude AI":
				if not hasattr(config_doc, 'claude_model') or not config_doc.claude_model:
					config_doc.claude_model = "claude-sonnet-4-20250514"
			
			# Update API endpoints if they're old
			if config_doc.provider == "Claude AI" and config_doc.api_endpoint != "https://api.anthropic.com/v1/messages":
				config_doc.api_endpoint = "https://api.anthropic.com/v1/messages"
			elif config_doc.provider == "OpenAI" and config_doc.api_endpoint != "https://api.openai.com/v1/chat/completions":
				config_doc.api_endpoint = "https://api.openai.com/v1/chat/completions"
			
			# Update system prompt if it's the old version
			if not config_doc.system_prompt or "Frappe Copilot:" in config_doc.system_prompt:
				config_doc.system_prompt = get_default_system_prompt()
			
			config_doc.save(ignore_permissions=True)
			print(f"Migrated configuration: {config.configuration_name}")
			
		except Exception as e:
			frappe.log_error(f"Error migrating configuration {config.configuration_name}: {str(e)}")
			continue
