# Copyright (c) 2025, philmaxsnr@gmail.com and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
import json


class CopilotChatConfiguration(Document):
	def validate(self):
		# Validate additional headers JSON if provided
		if self.additional_headers:
			try:
				json.loads(self.additional_headers)
			except json.JSONDecodeError:
				frappe.throw("Additional Headers must be valid JSON")
		
		# Ensure API key is provided for enabled configurations
		if self.enabled and not self.api_key:
			frappe.throw("API Key is required for enabled configurations")
		
		# Ensure only one configuration is enabled
		if self.enabled:
			existing = frappe.get_all(
				"Copilot Chat Configuration",
				filters={"enabled": 1, "name": ["!=", self.name]},
				limit=1
			)
			if existing:
				frappe.throw(f"Another configuration '{existing[0].name}' is already enabled. Please disable it first.")

	@staticmethod
	def get_active_config():
		"""Get the active copilot configuration"""
		config = frappe.get_all(
			"Copilot Chat Configuration",
			filters={"enabled": 1},
			fields=["name", "ai_model", "api_endpoint", "api_key", "system_prompt", "additional_headers"],
			limit=1
		)
		
		if not config:
			frappe.throw("No active Copilot Chat Configuration found. Please create and enable one.")
		
		return config[0]

	def get_headers(self):
		"""Get headers for API requests"""
		headers = {
			"Content-Type": "application/json",
			"Authorization": f"Bearer {self.api_key}"
		}
		
		if self.additional_headers:
			try:
				additional = json.loads(self.additional_headers)
				headers.update(additional)
			except json.JSONDecodeError:
				pass
		
		return headers
