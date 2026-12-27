#!/usr/bin/env python3
"""
Test Socket.IO integration for Copilot

This script tests the socket event emissions during message processing.
"""

import frappe
from copilot.api.chat_strands import emit_to_user, CopilotSwarm

def test_socket_emissions():
    """Test that socket events are properly emitted"""
    
    print("\n" + "="*80)
    print("Testing Socket.IO Integration")
    print("="*80)
    
    # Test 1: Basic emission
    print("\n1. Testing emit_to_user function...")
    try:
        emit_to_user(
            event="test_event",
            data={"message": "Test emission"},
            room="Administrator"
        )
        print("✅ emit_to_user executed without errors")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test 2: Check if frappe.publish_realtime is available
    print("\n2. Checking frappe.publish_realtime availability...")
    if hasattr(frappe, 'publish_realtime'):
        print("✅ frappe.publish_realtime is available")
    else:
        print("❌ frappe.publish_realtime is NOT available")
    
    # Test 3: Test socket room logic
    print("\n3. Testing socket room assignment...")
    try:
        config = {
            "ai_model": "gpt-4o",
            "provider": "OpenAI"
        }
        swarm = CopilotSwarm(config, user_id="Administrator", socket_room="test_room")
        
        if swarm.socket_room == "test_room":
            print("✅ Custom socket room assigned correctly")
        else:
            print(f"❌ Expected 'test_room', got '{swarm.socket_room}'")
            
        # Test default room
        swarm2 = CopilotSwarm(config, user_id="Administrator")
        if swarm2.socket_room == "Administrator":
            print("✅ Default socket room (user_id) assigned correctly")
        else:
            print(f"❌ Expected 'Administrator', got '{swarm2.socket_room}'")
            
    except Exception as e:
        print(f"❌ Error initializing swarm: {e}")
    
    print("\n" + "="*80)
    print("Socket.IO Integration Test Complete")
    print("="*80)
    print("\nTo test in browser:")
    print("1. Open http://api.boror.shop/app/assistant")
    print("2. Open browser console (F12)")
    print("3. Send a message")
    print("4. Watch for socket events:")
    print("   - copilot_processing_started")
    print("   - copilot_agent_activity")
    print("   - copilot_processing_completed")
    print("="*80 + "\n")


if __name__ == "__main__":
    # Initialize Frappe
    frappe.init(site="api.boror.shop")
    frappe.connect()
    
    test_socket_emissions()
    
    frappe.db.commit()
    frappe.destroy()
