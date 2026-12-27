#!/usr/bin/env python3
"""
Script to initialize AI Credentials from environment variables
Run this to populate the AI Credentials DocType with your API keys
"""

import os

import frappe


def init_ai_credentials():
    """Initialize AI Credentials from environment variables"""
    
    print("\n" + "=" * 70)
    print("INITIALIZING AI CREDENTIALS")
    print("=" * 70)
    
    # Credentials are read from environment variables (never hard-code API keys)
    credentials_data = {
        "openai_api_key": os.environ.get("OPENAI_API_KEY", ""),
        "anthropic_api_key": os.environ.get("ANTHROPIC_API_KEY", ""),
        "deepgram_api_key": os.environ.get("DEEPGRAM_API_KEY", ""),
        "elevenlabs_api_key": os.environ.get("ELEVENLABS_API_KEY", ""),
        "openai_model_id": "gpt-4o-mini",
        "anthropic_model_id": "claude-sonnet-4-20250514",
        "provider_type": "OpenAI"  # Default provider
    }
    
    # Check if AI Credentials doctype exists
    if not frappe.db.exists("DocType", "AI Credentials"):
        print("❌ AI Credentials DocType not found. Please run:")
        print("   bench migrate")
        return
    
    # Check if default credentials already exist
    existing = frappe.get_all("AI Credentials", filters={"is_default": 1}, limit=1)
    
    if existing:
        print(f"\n✅ Default AI Credentials already exist: {existing[0].name}")
        
        # Update existing
        doc = frappe.get_doc("AI Credentials", existing[0].name)
        print(f"   Updating existing credentials...")
        
        for key, value in credentials_data.items():
            if hasattr(doc, key) and value:
                setattr(doc, key, value)
        
        doc.save()
        frappe.db.commit()
        print("   ✓ Updated successfully")
    else:
        print("\n📝 Creating new AI Credentials...")
        
        # Create new
        doc = frappe.get_doc({
            "doctype": "AI Credentials",
            "provider_name": "Default OpenAI",
            "is_default": 1,
            "is_active": 1,
            **credentials_data,
            "temperature": 0.7,
            "timeout": 60,
            "max_retries": 3,
            "top_p": 1.0
        })
        
        doc.insert()
        frappe.db.commit()
        print(f"   ✓ Created: {doc.name}")
    
    # Create Anthropic credentials as well
    anthropic_exists = frappe.get_all(
        "AI Credentials",
        filters={"provider_type": "Anthropic"},
        limit=1
    )
    
    if not anthropic_exists:
        print("\n📝 Creating Anthropic credentials...")
        
        anthropic_doc = frappe.get_doc({
            "doctype": "AI Credentials",
            "provider_name": "Anthropic Claude",
            "provider_type": "Anthropic",
            "is_default": 0,
            "is_active": 1,
            "anthropic_api_key": credentials_data["anthropic_api_key"],
            "anthropic_model_id": credentials_data["anthropic_model_id"],
            "temperature": 0.7,
            "timeout": 60,
            "max_retries": 3,
            "top_p": 1.0
        })
        
        anthropic_doc.insert()
        frappe.db.commit()
        print(f"   ✓ Created: {anthropic_doc.name}")
    
    # Summary
    print("\n" + "=" * 70)
    print("✅ AI CREDENTIALS INITIALIZED")
    print("=" * 70)
    
    all_credentials = frappe.get_all(
        "AI Credentials",
        fields=["name", "provider_type", "is_default", "is_active"]
    )
    
    print(f"\n📊 Available Credentials ({len(all_credentials)}):")
    for cred in all_credentials:
        default_mark = "⭐" if cred.is_default else "  "
        active_mark = "✓" if cred.is_active else "✗"
        print(f"   {default_mark} [{active_mark}] {cred.name} ({cred.provider_type})")
    
    print("\n📚 Usage:")
    print("   # Get default model")
    print("   from copilot.copilot.doctype.ai_credentials.ai_credentials import get_model")
    print("   client = get_model()")
    print()
    print("   # Use with OpenAI")
    print("   response = client.chat.completions.create(")
    print("       model=client._model_id,")
    print("       messages=[{'role': 'user', 'content': 'Hello!'}]")
    print("   )")
    print()
    print("   # Or specify credentials")
    print("   client = get_model(credentials_name='Anthropic Claude')")
    
    print("\n✨ Ready to use AI Credentials!")


if __name__ == "__main__":
    init_ai_credentials()
