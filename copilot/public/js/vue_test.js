/**
 * Test script to verify Vue.js AI Assistant implementation
 */

// Test the global CopilotVue namespace
console.log("Testing Vue AI Assistant integration...");

// Function to test if Vue is loaded properly
function testVueIntegration() {
    if (typeof window.CopilotVue !== 'undefined') {
        console.log("✅ CopilotVue namespace is available");
        
        if (typeof window.CopilotVue.mountAIAssistant === 'function') {
            console.log("✅ mountAIAssistant function is available");
            return true;
        } else {
            console.log("❌ mountAIAssistant function is not available");
            return false;
        }
    } else {
        console.log("❌ CopilotVue namespace is not available");
        return false;
    }
}

// Test mounting the AI Assistant
function testMountAIAssistant() {
    // Create a test container
    const testContainer = document.createElement('div');
    testContainer.id = 'test-vue-container';
    testContainer.style.cssText = 'position: fixed; top: -9999px; left: -9999px;';
    document.body.appendChild(testContainer);
    
    try {
        const result = window.CopilotVue.mountAIAssistant('#test-vue-container', {
            title: 'Test AI Assistant',
            user: 'Test User'
        });
        
        if (result && result.app && result.vm) {
            console.log("✅ AI Assistant mounted successfully");
            // Clean up
            result.app.unmount();
            document.body.removeChild(testContainer);
            return true;
        } else {
            console.log("❌ AI Assistant mounting failed");
            document.body.removeChild(testContainer);
            return false;
        }
    } catch (error) {
        console.log("❌ Error mounting AI Assistant:", error);
        document.body.removeChild(testContainer);
        return false;
    }
}

// Main test function
function runVueTests() {
    console.log("=== Vue.js AI Assistant Integration Tests ===");
    
    const namespaceTest = testVueIntegration();
    
    if (namespaceTest) {
        const mountTest = testMountAIAssistant();
        
        if (mountTest) {
            console.log("🎉 All tests passed! Vue AI Assistant is ready to use.");
        } else {
            console.log("⚠️ Vue namespace is available but mounting failed.");
        }
    } else {
        console.log("⚠️ Vue integration is not working. Check if assets are loaded properly.");
    }
}

// Run tests when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', runVueTests);
} else {
    runVueTests();
}

// Also expose for manual testing
window.testVueAIAssistant = runVueTests;
