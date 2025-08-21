# Copyright (c) 2025, philmaxsnr@gmail.com and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
import json


class CopilotChatConfiguration(Document):
	def validate(self):
		# Set defaults based on provider
		if self.provider == "OpenAI":
			if not self.ai_model:
				self.ai_model = "gpt-4o-mini"
			if not self.api_endpoint:
				self.api_endpoint = "https://api.openai.com/v1/chat/completions"
		elif self.provider == "Claude AI":
			if not self.claude_model:
				self.claude_model = "claude-3-5-sonnet-20241022"
			if not self.claude_api_endpoint:
				self.claude_api_endpoint = "https://api.anthropic.com/v1/messages"
		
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
			fields=["name", "provider", "ai_model", "claude_model", "api_endpoint", "claude_api_endpoint", "api_key", "system_prompt", "additional_headers"],
			limit=1
		)
		
		if not config:
			frappe.throw("No active Copilot Chat Configuration found. Please create and enable one.")
		
		return config[0]

	def get_headers(self):
		"""Get headers for API requests"""
		if self.provider == "OpenAI":
			headers = {
				"Content-Type": "application/json",
				"Authorization": f"Bearer {self.api_key}"
			}
		elif self.provider == "Claude AI":
			headers = {
				"Content-Type": "application/json",
				"x-api-key": self.api_key,
				"anthropic-version": "2023-06-01"
			}
		else:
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

	def get_model(self):
		"""Get the appropriate model based on provider"""
		if self.provider == "Claude AI":
			return self.claude_model or "claude-3-5-sonnet-20241022"
		else:
			return self.ai_model or "gpt-4o-mini"

	def get_endpoint(self):
		"""Get the appropriate API endpoint based on provider"""
		if self.provider == "Claude AI":
			return self.claude_api_endpoint or "https://api.anthropic.com/v1/messages"
		else:
			return self.api_endpoint or "https://api.openai.com/v1/chat/completions"
