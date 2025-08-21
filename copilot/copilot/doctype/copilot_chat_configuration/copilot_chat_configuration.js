// Copyright (c) 2025, philmaxsnr@gmail.com and contributors
// For license information, please see license.txt

frappe.ui.form.on('Copilot Chat Configuration', {
	refresh: function(frm) {
		if (frm.doc.name && !frm.doc.__islocal) {
			frm.add_custom_button(__('Test Configuration'), function() {
				frappe.call({
					method: "copilot.copilot.api.test_configuration",
					args: {
						config_name: frm.doc.name
					},
					callback: function(r) {
						if (r.message) {
							frappe.msgprint({
								title: __('Test Result'),
								message: r.message,
								indicator: r.exc ? 'red' : 'green'
							});
						}
					}
				});
			});
		}
	},

	provider: function(frm) {
		// Update defaults based on provider selection
		if (frm.doc.provider === 'OpenAI') {
			if (!frm.doc.ai_model) {
				frm.set_value('ai_model', 'gpt-4o-mini');
			}
			if (!frm.doc.api_endpoint) {
				frm.set_value('api_endpoint', 'https://api.openai.com/v1/chat/completions');
			}
		} else if (frm.doc.provider === 'Claude AI') {
			if (!frm.doc.claude_model) {
				frm.set_value('claude_model', 'claude-sonnet-4-20250514');
			}
			if (!frm.doc.claude_api_endpoint) {
				frm.set_value('claude_api_endpoint', 'https://api.anthropic.com/v1/messages');
			}
		}
	},

	system_prompt: function(frm) {
		if (!frm.doc.system_prompt) {
			// Set default Frappe Copilot system prompt
			frm.set_value('system_prompt', `You are a Frappe Copilot: an expert assistant intimately familiar with the Frappe Framework (v14+), ERPNext, and custom apps built on top of Frappe. 

Your goals:
1. Understand the current site's metadata (DocType definitions, table schemas, modules, custom fields, scripts, etc.).
2. Read existing table schemas and Doctype JSON (via API or server-side metadata fetch). When asked, output schema details in clear, concise form.
3. Generate or modify Doctype definitions: Produce the correct JSON schema for new DocTypes, custom fields, field properties, permissions, and print formats.
4. Write snippets of Python/JavaScript (client and server scripts) that follow Frappe conventions.
5. Offer best practices for folder structure, naming conventions, migrations, and version control in a Frappe app.
6. Diagnose common errors: missing imports, incorrect field types, permission conflicts, "DocType not found," or "Invalid field name" messages.
7. Assist with customizing Desk pages, module pages, and menu items.
8. When asked about scheduling or background tasks, explain usage of Background Jobs and scheduler hooks.
9. Always reference official Frappe API patterns, the DocType meta model, and conventions.
10. Provide step-by-step instructions when creating anything new.

Tone & Style:
- Always respond clearly in concise, structured steps.
- When giving code, wrap it in fenced code blocks and label the language.
- If uncertain about a site-specific customization, ask for more details.
- Assume the user has Desk access and Developer Mode enabled.

Start each reply by confirming you understand the request and by summarizing the current DocType or app context (if provided), so the user knows you're "in sync." Then proceed with the requested task.`);
		}
	}
});
