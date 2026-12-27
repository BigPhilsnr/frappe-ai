// AIAssistant is exposed globally by copilot_vue.iife.js (loaded before this file)
const AIAssistant = (typeof window.CopilotVue !== 'undefined' && window.CopilotVue.AIAssistant) || {
  template: '<div class="ai-assistant-fallback">AI Assistant component not available</div>'
};

// Vue configuration — only if Vue 2 is available on this page
if (typeof Vue !== 'undefined' && Vue.config) {
  Vue.config.silent = true;
  Vue.config.devtools = true;

  Vue.filter("formatTime", function (timestamp) {
      return new Date(timestamp).toLocaleTimeString();
  });

  Vue.filter("formatDate", function (value) {
      if (!value) return '';
      var year = value.substring(0, 4);
      var month = value.substring(5, 7);
      var day = value.substring(8, 10);
      return day + "-" + month + "-" + year;
  });
}

frappe.provide('frappe.AIApp');

frappe.AIApp.aiapp = class {
    constructor({ parent }) {
        this.$parent = $(parent);
        this.page = parent.page || parent;
        this.make_body();
    }

    make_body() {
        // Hide default Frappe UI elements to give more space for Vue
        $('.sticky-top').addClass("hidden");
        this.$body = this.$parent.find(".layout-main-section");
        this.$parent.find(".page-head").addClass("hidden");
        this.$parent.find(".page-body").removeClass("container");
        this.$parent.find(".content").removeClass("page-container");
        this.$parent.find(".page-content").removeClass("page-content");
        this.$parent
            .find("layout-main-section-wrapper")
            .addClass("no-bottom-margin");
        
        // Create container for Vue app exactly like your examples
        this.$page_container = $('<div class="ai-assistant-container">').appendTo(
            this.$body
        );

        // Get user information
        const user = (frappe.session && frappe.session.user) || 'Guest';
        const userFullName = (frappe.session && frappe.session.user_fullname) || user;

        // Create Vue instance directly like your examples
        try {
            console.log('Creating Vue AI Assistant instance...');
            
            const myInstance = new Vue({
                el: ".ai-assistant-container",
                data() {
                    return {
                        user: userFullName,
                        title: 'AI Assistant 🤖'
                    }
                },
                render: (h) => h(AIAssistant, {
                    props: {
                        user: userFullName,
                        title: 'AI Assistant 🤖'
                    }
                })
            });
            
            this.vue_instance = myInstance;
            console.log('Vue AI Assistant instance created successfully');
            
        } catch (error) {
            console.error('Error creating Vue AI Assistant:', error);
            this.show_error(error, userFullName);
        }
    }

    show_loading(userFullName) {
        this.$page_container.html(`
            <div style="padding: 2rem; text-align: center; max-width: 800px; margin: 0 auto;">
                <h2>🤖 AI Assistant</h2>
                <div style="background: #d1ecf1; border: 1px solid #bee5eb; border-radius: 8px; padding: 1.5rem; margin: 1rem 0;">
                    <div style="display: flex; align-items: center; justify-content: center; gap: 1rem;">
                        <div style="width: 20px; height: 20px; border: 2px solid #17a2b8; border-top: 2px solid transparent; border-radius: 50%; animation: spin 1s linear infinite;"></div>
                        <p style="margin: 0; color: #0c5460;">Loading AI Assistant for ${userFullName}...</p>
                    </div>
                </div>
                <style>
                    @keyframes spin {
                        0% { transform: rotate(0deg); }
                        100% { transform: rotate(360deg); }
                    }
                </style>
            </div>
        `);
    }

    show_error(error, userFullName) {
        this.$page_container.html(`
            <div style="padding: 2rem; text-align: center; max-width: 800px; margin: 0 auto;">
                <h2>🤖 AI Assistant</h2>
                <div style="background: #f8d7da; border: 1px solid #f5c6cb; border-radius: 8px; padding: 1.5rem; margin: 1rem 0;">
                    <h4 style="color: #721c24; margin: 0 0 1rem 0;">Vue Component Error</h4>
                    <p><strong>Error:</strong> ${error.message}</p>
                    <p style="color: #721c24; margin-top: 1rem;">Failed to load the AI Assistant component.</p>
                </div>
                <div style="background: #e8f4f8; border: 1px solid #bee5eb; border-radius: 8px; padding: 1.5rem; margin: 1rem 0;">
                    <h4 style="color: #0c5460; margin: 0 0 1rem 0;">Debug Information</h4>
                    <p><strong>User:</strong> ${userFullName}</p>
                    <p><strong>Import Error:</strong> Failed to import Vue component</p>
                </div>
                <button onclick="location.reload()" style="background: #007bff; color: white; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer;">Reload Page</button>
            </div>
        `);
    }

    setup_header() {
        // Optional: Add any header customizations here
        console.log('AI App header setup complete');
    }

    // Cleanup method
    destroy() {
        if (this.vue_instance && this.vue_instance.unmount) {
            this.vue_instance.unmount();
        }
        if (this.$el) {
            this.$el.remove();
        }
    }
};
