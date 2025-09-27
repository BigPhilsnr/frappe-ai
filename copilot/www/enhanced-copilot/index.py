import frappe
from frappe import _

def get_context(context):
    """
    Get context for enhanced copilot web page
    """
    context.no_cache = 1
    context.show_sidebar = False
    
    # Check if user is logged in
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login"
        raise frappe.Redirect
    
    # Get user preferences
    try:
        from copilot.copilot.doctype.copilot_user_preferences.copilot_user_preferences import CopilotUserPreferences
        user_prefs = CopilotUserPreferences.get_user_preferences()
        context.user_preferences = user_prefs
    except Exception as e:
        frappe.log_error(f"Error getting user preferences: {str(e)}")
        context.user_preferences = {}
    
    # Get system info
    try:
        from copilot.api.enhanced import get_system_info
        context.system_info = get_system_info()
    except Exception as e:
        frappe.log_error(f"Error getting system info: {str(e)}")
        context.system_info = {}
    
    # Check AI provider status
    try:
        copilot_settings = frappe.get_single("Copilot Settings")
        context.ai_providers = {
            "openai_configured": bool(copilot_settings.get("openai_api_key")),
            "claude_configured": bool(copilot_settings.get("claude_api_key"))
        }
    except Exception as e:
        frappe.log_error(f"Error checking AI providers: {str(e)}")
        context.ai_providers = {
            "openai_configured": False,
            "claude_configured": False
        }
    
    # Add metadata
    context.title = _("Enhanced AI Assistant")
    context.description = _("Modern AI-powered assistant with advanced features")
    
    return context
