# Copyright (c) 2025, Agizotech and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from typing import Optional, Dict, Any
import os


class AICredentials(Document):
	"""
	AI Credentials DocType for managing AI provider credentials
	and creating AI model clients dynamically
	"""
	
	def validate(self):
		"""Validate the document before saving"""
		# Ensure only one default provider
		if self.is_default:
			frappe.db.sql("""
				UPDATE `tabAI Credentials` 
				SET is_default = 0 
				WHERE name != %s AND is_default = 1
			""", self.name)
		
		# Validate required fields based on provider
		self.validate_provider_credentials()
	
	def validate_provider_credentials(self):
		"""Validate that required credentials are provided for the selected provider"""
		if self.provider_type == "OpenAI" and not self.openai_api_key:
			frappe.throw("OpenAI API Key is required for OpenAI provider")
		
		if self.provider_type == "Anthropic" and not self.anthropic_api_key:
			frappe.throw("Anthropic API Key is required for Anthropic provider")
	
	def get_model(self, **kwargs):
		"""
		Create and return an AI model client based on the provider type
		
		Args:
			**kwargs: Additional parameters to override default settings
			
		Returns:
			AI model client (OpenAI, Anthropic, etc.)
		"""
		if not self.is_active:
			frappe.throw(f"AI Credentials '{self.provider_name}' is not active")
		
		if self.provider_type == "OpenAI":
			return self._get_openai_model(**kwargs)
		elif self.provider_type == "Anthropic":
			return self._get_anthropic_model(**kwargs)
		elif self.provider_type == "Azure OpenAI":
			return self._get_azure_openai_model(**kwargs)
		elif self.provider_type == "Bedrock":
			return self._get_bedrock_model(**kwargs)
		else:
			frappe.throw(f"Unsupported provider type: {self.provider_type}")
	
	def _get_openai_model(self, **kwargs):
		"""Create OpenAI client"""
		try:
			from openai import OpenAI
		except ImportError:
			frappe.throw("OpenAI library not installed. Run: pip install openai")
		
		api_key = self.get_password("openai_api_key")
		
		client_kwargs = {
			"api_key": api_key,
			"timeout": kwargs.get("timeout", self.timeout or 60),
			"max_retries": kwargs.get("max_retries", self.max_retries or 3)
		}
		
		if self.custom_endpoint:
			client_kwargs["base_url"] = self.custom_endpoint
		
		client = OpenAI(**client_kwargs)
		
		# Store model configuration for easy access
		client._model_id = kwargs.get("model", self.openai_model_id or "gpt-4o-mini")
		client._temperature = kwargs.get("temperature", self.temperature or 0.7)
		client._max_tokens = kwargs.get("max_tokens", self.max_tokens)
		client._top_p = kwargs.get("top_p", self.top_p or 1.0)
		
		return client
	
	def _get_anthropic_model(self, **kwargs):
		"""Create Anthropic client"""
		try:
			from anthropic import Anthropic
		except ImportError:
			frappe.throw("Anthropic library not installed. Run: pip install anthropic")
		
		api_key = self.get_password("anthropic_api_key")
		
		client_kwargs = {
			"api_key": api_key,
			"timeout": kwargs.get("timeout", self.timeout or 60),
			"max_retries": kwargs.get("max_retries", self.max_retries or 3)
		}
		
		if self.custom_endpoint:
			client_kwargs["base_url"] = self.custom_endpoint
		
		client = Anthropic(**client_kwargs)
		
		# Store model configuration
		client._model_id = kwargs.get("model", self.anthropic_model_id or "claude-sonnet-4-20250514")
		client._temperature = kwargs.get("temperature", self.temperature or 0.7)
		client._max_tokens = kwargs.get("max_tokens", self.max_tokens or 4096)
		client._top_p = kwargs.get("top_p", self.top_p or 1.0)
		
		return client
	
	def _get_azure_openai_model(self, **kwargs):
		"""Create Azure OpenAI client"""
		try:
			from openai import AzureOpenAI
		except ImportError:
			frappe.throw("OpenAI library not installed. Run: pip install openai")
		
		api_key = self.get_password("openai_api_key")
		
		if not self.custom_endpoint:
			frappe.throw("Custom endpoint (Azure endpoint) is required for Azure OpenAI")
		
		client_kwargs = {
			"api_key": api_key,
			"azure_endpoint": self.custom_endpoint,
			"api_version": kwargs.get("api_version", "2024-02-15-preview"),
			"timeout": kwargs.get("timeout", self.timeout or 60),
			"max_retries": kwargs.get("max_retries", self.max_retries or 3)
		}
		
		client = AzureOpenAI(**client_kwargs)
		
		client._model_id = kwargs.get("model", self.openai_model_id or "gpt-4o-mini")
		client._temperature = kwargs.get("temperature", self.temperature or 0.7)
		client._max_tokens = kwargs.get("max_tokens", self.max_tokens)
		client._top_p = kwargs.get("top_p", self.top_p or 1.0)
		
		return client
	
	def _get_bedrock_model(self, **kwargs):
		"""Create AWS Bedrock client"""
		try:
			import boto3
		except ImportError:
			frappe.throw("Boto3 library not installed. Run: pip install boto3")
		
		# AWS credentials should be set via environment or IAM role
		client = boto3.client('bedrock-runtime')
		
		# Store model configuration
		client._model_id = kwargs.get("model", self.anthropic_model_id or "anthropic.claude-v2")
		client._temperature = kwargs.get("temperature", self.temperature or 0.7)
		client._max_tokens = kwargs.get("max_tokens", self.max_tokens or 4096)
		
		return client
	
	def get_voice_credentials(self) -> Dict[str, str]:
		"""Get voice service credentials"""
		return {
			"deepgram_api_key": self.get_password("deepgram_api_key") if self.deepgram_api_key else None,
			"elevenlabs_api_key": self.get_password("elevenlabs_api_key") if self.elevenlabs_api_key else None
		}


# Helper functions for easy access

@frappe.whitelist()
def get_default_credentials() -> Optional[str]:
	"""Get the default AI credentials document name"""
	credentials = frappe.get_all(
		"AI Credentials",
		filters={"is_default": 1, "is_active": 1},
		limit=1
	)
	
	if credentials:
		return credentials[0].name
	
	# If no default, get the first active one
	credentials = frappe.get_all(
		"AI Credentials",
		filters={"is_active": 1},
		order_by="creation desc",
		limit=1
	)
	
	return credentials[0].name if credentials else None


@frappe.whitelist()
def get_model(credentials_name: Optional[str] = None, **kwargs):
	"""
	Get an AI model client
	
	Args:
		credentials_name: Name of the AI Credentials document (optional, uses default if not provided)
		**kwargs: Additional parameters for model configuration
		
	Returns:
		AI model client
	"""
	if not credentials_name:
		credentials_name = get_default_credentials()
	
	if not credentials_name:
		frappe.throw("No AI Credentials configured. Please create an AI Credentials document first.")
	
	doc = frappe.get_doc("AI Credentials", credentials_name)
	return doc.get_model(**kwargs)


@frappe.whitelist()
def create_default_credentials(
	openai_api_key: str,
	anthropic_api_key: Optional[str] = None,
	deepgram_api_key: Optional[str] = None,
	elevenlabs_api_key: Optional[str] = None,
	provider_type: str = "OpenAI",
	openai_model_id: str = "gpt-4o-mini",
	anthropic_model_id: str = "claude-sonnet-4-20250514"
):
	"""
	Create default AI credentials from environment variables or parameters
	
	Args:
		openai_api_key: OpenAI API key
		anthropic_api_key: Anthropic API key (optional)
		deepgram_api_key: Deepgram API key (optional)
		elevenlabs_api_key: ElevenLabs API key (optional)
		provider_type: Default provider type
		openai_model_id: OpenAI model ID
		anthropic_model_id: Anthropic model ID
	"""
	# Check if default already exists
	existing = frappe.get_all("AI Credentials", filters={"is_default": 1}, limit=1)
	if existing:
		frappe.msgprint(f"Default AI Credentials already exists: {existing[0].name}")
		return existing[0].name
	
	doc = frappe.get_doc({
		"doctype": "AI Credentials",
		"provider_name": f"Default {provider_type}",
		"provider_type": provider_type,
		"is_default": 1,
		"is_active": 1,
		"openai_api_key": openai_api_key,
		"openai_model_id": openai_model_id,
		"anthropic_api_key": anthropic_api_key,
		"anthropic_model_id": anthropic_model_id,
		"deepgram_api_key": deepgram_api_key,
		"elevenlabs_api_key": elevenlabs_api_key,
		"temperature": 0.7,
		"timeout": 60,
		"max_retries": 3
	})
	
	doc.insert()
	frappe.db.commit()
	
	frappe.msgprint(f"Default AI Credentials created: {doc.name}")
	return doc.name


@frappe.whitelist()
def test_connection(credentials_name: str) -> Dict[str, Any]:
	"""
	Test the connection for given credentials
	
	Args:
		credentials_name: Name of the AI Credentials document
		
	Returns:
		Dict with success status and message
	"""
	try:
		doc = frappe.get_doc("AI Credentials", credentials_name)
		
		if doc.provider_type == "OpenAI":
			client = doc.get_model()
			# Test with a simple completion
			response = client.chat.completions.create(
				model=client._model_id,
				messages=[{"role": "user", "content": "Say 'Connection successful'"}],
				max_tokens=10
			)
			return {
				"success": True,
				"message": "OpenAI connection successful",
				"model": client._model_id
			}
		
		elif doc.provider_type == "Anthropic":
			client = doc.get_model()
			# Test with a simple message
			response = client.messages.create(
				model=client._model_id,
				max_tokens=10,
				messages=[{"role": "user", "content": "Say 'Connection successful'"}]
			)
			return {
				"success": True,
				"message": "Anthropic connection successful",
				"model": client._model_id
			}
		
		else:
			return {
				"success": False,
				"error": f"Connection test not implemented for {doc.provider_type}"
			}
	
	except Exception as e:
		frappe.log_error(f"AI Credentials test failed: {str(e)}", "AI Credentials Test")
		return {
			"success": False,
			"error": str(e)
		}


@frappe.whitelist()
def import_from_env():
	"""
	Import AI credentials from environment variables
	"""
	env_mapping = {
		"OPENAI_API_KEY": "openai_api_key",
		"ANTHROPIC_API_KEY": "anthropic_api_key",
		"DEEPGRAM_API_KEY": "deepgram_api_key",
		"ELEVENLABS_API_KEY": "elevenlabs_api_key",
		"OPENAI_MODEL_ID": "openai_model_id",
		"ANTHROPIC_MODEL_ID": "anthropic_model_id",
		"AI_PROVIDER": "provider_type"
	}
	
	credentials = {}
	for env_key, field_name in env_mapping.items():
		value = os.getenv(env_key)
		if value:
			credentials[field_name] = value
	
	if not credentials:
		frappe.throw("No AI credentials found in environment variables")
	
	# Determine provider type
	provider_type = credentials.get("provider_type", "openai").title()
	if provider_type.lower() == "openai":
		provider_type = "OpenAI"
	elif provider_type.lower() == "anthropic":
		provider_type = "Anthropic"
	
	return create_default_credentials(
		openai_api_key=credentials.get("openai_api_key", ""),
		anthropic_api_key=credentials.get("anthropic_api_key"),
		deepgram_api_key=credentials.get("deepgram_api_key"),
		elevenlabs_api_key=credentials.get("elevenlabs_api_key"),
		provider_type=provider_type,
		openai_model_id=credentials.get("openai_model_id", "gpt-4o-mini"),
		anthropic_model_id=credentials.get("anthropic_model_id", "claude-sonnet-4-20250514")
	)
