#!/usr/bin/env python3

def run_test():
    import frappe
    import json
    
    # Import the function
    from copilot.api.chat import execute_function
    
    print("=== Testing create_document fix ===")
    
    # Test with 'document' key (as OpenAI sends it)
    print("\n1. Testing with 'document' key (OpenAI style):")
    function_args = {
        "doctype": "Customer",
        "document": {
            "customer_name": "Test Customer OpenAI",
            "customer_type": "Individual"
        }
    }
    
    print("Function args:")
    print(json.dumps(function_args, indent=2))
    
    try:
        result = execute_function("create_document", function_args)
        print("\nResult:")
        print(json.dumps(result, indent=2, default=str))
        
        if result.get("success"):
            print("\n✅ SUCCESS: Document creation worked!")
        else:
            print(f"\n❌ FAILED: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ EXCEPTION: {str(e)}")
        import traceback
        traceback.print_exc()

run_test()
