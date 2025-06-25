# Copyright (c) 2025, philmaxsnr@gmail.com and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now


class CopilotChatSession(Document):
	def before_insert(self):
		if not self.user:
			self.user = frappe.session.user
		if not self.created_on:
			self.created_on = now()
		self.last_updated = now()

	def before_save(self):
		self.last_updated = now()

	def add_message(self, role, content, metadata=None):
		"""Add a message to the chat session"""
		self.append("messages", {
			"role": role,
			"content": content,
			"timestamp": now(),
			"metadata": frappe.as_json(metadata) if metadata else None
		})
		self.save()

	def get_conversation_history(self, include_system=True):
		"""Get conversation history in OpenAI format"""
		messages = []
		
		if include_system:
			config = frappe.get_doc("Copilot Chat Configuration", self.configuration)
			messages.append({
				"role": "system",
				"content": config.system_prompt
			})
		
		for msg in self.messages:
			messages.append({
				"role": msg.role,
				"content": msg.content
			})
		
		return messages
