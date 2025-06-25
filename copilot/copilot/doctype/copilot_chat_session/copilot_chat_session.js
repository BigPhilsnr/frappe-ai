// Copyright (c) 2025, philmaxsnr@gmail.com and contributors
// For license information, please see license.txt

frappe.ui.form.on('Copilot Chat Session', {
	refresh: function(frm) {
		if (frm.doc.name && !frm.doc.__islocal) {
			frm.add_custom_button(__('Open Chat'), function() {
				// Open the chat interface for this session
				frappe.route_options = {
					session_id: frm.doc.name
				};
				frappe.set_route('copilot-chat');
			});

			frm.add_custom_button(__('Export Chat'), function() {
				// Export chat as text or JSON
				frappe.call({
					method: "copilot.copilot.api.export_chat_session",
					args: {
						session_id: frm.doc.name
					},
					callback: function(r) {
						if (r.message) {
							let blob = new Blob([r.message], {type: 'text/plain'});
							let url = window.URL.createObjectURL(blob);
							let a = document.createElement('a');
							a.href = url;
							a.download = `chat_session_${frm.doc.name}.txt`;
							a.click();
							window.URL.revokeObjectURL(url);
						}
					}
				});
			});
		}
	}
});
