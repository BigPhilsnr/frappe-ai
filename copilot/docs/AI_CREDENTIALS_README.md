# AI Credentials Management System

## Overview

The **AI Credentials** DocType provides centralized, secure management of AI service credentials for the Copilot app. It supports multiple AI providers, secure credential storage, and dynamic model client creation.

## Features

- 🔐 **Secure Storage**: Credentials stored using Frappe's encrypted password fields
- 🤖 **Multi-Provider Support**: OpenAI, Anthropic, Azure OpenAI, AWS Bedrock, Google AI, Local Models
- ⭐ **Default Provider**: Set any provider as default for automatic selection
- 🎛️ **Configurable Parameters**: Temperature, max tokens, timeouts, retries
- 🎤 **Voice Services**: Integrated Deepgram and ElevenLabs API keys
- 🔄 **Easy Switching**: Change providers without code modifications
- ✅ **Connection Testing**: Built-in connection test functionality

## Supported AI Providers

| Provider | Model Examples | Features |
|----------|---------------|----------|
| **OpenAI** | gpt-4o-mini, gpt-4o, gpt-4-turbo | Chat completions, embeddings |
| **Anthropic** | claude-sonnet-4, claude-3-opus | Advanced reasoning, long context |
| **Azure OpenAI** | gpt-4, gpt-3.5-turbo | Enterprise OpenAI via Azure |
| **AWS Bedrock** | anthropic.claude-v2, amazon.titan | AWS-hosted models |
| **Google AI** | gemini-pro, palm | Google's AI models |
| **Local Model** | Custom endpoints | Self-hosted models |

## Installation

### 1. Create DocType (Already Done)

The AI Credentials DocType has been created in `/apps/copilot/copilot/copilot/doctype/ai_credentials/`

### 2. Migrate Database

```bash
cd /home/frappe/frappe-bench
bench --site api.boror.shop migrate
```

### 3. Initialize Credentials

```bash
# Run the initialization script
bench --site api.boror.shop console < apps/copilot/copilot/api/init_ai_credentials.py
```

Or import from environment variables via the UI.

## Usage

### Access via UI

1. Navigate to: **Desk → Copilot → AI Credentials**
2. Click **New** to create credentials
3. Fill in provider details and API keys
4. Set as **Default** if desired
5. Click **Test Connection** to verify

### Programmatic Usage

#### Get Default Model Client

```python
from copilot.copilot.doctype.ai_credentials.ai_credentials import get_model

# Get default AI model client
client = get_model()

# Use with OpenAI API
response = client.chat.completions.create(
    model=client._model_id,
    messages=[
        {"role": "user", "content": "Hello!"}
    ],
    temperature=client._temperature,
    max_tokens=client._max_tokens
)

print(response.choices[0].message.content)
```

#### Specify Credentials

```python
# Use specific credentials
client = get_model(credentials_name="Anthropic Claude")

# Or with overrides
client = get_model(temperature=0.9, max_tokens=2000)
```

#### Access Document Directly

```python
import frappe

# Get credentials document
doc = frappe.get_doc("AI Credentials", "Default OpenAI")

# Get model client
client = doc.get_model()

# Get voice credentials
voice_creds = doc.get_voice_credentials()
deepgram_key = voice_creds['deepgram_api_key']
elevenlabs_key = voice_creds['elevenlabs_api_key']
```

## DocType Structure

### Basic Fields

- **Provider Name**: Unique identifier for the credentials
- **Provider Type**: Select from supported providers
- **Is Default**: Mark as default provider
- **Is Active**: Enable/disable credentials

### Provider-Specific Fields

#### OpenAI Configuration
- `openai_api_key`: OpenAI API key
- `openai_model_id`: Model identifier (default: gpt-4o-mini)

#### Anthropic Configuration
- `anthropic_api_key`: Anthropic API key
- `anthropic_model_id`: Model identifier (default: claude-sonnet-4-20250514)

#### Voice Services
- `deepgram_api_key`: Deepgram API key for speech-to-text
- `elevenlabs_api_key`: ElevenLabs API key for text-to-speech

### Advanced Settings

- **Custom Endpoint**: Override default API endpoint
- **Timeout**: Request timeout in seconds (default: 60)
- **Max Retries**: Number of retry attempts (default: 3)
- **Temperature**: Model temperature 0.0-2.0 (default: 0.7)
- **Max Tokens**: Maximum tokens in response
- **Top P**: Nucleus sampling parameter (default: 1.0)

## API Reference

### Class Methods

#### `AICredentials.get_model(**kwargs)`

Create and return an AI model client.

**Parameters:**
- `model`: Override default model ID
- `temperature`: Override default temperature
- `max_tokens`: Override default max tokens
- `timeout`: Override default timeout
- `max_retries`: Override default retry count

**Returns:** Configured AI client (OpenAI, Anthropic, etc.)

**Example:**
```python
doc = frappe.get_doc("AI Credentials", "Default OpenAI")
client = doc.get_model(temperature=0.9)
```

#### `AICredentials.get_voice_credentials()`

Get voice service API keys.

**Returns:** Dict with `deepgram_api_key` and `elevenlabs_api_key`

### Whitelisted Functions

#### `get_default_credentials()`

Get the name of the default AI credentials document.

**Returns:** String (document name) or None

#### `get_model(credentials_name=None, **kwargs)`

Get an AI model client using default or specified credentials.

**Parameters:**
- `credentials_name`: Optional credentials document name
- `**kwargs`: Model configuration overrides

**Returns:** Configured AI client

#### `test_connection(credentials_name)`

Test the connection for given credentials.

**Parameters:**
- `credentials_name`: Name of AI Credentials document

**Returns:** Dict with success status and message

#### `import_from_env()`

Import credentials from environment variables.

**Environment Variables:**
- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY`
- `DEEPGRAM_API_KEY`
- `ELEVENLABS_API_KEY`
- `OPENAI_MODEL_ID`
- `ANTHROPIC_MODEL_ID`
- `AI_PROVIDER`

**Returns:** Created credentials document name

## Integration with Copilot Swarm

The AI Credentials system is integrated with the memory-enhanced Copilot swarm:

### Memory Tools Integration

```python
class MemoryTools:
    def _get_openai_api_key(self) -> Optional[str]:
        """Get OpenAI API key from AI Credentials"""
        from copilot.copilot.doctype.ai_credentials.ai_credentials import get_default_credentials
        
        credentials_name = get_default_credentials()
        if credentials_name:
            doc = frappe.get_doc("AI Credentials", credentials_name)
            return doc.get_password("openai_api_key")
        return None
```

### LLM Response Generation

```python
def generate_contextual_response(self, query, memories=None):
    """Generate response using AI Credentials"""
    from copilot.copilot.doctype.ai_credentials.ai_credentials import get_model
    
    client = get_model()
    response = client.chat.completions.create(
        model=client._model_id,
        messages=[...],
        temperature=client._temperature
    )
    return response.choices[0].message.content
```

## Your Configured Credentials

Based on the initialization, you have:

### 1. Default OpenAI
- **Provider**: OpenAI
- **Model**: gpt-4o-mini
- **API Key**: Configured ✓
- **Status**: Default, Active

### 2. Anthropic Claude
- **Provider**: Anthropic
- **Model**: claude-sonnet-4-20250514
- **API Key**: Configured ✓
- **Status**: Active

### Voice Services
- **Deepgram**: Configured ✓
- **ElevenLabs**: Configured ✓

## Testing

### Test via UI

1. Go to AI Credentials list
2. Open a credentials document
3. Click **Test Connection** button
4. Verify success message

### Test via Code

```python
from copilot.copilot.doctype.ai_credentials.ai_credentials import test_connection

result = test_connection("Default OpenAI")
print(result)
# {'success': True, 'message': 'OpenAI connection successful', 'model': 'gpt-4o-mini'}
```

### Test Model Creation

```python
from copilot.copilot.doctype.ai_credentials.ai_credentials import get_model

# Get client
client = get_model()

# Test API call
response = client.chat.completions.create(
    model=client._model_id,
    messages=[{"role": "user", "content": "Test"}],
    max_tokens=10
)

print(response.choices[0].message.content)
```

## Security Best Practices

1. **Never commit API keys** to version control
2. **Use environment variables** for sensitive data in production
3. **Restrict permissions** to System Manager and Copilot Admin roles
4. **Rotate keys regularly** and update in AI Credentials
5. **Use different keys** for development and production
6. **Monitor usage** through provider dashboards

## Troubleshooting

### Connection Failed

**Problem**: Test connection fails  
**Solution**: 
- Verify API key is correct
- Check network connectivity
- Ensure provider service is available
- Check custom endpoint if configured

### Model Not Found

**Problem**: Model ID not recognized  
**Solution**:
- Verify model ID matches provider's format
- Check model availability in your account
- Update to supported model version

### No Default Credentials

**Problem**: `get_model()` fails with no credentials  
**Solution**:
- Create AI Credentials document
- Set one as default
- Or specify credentials_name explicitly

### Import from Environment Fails

**Problem**: Environment variables not found  
**Solution**:
- Set environment variables in shell
- Add to site_config.json
- Restart Frappe services

## Examples

### Example 1: Chat Completion

```python
from copilot.copilot.doctype.ai_credentials.ai_credentials import get_model

client = get_model()
response = client.chat.completions.create(
    model=client._model_id,
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Explain AI credentials in one sentence."}
    ]
)

print(response.choices[0].message.content)
```

### Example 2: Switch Providers

```python
# Use OpenAI (default)
openai_client = get_model()

# Switch to Anthropic
anthropic_client = get_model(credentials_name="Anthropic Claude")

# Use Anthropic
response = anthropic_client.messages.create(
    model=anthropic_client._model_id,
    messages=[{"role": "user", "content": "Hello"}],
    max_tokens=100
)
```

### Example 3: Custom Configuration

```python
# Override default settings
client = get_model(
    temperature=0.9,
    max_tokens=2000,
    timeout=120
)

response = client.chat.completions.create(
    model=client._model_id,
    messages=[...],
    temperature=client._temperature,  # Uses overridden value
    max_tokens=client._max_tokens      # Uses overridden value
)
```

## Benefits

✅ **Centralized Management**: All AI credentials in one place  
✅ **Secure Storage**: Encrypted password fields  
✅ **Easy Switching**: Change providers without code changes  
✅ **Version Control Safe**: Credentials not in code  
✅ **Multi-Provider**: Support for all major AI services  
✅ **Configurable**: Fine-tune model parameters  
✅ **Testable**: Built-in connection testing  
✅ **Integrated**: Works seamlessly with Copilot swarm

## Next Steps

1. ✅ **Created**: AI Credentials DocType
2. ✅ **Migrated**: Database updated
3. ✅ **Initialized**: Default credentials created
4. ✅ **Tested**: OpenAI connection working
5. 📝 **Use**: Access via Desk → Copilot → AI Credentials
6. 🔄 **Configure**: Add more providers as needed
7. 🎯 **Integrate**: Use `get_model()` in your code

---

**AI Credentials System**: Secure, flexible, and production-ready! 🚀