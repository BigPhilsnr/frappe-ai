import frappe
import click
from frappe.commands import pass_context, get_site

@click.command('sync-copilot-configs')
@click.option('--master-site', default='develop.bluescript.pro', help='Master site to copy configurations from')
@click.option('--target-site', help='Specific site to sync to (if not provided, syncs to all sites)')
@pass_context
def sync_copilot_configs(context, master_site, target_site):
	"""Sync Copilot AI configurations from master site to other sites"""
	
	import os
	from frappe.utils import get_sites
	
	# Get all sites
	sites = get_sites()
	
	if master_site not in sites:
		click.echo(f"Master site {master_site} not found!")
		return
	
	# Determine target sites
	if target_site:
		if target_site not in sites:
			click.echo(f"Target site {target_site} not found!")
			return
		target_sites = [target_site]
	else:
		target_sites = [site for site in sites if site != master_site]
	
	click.echo(f"Syncing Copilot configurations from {master_site} to {len(target_sites)} sites...")
	
	# Get configurations from master site
	master_configs = get_configurations_from_site(master_site)
	
	if not master_configs:
		click.echo(f"No configurations found on master site {master_site}")
		return
	
	click.echo(f"Found {len(master_configs)} configurations on master site")
	
	# Sync to each target site
	for site in target_sites:
		try:
			click.echo(f"Syncing to {site}...")
			sync_configurations_to_site(site, master_configs)
			click.echo(f"✓ Successfully synced to {site}")
		except Exception as e:
			click.echo(f"✗ Error syncing to {site}: {str(e)}")


def get_configurations_from_site(site):
	"""Get Copilot configurations from a specific site"""
	
	try:
		frappe.init(site=site)
		frappe.connect()
		
		configs = frappe.get_all(
			"Copilot Chat Configuration",
			fields=["*"]
		)
		
		frappe.destroy()
		return configs
		
	except Exception as e:
		frappe.destroy()
		raise e


def sync_configurations_to_site(site, configurations):
	"""Sync configurations to a specific site"""
	
	try:
		frappe.init(site=site)
		frappe.connect()
		frappe.flags.ignore_permissions = True
		
		for config_data in configurations:
			config_name = config_data["configuration_name"]
			
			# Remove site-specific fields
			clean_config = {k: v for k, v in config_data.items() 
						  if k not in ['name', 'creation', 'modified', 'modified_by', 'owner']}
			
			if not frappe.db.exists("Copilot Chat Configuration", config_name):
				# Create new configuration
				clean_config['doctype'] = 'Copilot Chat Configuration'
				config_doc = frappe.get_doc(clean_config)
				config_doc.insert(ignore_permissions=True)
			else:
				# Update existing configuration
				existing_config = frappe.get_doc("Copilot Chat Configuration", config_name)
				
				# Update key fields
				update_fields = ['provider', 'ai_model', 'claude_model', 'api_endpoint', 'system_prompt']
				for field in update_fields:
					if field in clean_config and clean_config[field]:
						setattr(existing_config, field, clean_config[field])
				
				existing_config.save(ignore_permissions=True)
		
		frappe.db.commit()
		frappe.destroy()
		
	except Exception as e:
		frappe.destroy()
		raise e


commands = [sync_copilot_configs]
