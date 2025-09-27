// Provide namespace for AI App like your examples
frappe.provide("frappe.AIApp");

frappe.AIApp.Chart = class {
    constructor({ parent }) {
        this.$parent = $(parent);
        this.page = parent.page;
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
        
        // Create container for Vue app
        this.$page_container = $('<div class="ai-assistant-container">').appendTo(
            this.$body
        );

        // Initialize the AI App using the frappe namespace pattern
        this.ai_app_instance = new frappe.AIApp.aiapp({ 
            parent: this.$page_container 
        });
        
        // Setup header if needed
        if (this.ai_app_instance.setup_header) {
            this.ai_app_instance.setup_header();
        }
    }
};

frappe.pages['ai'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'AI Assistant',
        single_column: true
    });

    // Initialize using the class pattern like other Vue integrations
    page.$ai_chart = new frappe.AIApp.Chart({ parent: page });
}