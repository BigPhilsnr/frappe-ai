// Process polyfill - Must be loaded BEFORE Vue component
// This prevents "process is not defined" errors in browser environment

(function() {
    'use strict';
    
    // Define process polyfill if not already defined
    if (typeof window !== 'undefined' && typeof window.process === 'undefined') {
        console.log('Setting up process polyfill for browser compatibility...');
        
        window.process = {
            env: { 
                NODE_ENV: 'production' 
            },
            platform: 'browser',
            version: 'browser',
            versions: {},
            browser: true,
            nextTick: function(callback) {
                setTimeout(callback, 0);
            }
        };
        
        // Also set on global if it exists
        if (typeof global !== 'undefined') {
            global.process = window.process;
        }
        
        console.log('Process polyfill setup complete');
    }
    
    // Ensure global is defined
    if (typeof window !== 'undefined' && typeof window.global === 'undefined') {
        window.global = window;
    }
})();
