/**
 * Vue.js AI Assistant Diagnostic Script
 * This script helps diagnose issues with the Vue.js integration
 */

// Enhanced diagnostic function
function runVueAIDiagnostics() {
    console.log('=== Vue.js AI Assistant Diagnostics ===');
    
    const results = {
        timestamp: new Date().toISOString(),
        tests: {}
    };
    
    // Test 1: Check if Vue build files are accessible
    console.log('1. Checking Vue build files...');
    const vueJsUrl = '/assets/copilot/vue_build/copilot_vue.iife.js';
    const vueCssUrl = '/assets/copilot/vue_build/copilot_vue.css';
    
    fetch(vueJsUrl)
        .then(response => {
            results.tests.vueJsFile = {
                status: response.status,
                ok: response.ok,
                size: response.headers.get('content-length')
            };
            console.log('✅ Vue JS file accessible:', response.status, response.ok);
        })
        .catch(error => {
            results.tests.vueJsFile = { error: error.message };
            console.log('❌ Vue JS file not accessible:', error.message);
        });
    
    fetch(vueCssUrl)
        .then(response => {
            results.tests.vueCssFile = {
                status: response.status,
                ok: response.ok,
                size: response.headers.get('content-length')
            };
            console.log('✅ Vue CSS file accessible:', response.status, response.ok);
        })
        .catch(error => {
            results.tests.vueCssFile = { error: error.message };
            console.log('❌ Vue CSS file not accessible:', error.message);
        });
    
    // Test 2: Check global namespace
    console.log('2. Checking global namespace...');
    results.tests.globalNamespace = {
        CopilotVue: !!window.CopilotVue,
        mountAIAssistant: !!(window.CopilotVue && window.CopilotVue.mountAIAssistant),
        type: typeof window.CopilotVue
    };
    
    if (window.CopilotVue) {
        console.log('✅ CopilotVue namespace available');
        console.log('   Available methods:', Object.keys(window.CopilotVue));
        
        if (window.CopilotVue.mountAIAssistant) {
            console.log('✅ mountAIAssistant function available');
        } else {
            console.log('❌ mountAIAssistant function not available');
        }
    } else {
        console.log('❌ CopilotVue namespace not available');
    }
    
    // Test 3: Check Frappe environment
    console.log('3. Checking Frappe environment...');
    results.tests.frappeEnvironment = {
        frappe: !!window.frappe,
        session: !!(window.frappe && window.frappe.session),
        user: window.frappe && window.frappe.session ? window.frappe.session.user : null,
        call: !!(window.frappe && window.frappe.call)
    };
    
    if (window.frappe) {
        console.log('✅ Frappe available');
        if (window.frappe.session) {
            console.log('✅ Frappe session available');
            console.log('   User:', window.frappe.session.user);
        } else {
            console.log('❌ Frappe session not available');
        }
    } else {
        console.log('❌ Frappe not available');
    }
    
    // Test 4: Check DOM readiness
    console.log('4. Checking DOM readiness...');
    results.tests.dom = {
        readyState: document.readyState,
        getElementById: !!document.getElementById,
        querySelector: !!document.querySelector,
        targetElement: !!document.getElementById('vue-ai-root')
    };
    
    console.log('   Document ready state:', document.readyState);
    if (document.getElementById('vue-ai-root')) {
        console.log('✅ Target mount element found');
    } else {
        console.log('❌ Target mount element not found');
    }
    
    // Test 5: Try to create a simple Vue component
    console.log('5. Testing Vue component creation...');
    if (window.CopilotVue && window.CopilotVue.mountAIAssistant) {
        try {
            // Create a temporary element
            const testEl = document.createElement('div');
            testEl.id = 'vue-test-temp';
            testEl.style.cssText = 'position: fixed; top: -9999px; left: -9999px;';
            document.body.appendChild(testEl);
            
            const result = window.CopilotVue.mountAIAssistant('#vue-test-temp', {
                title: 'Test Component',
                user: 'Test User'
            });
            
            results.tests.componentCreation = {
                success: true,
                result: !!result,
                error: null
            };
            
            console.log('✅ Vue component creation successful');
            
            // Clean up
            if (result && result.app) {
                result.app.unmount();
            }
            document.body.removeChild(testEl);
            
        } catch (error) {
            results.tests.componentCreation = {
                success: false,
                result: null,
                error: error.message
            };
            console.log('❌ Vue component creation failed:', error.message);
        }
    } else {
        results.tests.componentCreation = {
            success: false,
            result: null,
            error: 'CopilotVue.mountAIAssistant not available'
        };
        console.log('❌ Cannot test component creation - CopilotVue not available');
    }
    
    // Test 6: Check console errors
    console.log('6. Checking for JavaScript errors...');
    results.tests.errors = {
        message: 'Check browser console for any JavaScript errors'
    };
    
    // Summary
    console.log('\n=== Diagnostic Summary ===');
    const issues = [];
    
    if (!results.tests.globalNamespace.CopilotVue) {
        issues.push('CopilotVue namespace not available');
    }
    
    if (!results.tests.globalNamespace.mountAIAssistant) {
        issues.push('mountAIAssistant function not available');
    }
    
    if (!results.tests.frappeEnvironment.frappe) {
        issues.push('Frappe environment not available');
    }
    
    if (!results.tests.dom.targetElement) {
        issues.push('Target mount element not found');
    }
    
    if (results.tests.componentCreation && !results.tests.componentCreation.success) {
        issues.push('Vue component creation failed');
    }
    
    if (issues.length === 0) {
        console.log('🎉 All tests passed! Vue AI Assistant should be working correctly.');
    } else {
        console.log('⚠️ Issues found:');
        issues.forEach(issue => console.log(`   - ${issue}`));
        
        console.log('\n📋 Recommended actions:');
        if (!results.tests.globalNamespace.CopilotVue) {
            console.log('   - Check if Vue build files are properly loaded');
            console.log('   - Verify hooks.py includes the Vue assets');
            console.log('   - Check for JavaScript errors preventing Vue load');
        }
        if (!results.tests.frappeEnvironment.frappe) {
            console.log('   - Ensure this script runs in Frappe context');
        }
        if (!results.tests.dom.targetElement) {
            console.log('   - Ensure AI page is properly loaded before running diagnostics');
        }
    }
    
    // Store results globally for inspection
    window.vueAIDiagnosticResults = results;
    console.log('\nDiagnostic results stored in window.vueAIDiagnosticResults');
    
    return results;
}

// Auto-run diagnostics when script loads
if (typeof window !== 'undefined') {
    // Wait a bit for other scripts to load
    setTimeout(() => {
        if (window.location.pathname.includes('/ai')) {
            console.log('AI page detected, running Vue diagnostics...');
            runVueAIDiagnostics();
        }
    }, 2000);
    
    // Make available globally
    window.runVueAIDiagnostics = runVueAIDiagnostics;
}

console.log('Vue AI Assistant diagnostic script loaded. Run window.runVueAIDiagnostics() to test.');
