import frappe

def execute():
	"""Update invalid AI model names to valid OpenAI models"""
	
	# Get all configurations with invalid model names
	configs = frappe.get_all(
		"Copilot Chat Configuration",
		fields=["name", "ai_model"]
	)
	
	# Map of invalid model names to valid ones
	model_mapping = {
		"GPT-4.1": "gpt-4o-mini",
		"gpt-4.1": "gpt-4o-mini",
		"GPT-4": "gpt-4o",
		"GPT-3.5": "gpt-3.5-turbo",
		"gpt-4-1": "gpt-4o-mini"
	}
	
	for config in configs:
		if config.ai_model in model_mapping:
			doc = frappe.get_doc("Copilot Chat Configuration", config.name)
			old_model = doc.ai_model
			doc.ai_model = model_mapping[old_model]
			doc.save()
			print(f"Updated {config.name}: {old_model} -> {doc.ai_model}")
	
	frappe.db.commit()
