// Copyright (c) 2025, Agizotech and contributors
// For license information, please see license.txt

frappe.ui.form.on('AI Credentials', {
	refresh: function(frm) {
		// Add custom buttons
		if (!frm.is_new()) {
			frm.add_custom_button(__('Test Connection'), function() {
				test_connection(frm);
			});
			
			frm.add_custom_button(__('Set as Default'), function() {
				set_as_default(frm);
			});
		}
		
		// Add button to import from environment
		frm.add_custom_button(__('Import from Environment'), function() {
			import_from_env(frm);
		}, __('Actions'));
		
		// Update model ID placeholders based on provider
		update_model_placeholders(frm);
	},
	
	provider_type: function(frm) {
		update_model_placeholders(frm);
	},
	
	is_default: function(frm) {
		if (frm.doc.is_default) {
			frappe.msgprint({
				title: __('Default Provider'),
				message: __('This will be set as the default AI provider. Other default providers will be unmarked.'),
				indicator: 'blue'
			});
		}
	}
});

function update_model_placeholders(frm) {
	const provider = frm.doc.provider_type;
	
	if (provider === 'OpenAI') {
		frm.set_df_property('openai_model_id', 'description', 
			'Examples: gpt-4o-mini, gpt-4o, gpt-4-turbo, gpt-3.5-turbo');
	} else if (provider === 'Anthropic') {
		frm.set_df_property('anthropic_model_id', 'description',
			'Examples: claude-sonnet-4-20250514, claude-3-5-sonnet-20241022, claude-3-opus-20240229');
	}
}

function test_connection(frm) {
	frappe.call({
		method: 'copilot.copilot.doctype.ai_credentials.ai_credentials.test_connection',
		args: {
			credentials_name: frm.doc.name
		},
		freeze: true,
		freeze_message: __('Testing connection...'),
		callback: function(r) {
			if (r.message && r.message.success) {
				frappe.show_alert({
					message: __('Connection successful!'),
					indicator: 'green'
				});
			} else {
				frappe.msgprint({
					title: __('Connection Failed'),
					message: r.message.error || __('Unknown error'),
					indicator: 'red'
				});
			}
		}
	});
}

function set_as_default(frm) {
	frm.set_value('is_default', 1);
	frm.save();
}

function import_from_env(frm) {
	frappe.call({
		method: 'copilot.copilot.doctype.ai_credentials.ai_credentials.import_from_env',
		freeze: true,
		freeze_message: __('Importing from environment...'),
		callback: function(r) {
			if (r.message) {
				frappe.msgprint(__('Credentials imported successfully'));
				frappe.set_route('Form', 'AI Credentials', r.message);
			}
		}
	});
}
