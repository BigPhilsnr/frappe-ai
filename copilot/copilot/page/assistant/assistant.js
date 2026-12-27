frappe.pages['assistant'].on_page_load = function(wrapper) {
  var page = frappe.ui.make_app_page({
    parent: wrapper,
    title: 'Copilot Assistant',
    single_column: true
  });

  // Add page-assistant class to wrapper for scoped styling
  $(page.wrapper).addClass('page-assistant');

  // Get the container
  const container = $(page.wrapper).find('.layout-main-section')[0];

  // Hide page-head and remove padding/margins
  $(page.wrapper).find('.page-head').hide();
  $(page.wrapper).find('.page-body, .content, .page-content, .layout-main-section')
    .css({'padding': '0', 'margin': '0', 'height': '100vh', 'overflow': 'hidden'});

  // Attach simplified copilot chat
  if (window.attachCopilotChat) {
    console.log('Attaching Copilot chat to assistant page...');
    const chatInstance = window.attachCopilotChat(container);

    if (!chatInstance) {
      console.error('Failed to attach Copilot chat');
      container.innerHTML = `
        <div style="padding: 40px; text-align: center;">
          <h3>Error</h3>
          <p>Failed to initialize Copilot chat.</p>
        </div>
      `;
    }
  } else {
    console.error('window.attachCopilotChat not available');
    container.innerHTML = `
      <div style="padding: 40px; text-align: center;">
        <h3>Copilot not available</h3>
        <p>Please make sure copilot_embedded_simple.js is loaded.</p>
      </div>
    `;
  }
};
