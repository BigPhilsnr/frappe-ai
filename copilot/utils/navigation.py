import frappe
from frappe import _

def get_navigation_items():
    """
    Add Enhanced Copilot to navigation
    """
    return [
        {
            "label": _("Enhanced AI Assistant"),
            "url": "/enhanced-copilot",
            "icon": "fa fa-robot",
            "description": _("Access the modern AI-powered assistant"),
            "category": "AI Tools"
        }
    ]

@frappe.whitelist()
def add_enhanced_copilot_to_desk():
    """
    Add Enhanced Copilot workspace to desk
    """
    try:
        # Create or update workspace
        workspace_name = "Enhanced AI Assistant"
        
        if frappe.db.exists("Workspace", workspace_name):
            workspace = frappe.get_doc("Workspace", workspace_name)
        else:
            workspace = frappe.new_doc("Workspace")
            workspace.title = workspace_name
            workspace.module = "Copilot"
            workspace.icon = "robot"
            workspace.indicator_color = "blue"
            workspace.is_standard = 0
            workspace.public = 1
        
        # Clear existing links
        workspace.links = []
        
        # Add enhanced copilot link
        workspace.append("links", {
            "type": "Link",
            "link_type": "Page",
            "link_name": "enhanced-copilot",
            "label": "Enhanced AI Assistant",
            "icon": "robot",
            "description": "Modern AI-powered assistant with advanced features"
        })
        
        # Add configuration link
        workspace.append("links", {
            "type": "Link", 
            "link_type": "DocType",
            "link_name": "Copilot Settings",
            "label": "AI Configuration",
            "icon": "settings",
            "description": "Configure AI providers and settings"
        })
        
        # Add user preferences link
        workspace.append("links", {
            "type": "Link",
            "link_type": "DocType", 
            "link_name": "Copilot User Preferences",
            "label": "User Preferences",
            "icon": "user",
            "description": "Customize your AI assistant experience"
        })
        
        # Add chat sessions link
        workspace.append("links", {
            "type": "Link",
            "link_type": "DocType",
            "link_name": "Copilot Chat Session", 
            "label": "Chat History",
            "icon": "chat",
            "description": "View and manage your chat sessions"
        })
        
        workspace.save()
        
        return {
            "success": True,
            "message": f"Enhanced AI Assistant workspace created/updated successfully",
            "workspace_name": workspace_name
        }
        
    except Exception as e:
        frappe.log_error(f"Error creating Enhanced Copilot workspace: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def setup_enhanced_navigation():
    """
    Setup enhanced navigation items during installation
    """
    try:
        # Add to desk
        result = add_enhanced_copilot_to_desk()
        
        if result.get("success"):
            frappe.logger().info("Enhanced Copilot workspace setup completed")
        else:
            frappe.logger().error(f"Failed to setup Enhanced Copilot workspace: {result.get('error')}")
        
        return result
        
    except Exception as e:
        frappe.log_error(f"Error in setup_enhanced_navigation: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }
