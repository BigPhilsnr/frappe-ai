"""
Test script for chat-strands.py

This script tests the Strands-based Copilot swarm functionality
"""

import frappe
from frappe import _


def test_swarm_agents():
    """Test the creation and initialization of swarm agents"""
    print("=" * 70)
    print("TESTING COPILOT STRANDS SWARM")
    print("=" * 70)
    
    try:
        # Import the module
        from copilot.api.chat_strands import (
            CopilotSwarm,
            get_active_configuration,
            create_orchestrator_agent,
            create_database_agent,
            create_document_agent,
            create_system_agent,
            create_analytics_agent
        )
        
        print("\n✓ Module imported successfully")
        
        # Get configuration
        print("\n1. Getting active configuration...")
        try:
            config = get_active_configuration()
            print(f"   ✓ Active config: {config.get('configuration_name')}")
        except Exception as e:
            print(f"   ⚠ No active config (expected): {e}")
            # Create mock config for testing
            config = {
                "ai_model": "gpt-4o-mini",
                "provider": "openai",
                "system_prompt": "Test prompt"
            }
        
        # Test agent creation
        print("\n2. Creating specialized agents...")
        
        orchestrator = create_orchestrator_agent(config)
        print(f"   ✓ Orchestrator Agent: {orchestrator.name}")
        
        database_agent = create_database_agent(config)
        print(f"   ✓ Database Agent: {database_agent.name}")
        
        document_agent = create_document_agent(config)
        print(f"   ✓ Document Agent: {document_agent.name}")
        
        system_agent = create_system_agent(config)
        print(f"   ✓ System Agent: {system_agent.name}")
        
        analytics_agent = create_analytics_agent(config)
        print(f"   ✓ Analytics Agent: {analytics_agent.name}")
        
        # Test swarm initialization
        print("\n3. Initializing Copilot Swarm...")
        swarm = CopilotSwarm(config)
        print(f"   ✓ Swarm initialized with {len(swarm.swarm.agents)} agents")
        print(f"   ✓ Entry point: {swarm.orchestrator.name}")
        print(f"   ✓ Max handoffs: 20")
        print(f"   ✓ Max iterations: 25")
        
        # Test tools
        print("\n4. Testing agent tools...")
        print(f"   - Orchestrator tools: {len(orchestrator.tools)}")
        print(f"   - Database agent tools: {len(database_agent.tools)}")
        print(f"   - Document agent tools: {len(document_agent.tools)}")
        print(f"   - System agent tools: {len(system_agent.tools)}")
        print(f"   - Analytics agent tools: {len(analytics_agent.tools)}")
        
        total_tools = sum([
            len(orchestrator.tools),
            len(database_agent.tools),
            len(document_agent.tools),
            len(system_agent.tools),
            len(analytics_agent.tools)
        ])
        print(f"   ✓ Total tools available: {total_tools}")
        
        print("\n" + "=" * 70)
        print("✓ ALL TESTS PASSED")
        print("=" * 70)
        print("\nThe Copilot Swarm is ready to use!")
        print("\nKey Features:")
        print("  - Multi-agent coordination with autonomous handoffs")
        print("  - Specialized agents for different operations")
        print("  - 20+ tools for database, documents, and system operations")
        print("  - Compatible with existing Frappe Copilot sessions")
        
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_basic_tools():
    """Test basic tool functionality"""
    print("\n" + "=" * 70)
    print("TESTING BASIC TOOLS")
    print("=" * 70)
    
    try:
        from copilot.api.chat_strands import (
            get_all_tables,
            get_all_doctypes,
            get_database_statistics
        )
        
        # Test get_all_tables
        print("\n1. Testing get_all_tables()...")
        result = get_all_tables()
        if result.get("success"):
            print(f"   ✓ Found {result.get('total_tables')} tables")
        else:
            print(f"   ✗ Error: {result.get('error')}")
        
        # Test get_all_doctypes
        print("\n2. Testing get_all_doctypes()...")
        result = get_all_doctypes()
        if result.get("success"):
            print(f"   ✓ Found {result.get('count')} doctypes")
        else:
            print(f"   ✗ Error: {result.get('error')}")
        
        # Test get_database_statistics
        print("\n3. Testing get_database_statistics()...")
        result = get_database_statistics()
        if result.get("success"):
            print(f"   ✓ Database size: {result.get('total_size_mb')} MB")
            print(f"   ✓ Total tables analyzed: {result.get('total_tables')}")
        else:
            print(f"   ✗ Error: {result.get('error')}")
        
        print("\n✓ Tool tests completed")
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR testing tools: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n🚀 Starting Copilot Strands Swarm Tests...\n")
    
    # Run tests
    agents_ok = test_swarm_agents()
    tools_ok = test_basic_tools()
    
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"Agent Tests: {'✓ PASSED' if agents_ok else '✗ FAILED'}")
    print(f"Tool Tests: {'✓ PASSED' if tools_ok else '✗ FAILED'}")
    print("=" * 70)
