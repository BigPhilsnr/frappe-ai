# Copyright (c) 2024, Frappe Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class CopilotUserPreferences(Document):
    def validate(self):
        """Validate user preferences"""
        # Ensure font size is within reasonable range
        if self.font_size < 10 or self.font_size > 20:
            frappe.throw("Font size must be between 10 and 20 pixels")
        
        # Validate theme
        valid_themes = ["light", "dark", "auto"]
        if self.theme not in valid_themes:
            frappe.throw(f"Theme must be one of: {', '.join(valid_themes)}")
        
        # Validate response style
        valid_styles = ["detailed", "concise", "technical"]
        if self.response_style not in valid_styles:
            frappe.throw(f"Response style must be one of: {', '.join(valid_styles)}")
        
        # Validate API provider
        valid_providers = ["openai", "claude"]
        if self.api_provider not in valid_providers:
            frappe.throw(f"API provider must be one of: {', '.join(valid_providers)}")
    
    def after_insert(self):
        """Actions after inserting new preferences"""
        frappe.logger().info(f"Created copilot preferences for user: {self.user}")
    
    def on_update(self):
        """Actions after updating preferences"""
        frappe.logger().info(f"Updated copilot preferences for user: {self.user}")
        
        # Clear cache for this user
        frappe.cache().delete_key(f"copilot_preferences_{self.user}")
    
    @staticmethod
    def get_user_preferences(user=None):
        """Get preferences for a user"""
        if not user:
            user = frappe.session.user
        
        # Try to get from cache first
        cache_key = f"copilot_preferences_{user}"
        preferences = frappe.cache().get_value(cache_key)
        
        if not preferences:
            if frappe.db.exists("Copilot User Preferences", user):
                doc = frappe.get_doc("Copilot User Preferences", user)
                preferences = {
                    "theme": doc.theme,
                    "voice_enabled": doc.voice_enabled,
                    "auto_suggest": doc.auto_suggest,
                    "response_style": doc.response_style,
                    "font_size": doc.font_size,
                    "animations_enabled": doc.animations_enabled,
                    "save_conversations": doc.save_conversations,
                    "analytics_enabled": doc.analytics_enabled,
                    "api_provider": doc.api_provider,
                    "debug_mode": doc.debug_mode
                }
            else:
                # Return default preferences
                preferences = {
                    "theme": "light",
                    "voice_enabled": False,
                    "auto_suggest": True,
                    "response_style": "detailed",
                    "font_size": 14,
                    "animations_enabled": True,
                    "save_conversations": True,
                    "analytics_enabled": True,
                    "api_provider": "openai",
                    "debug_mode": False
                }
            
            # Cache for 5 minutes
            frappe.cache().set_value(cache_key, preferences, expires_in_sec=300)
        
        return preferences
    
    @staticmethod
    def create_default_preferences(user):
        """Create default preferences for a user"""
        if not frappe.db.exists("Copilot User Preferences", user):
            doc = frappe.new_doc("Copilot User Preferences")
            doc.user = user
            doc.save(ignore_permissions=True)
            return doc
        return frappe.get_doc("Copilot User Preferences", user)
