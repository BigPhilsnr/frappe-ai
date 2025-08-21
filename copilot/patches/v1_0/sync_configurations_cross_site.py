import frappe
import json

def execute():
	"""Copy AI configurations from develop.bluescript.pro to all sites during migration"""
	
	try:
		frappe.flags.ignore_permissions = True
		current_site = frappe.local.site
		master_site = "develop.bluescript.pro"
		
		frappe.logger().info(f"Starting cross-site configuration sync for {current_site}")
		
		if current_site == master_site:
			# Master site - ensure configurations are up to date
			ensure_master_site_configurations()
		else:
			# Other sites - copy from master
			sync_from_master_site(master_site)
		
		frappe.db.commit()
		frappe.logger().info(f"Configuration sync completed for {current_site}")
		
	except Exception as e:
		frappe.log_error(f"Error in cross-site configuration sync: {str(e)}", "Copilot Cross-Site Sync Error")
		# Don't raise - fall back to default configurations
		fallback_to_defaults()
	finally:
		frappe.flags.ignore_permissions = False


def ensure_master_site_configurations():
	"""Ensure master site has the correct configurations"""
	
	# Standard configuration templates
	config_templates = get_standard_config_templates()
	
	for template in config_templates:
		config_name = template["configuration_name"]
		
		if not frappe.db.exists("Copilot Chat Configuration", config_name):
			# Create new configuration
			config_doc = frappe.get_doc(template)
			config_doc.insert(ignore_permissions=True)
			frappe.logger().info(f"Created master configuration: {config_name}")
		else:
			# Update existing configuration
			existing_config = frappe.get_doc("Copilot Chat Configuration", config_name)
			
			# Update key fields
			update_fields = ['provider', 'ai_model', 'claude_model', 'api_endpoint', 'system_prompt']
			for field in update_fields:
				if field in template and template[field]:
					setattr(existing_config, field, template[field])
			
			existing_config.save(ignore_permissions=True)
			frappe.logger().info(f"Updated master configuration: {config_name}")


def sync_from_master_site(master_site):
	"""Sync configurations from master site using bench command execution"""
	
	try:
		# Use the standard templates as fallback
		config_templates = get_standard_config_templates()
		
		# Try to get actual configurations from master site
		master_configs = get_master_configs_via_bench(master_site)
		
		if master_configs:
			config_templates = master_configs
			frappe.logger().info(f"Using {len(master_configs)} configurations from master site")
		else:
			frappe.logger().info("Using standard configuration templates")
		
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
				frappe.logger().info(f"Created configuration: {config_name}")
			else:
				# Update existing configuration
				existing_config = frappe.get_doc("Copilot Chat Configuration", config_name)
				
				# Update key fields from template
				update_fields = ['provider', 'ai_model', 'claude_model', 'api_endpoint', 'system_prompt']
				for field in update_fields:
					if field in template and template[field]:
						setattr(existing_config, field, template[field])
				
				existing_config.save(ignore_permissions=True)
				frappe.logger().info(f"Updated configuration: {config_name}")
		
	except Exception as e:
		frappe.log_error(f"Error syncing from master site: {str(e)}")
		fallback_to_defaults()


def get_master_configs_via_bench(master_site):
	"""Get configurations from master site using bench execute"""
	
	try:
		import subprocess
		import os
		
		# Change to bench directory
		bench_path = "/home/erpuser/frappe-bench"
		
		# Execute command to get configurations
		cmd = [
			"bench", "--site", master_site, "execute",
			"frappe.get_all('Copilot Chat Configuration', fields=['*'])"
		]
		
		result = subprocess.run(cmd, cwd=bench_path, capture_output=True, text=True, timeout=30)
		
		if result.returncode == 0 and result.stdout:
			# Parse the output
			output = result.stdout.strip()
			if output and output.startswith('['):
				configs = eval(output)  # Safe since we control the output
				return configs
		
		frappe.logger().info(f"Could not get configurations from master site: {result.stderr}")
		return None
		
	except Exception as e:
		frappe.log_error(f"Error executing bench command: {str(e)}")
		return None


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
		frappe.logger().info("Applied fallback default configurations")
	except Exception as e:
		frappe.log_error(f"Error in fallback configuration: {str(e)}")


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
