import frappe

def get_data():
	return [
		{
			"label": "Copilot",
			"items": [
				{
					"type": "doctype",
					"name": "Copilot Chat Configuration",
					"label": "Chat Configuration",
					"description": "Configure AI models and endpoints for Copilot"
				},
				{
					"type": "doctype", 
					"name": "Copilot Chat Session",
					"label": "Chat Sessions",
					"description": "View and manage chat sessions"
				},
				{
					"type": "page",
					"name": "copilot-chat",
					"label": "Copilot Chat",
					"description": "Interactive Frappe Copilot Assistant"
				}
			]
		}
	]
