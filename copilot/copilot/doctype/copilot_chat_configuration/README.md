# Copilot Chat Configuration

## Overview
This DocType stores the configuration for the Frappe Copilot AI assistant, including API endpoints, models, and system prompts.

## Fields
- **Configuration Name**: Unique identifier for the configuration
- **AI Model**: The AI model to use (e.g., gpt-4, claude-3, etc.)
- **API Endpoint**: The API endpoint URL for the AI service
- **API Key**: Authentication key for the AI service
- **System Prompt**: The system prompt that defines the AI's behavior and expertise
- **Enabled**: Whether this configuration is active
- **Additional Headers**: JSON formatted additional headers for API requests

## Usage
1. Create a new Copilot Chat Configuration
2. Fill in your AI service details
3. Set the system prompt (a default Frappe-focused prompt is provided)
4. Enable the configuration
5. Test the configuration using the "Test Configuration" button
