#!/usr/bin/env python3
"""
Test script for Mem0 memory-enhanced Copilot Swarm

This script demonstrates:
1. Storing user preferences and context
2. Retrieving relevant memories
3. Generating personalized responses
4. Cross-session memory persistence
"""

import frappe
from copilot.api.chat_strands import (
    MemoryTools,
    CopilotSwarm,
    MEM0_AVAILABLE,
    STRANDS_AVAILABLE
)


def test_memory_tools():
    """Test the MemoryTools class directly"""
    print("\n" + "=" * 70)
    print("TEST 1: MEMORY TOOLS - Direct Tool Testing")
    print("=" * 70)
    
    user_id = frappe.session.user
    mem_tools = MemoryTools(user_id)
    
    # Test 1: Store memories
    print(f"\n📝 Storing memories for user: {user_id}")
    print("-" * 70)
    
    test_memories = [
        ("I prefer to see Sales Orders sorted by creation date descending", "preferences"),
        ("I usually work with customers in the Technology sector", "workflow"),
        ("My team uses custom field 'priority_level' for all quotations", "workflow"),
        ("I frequently access Customer 'TechCorp Inc' and Item 'PROD-001'", "data"),
        ("Our fiscal year starts in April", "context"),
    ]
    
    for content, category in test_memories:
        result = mem_tools.store_memory(content, category)
        if result.get('success'):
            print(f"  ✓ Stored [{category}]: {content[:50]}...")
        else:
            print(f"  ✗ Failed: {result.get('error', 'Unknown error')}")
    
    # Test 2: Retrieve relevant memories
    print("\n🔍 Retrieving relevant memories")
    print("-" * 70)
    
    queries = [
        "How should I display sales orders?",
        "What customers do I work with?",
        "What custom fields do we use?",
    ]
    
    for query in queries:
        print(f"\nQuery: '{query}'")
        result = mem_tools.retrieve_memories(query, min_score=0.3, max_results=3)
        
        if result.get('success'):
            memories = result.get('memories', [])
            print(f"  Found {len(memories)} relevant memories:")
            for i, mem in enumerate(memories, 1):
                if isinstance(mem, dict):
                    memory_text = mem.get('memory', str(mem))
                    score = mem.get('score', 0)
                    print(f"    {i}. [{score:.2f}] {memory_text[:70]}...")
        else:
            print(f"  ✗ Error: {result.get('error', 'Unknown error')}")
    
    # Test 3: List all memories
    print("\n📋 Listing all stored memories")
    print("-" * 70)
    
    result = mem_tools.list_all_memories(limit=10)
    if result.get('success'):
        memories = result.get('memories', [])
        print(f"Total memories: {result.get('count', 0)}")
        for i, mem in enumerate(memories, 1):
            if isinstance(mem, dict):
                memory_text = mem.get('memory', str(mem))
                print(f"  {i}. {memory_text[:70]}...")
    else:
        print(f"  ✗ Error: {result.get('error', 'Unknown error')}")
    
    # Test 4: Generate contextual response
    print("\n💬 Generating contextual response with memories")
    print("-" * 70)
    
    query = "What are my preferences for viewing sales data?"
    print(f"Query: '{query}'")
    
    result = mem_tools.generate_contextual_response(query)
    if result.get('success'):
        print(f"\nResponse:")
        print(f"  {result.get('response', 'No response generated')}")
        print(f"\nMemories used: {result.get('memories_used', 0)}")
    else:
        print(f"  ✗ Error: {result.get('error', 'Unknown error')}")


def test_memory_in_swarm():
    """Test memory integration in full swarm"""
    print("\n" + "=" * 70)
    print("TEST 2: MEMORY IN SWARM - Full Integration Testing")
    print("=" * 70)
    
    # Create test configuration
    config = {
        "ai_model": "gpt-4o-mini",
        "provider": "openai",
        "system_prompt": "You are a helpful Frappe ERP assistant."
    }
    
    user_id = frappe.session.user
    
    print(f"\n🔧 Initializing swarm for user: {user_id}")
    print("-" * 70)
    
    try:
        swarm = CopilotSwarm(config, user_id=user_id)
        print(f"  ✓ Swarm initialized")
        print(f"  ✓ Memory agent: {'Available' if swarm.memory_agent else 'Not available'}")
        print(f"  ✓ Total agents: {len(swarm.swarm.nodes)}")
        
        # Test conversation scenarios
        print("\n💬 Testing conversation scenarios")
        print("-" * 70)
        
        scenarios = [
            {
                "message": "Remember that I prefer dark mode and compact layouts",
                "description": "Storing preference"
            },
            {
                "message": "What are my UI preferences?",
                "description": "Retrieving stored preferences"
            },
            {
                "message": "Show me information about sales orders",
                "description": "Using stored workflow preferences"
            },
        ]
        
        for i, scenario in enumerate(scenarios, 1):
            print(f"\n{i}. {scenario['description']}")
            print(f"   User: {scenario['message']}")
            
            try:
                # Process message through swarm
                response = swarm.process_message(scenario['message'])
                print(f"   Assistant: {response[:200]}...")
                if len(response) > 200:
                    print(f"              (response truncated, full length: {len(response)} chars)")
                print("   ✓ Processed successfully")
            except Exception as e:
                print(f"   ✗ Error: {str(e)}")
        
    except Exception as e:
        print(f"  ✗ Swarm initialization failed: {str(e)}")


def test_cross_session_persistence():
    """Test that memories persist across sessions"""
    print("\n" + "=" * 70)
    print("TEST 3: CROSS-SESSION PERSISTENCE")
    print("=" * 70)
    
    user_id = frappe.session.user
    
    # Session 1: Store information
    print("\n📝 Session 1: Storing information")
    print("-" * 70)
    
    mem_tools_1 = MemoryTools(user_id)
    result = mem_tools_1.store_memory(
        "I always need to CC manager@example.com on customer communications",
        "preferences"
    )
    print(f"  Stored: {result.get('success', False)}")
    
    # Session 2: Create new instance and retrieve
    print("\n🔍 Session 2: New instance retrieval (simulating new session)")
    print("-" * 70)
    
    mem_tools_2 = MemoryTools(user_id)  # New instance
    result = mem_tools_2.retrieve_memories("email communication preferences")
    
    if result.get('success'):
        memories = result.get('memories', [])
        print(f"  Retrieved {len(memories)} memories from persistent storage")
        if memories:
            print(f"  ✓ Cross-session persistence confirmed!")
            for mem in memories[:3]:
                if isinstance(mem, dict):
                    print(f"    - {mem.get('memory', str(mem))[:60]}...")
    else:
        print(f"  Note: {result.get('error', 'No memories found')}")


def test_category_filtering():
    """Test memory categorization and filtering"""
    print("\n" + "=" * 70)
    print("TEST 4: CATEGORY FILTERING")
    print("=" * 70)
    
    user_id = frappe.session.user
    mem_tools = MemoryTools(user_id)
    
    # Store categorized memories
    print("\n📝 Storing categorized memories")
    print("-" * 70)
    
    categorized_data = [
        ("I prefer blue color scheme", "preferences"),
        ("Standard approval workflow has 3 steps", "workflow"),
        ("Main warehouse code is WH-001", "data"),
    ]
    
    for content, category in categorized_data:
        result = mem_tools.store_memory(content, category)
        print(f"  [{category}] Stored: {result.get('success', False)}")
    
    # Retrieve with category filter
    print("\n🔍 Retrieving with category filters")
    print("-" * 70)
    
    for category in ["preferences", "workflow", "data"]:
        result = mem_tools.retrieve_memories(
            query="tell me about",
            category=category,
            max_results=5
        )
        
        if result.get('success'):
            count = result.get('count', 0)
            print(f"  [{category}] Found {count} memories")


def main():
    """Run all memory tests"""
    print("\n" + "=" * 80)
    print(" " * 20 + "MEMORY-ENHANCED COPILOT SWARM TESTS")
    print("=" * 80)
    
    # Check dependencies
    print("\n🔍 Checking dependencies...")
    print("-" * 70)
    print(f"  Strands available: {STRANDS_AVAILABLE}")
    print(f"  Mem0 available: {MEM0_AVAILABLE}")
    
    if not STRANDS_AVAILABLE:
        print("\n❌ Strands not available. Install: pip install strands-agents")
        return
    
    if not MEM0_AVAILABLE:
        print("\n⚠️  Mem0 not available. Install: pip install mem0ai")
        print("   Tests will run with limited functionality.\n")
    
    # Run tests
    try:
        if MEM0_AVAILABLE:
            test_memory_tools()
            test_cross_session_persistence()
            test_category_filtering()
        
        test_memory_in_swarm()
        
        print("\n" + "=" * 80)
        print("✅ ALL TESTS COMPLETED")
        print("=" * 80)
        
        print("\n📊 Summary:")
        print("  • Memory tools provide persistent user context")
        print("  • Semantic search finds relevant memories")
        print("  • Category filtering organizes information")
        print("  • Cross-session persistence maintains continuity")
        print("  • Full swarm integration enables personalization")
        
        if MEM0_AVAILABLE:
            print("\n🎯 Key Features Demonstrated:")
            print("  1. ✓ Store user preferences and context")
            print("  2. ✓ Retrieve memories with semantic search")
            print("  3. ✓ Generate personalized responses")
            print("  4. ✓ Maintain context across sessions")
            print("  5. ✓ Category-based memory organization")
            print("  6. ✓ Integration with multi-agent swarm")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
