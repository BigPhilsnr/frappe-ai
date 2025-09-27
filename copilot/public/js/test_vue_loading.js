// Test script to verify Vue component loading
console.log('=== Vue Loading Test ===');

// Check if Vue is available
if (typeof window.CopilotVue !== 'undefined') {
    console.log('✅ CopilotVue is available globally');
    console.log('CopilotVue object:', window.CopilotVue);
    
    if (typeof window.CopilotVue.mountAIAssistant === 'function') {
        console.log('✅ mountAIAssistant function is available');
        
        // Test mounting the component
        try {
            const testContainer = document.createElement('div');
            testContainer.id = 'test-ai-container';
            document.body.appendChild(testContainer);
            
            const result = window.CopilotVue.mountAIAssistant('#test-ai-container');
            console.log('✅ Component mounted successfully:', result);
            
            // Clean up
            testContainer.remove();
        } catch (error) {
            console.error('❌ Error mounting component:', error);
        }
    } else {
        console.error('❌ mountAIAssistant function not found');
    }
} else {
    console.error('❌ CopilotVue not available globally');
}

// Check for process variable errors
if (typeof process === 'undefined') {
    console.log('✅ No global process variable (good for browser)');
} else {
    console.log('⚠️ Global process variable exists:', process);
}

console.log('=== Test Complete ===');
