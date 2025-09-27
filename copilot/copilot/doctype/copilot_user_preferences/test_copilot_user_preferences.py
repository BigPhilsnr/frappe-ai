# Copyright (c) 2024, Frappe Technologies and Contributors
# See license.txt

import frappe
import unittest

class TestCopilotUserPreferences(unittest.TestCase):
    def setUp(self):
        """Set up test data"""
        self.test_user = "test@example.com"
        
        # Create test user if doesn't exist
        if not frappe.db.exists("User", self.test_user):
            user = frappe.new_doc("User")
            user.email = self.test_user
            user.first_name = "Test"
            user.last_name = "User"
            user.save(ignore_permissions=True)
    
    def tearDown(self):
        """Clean up test data"""
        # Delete test preferences
        if frappe.db.exists("Copilot User Preferences", self.test_user):
            frappe.delete_doc("Copilot User Preferences", self.test_user, ignore_permissions=True)
    
    def test_create_preferences(self):
        """Test creating user preferences"""
        from copilot.copilot.doctype.copilot_user_preferences.copilot_user_preferences import CopilotUserPreferences
        
        # Create preferences
        prefs = CopilotUserPreferences.create_default_preferences(self.test_user)
        
        # Verify creation
        self.assertTrue(frappe.db.exists("Copilot User Preferences", self.test_user))
        self.assertEqual(prefs.user, self.test_user)
        self.assertEqual(prefs.theme, "light")
        self.assertEqual(prefs.response_style, "detailed")
    
    def test_get_preferences(self):
        """Test getting user preferences"""
        from copilot.copilot.doctype.copilot_user_preferences.copilot_user_preferences import CopilotUserPreferences
        
        # Create preferences first
        CopilotUserPreferences.create_default_preferences(self.test_user)
        
        # Get preferences
        prefs = CopilotUserPreferences.get_user_preferences(self.test_user)
        
        # Verify preferences
        self.assertIsInstance(prefs, dict)
        self.assertIn("theme", prefs)
        self.assertIn("voice_enabled", prefs)
        self.assertIn("auto_suggest", prefs)
    
    def test_validation(self):
        """Test preference validation"""
        doc = frappe.new_doc("Copilot User Preferences")
        doc.user = self.test_user
        doc.font_size = 25  # Invalid size
        
        # Should raise validation error
        with self.assertRaises(frappe.ValidationError):
            doc.save()
    
    def test_default_preferences_for_nonexistent_user(self):
        """Test getting default preferences for user without saved preferences"""
        from copilot.copilot.doctype.copilot_user_preferences.copilot_user_preferences import CopilotUserPreferences
        
        # Get preferences for user without saved preferences
        prefs = CopilotUserPreferences.get_user_preferences("nonexistent@example.com")
        
        # Should return defaults
        self.assertEqual(prefs["theme"], "light")
        self.assertEqual(prefs["response_style"], "detailed")
        self.assertTrue(prefs["auto_suggest"])
        self.assertFalse(prefs["voice_enabled"])
