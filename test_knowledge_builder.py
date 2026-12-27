#!/usr/bin/env python3
"""
Test script for Database Knowledge Builder

This script:
1. Builds the complete database schema knowledge base
2. Tests semantic queries
3. Demonstrates the capabilities
"""

import sys
sys.path.insert(0, '/home/frappe/frappe-bench/apps/copilot')

from copilot.api.tools.database_knowledge_builder import DatabaseKnowledgeBuilder

print("=" * 80)
print("DATABASE KNOWLEDGE BUILDER TEST")
print("=" * 80)
print()

# Initialize builder
print("1. Initializing DatabaseKnowledgeBuilder...")
builder = DatabaseKnowledgeBuilder(namespace="database_schema")
print("   ✓ Builder initialized")
print()

# Build knowledge base
print("2. Building complete schema knowledge base...")
print("   (This may take 2-5 minutes depending on database size)")
print()

stats = builder.build_complete_knowledge_base()

print("   ✓ Knowledge base built successfully!")
print()
print("   Statistics:")
print(f"   - Tables processed: {stats['tables_processed']}")
print(f"   - Tables failed: {stats['tables_failed']}")
print(f"   - DocTypes processed: {stats['doctypes_processed']}")
print(f"   - DocTypes failed: {stats['doctypes_failed']}")
print(f"   - Total entries stored: {stats['total_stored']}")
print(f"   - Start time: {stats['start_time']}")
print(f"   - End time: {stats['end_time']}")
print()

# Test queries
print("=" * 80)
print("TESTING SEMANTIC QUERIES")
print("=" * 80)
print()

test_queries = [
    "What tables are related to sales orders?",
    "Show me all fields in the Item DocType",
    "Which DocTypes link to Customer?",
    "What columns does the tabItem table have?",
    "Tell me about Purchase Order DocType relationships",
    "Which tables have foreign keys to tabCompany?"
]

for i, query in enumerate(test_queries, 1):
    print(f"Query {i}: {query}")
    results = builder.query_knowledge(query, max_results=3)
    
    if results.get("memories"):
        print(f"   Found {results['total']} relevant results:")
        for j, memory in enumerate(results["memories"][:2], 1):
            print(f"\n   Result {j} (similarity: {memory['similarity_score']:.3f}):")
            metadata = memory.get("metadata", {})
            print(f"   Type: {metadata.get('type', 'unknown')}")
            if metadata.get('type') == 'table':
                print(f"   Table: {metadata.get('table_name', 'unknown')}")
            elif metadata.get('type') == 'doctype':
                print(f"   DocType: {metadata.get('doctype', 'unknown')}")
                print(f"   Module: {metadata.get('module', 'unknown')}")
            
            # Show first 200 characters of content
            content = memory.get("content", "")
            print(f"   Content preview: {content[:200]}...")
    else:
        print("   No results found")
    
    print()

print("=" * 80)
print("TEST COMPLETE")
print("=" * 80)
print()
print("The database schema knowledge base is now ready for use by the planning agent!")
print("The agent can now intelligently understand all tables, columns, DocTypes,")
print("fields, and relationships to build systems more effectively.")
