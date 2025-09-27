// Enhanced Copilot Chat - Modern AI Assistant Implementation
(function() {
  'use strict';
  
  console.log('Enhanced Copilot Chat initialized');

  let copilotModal = null;
  let chatInstance = null;

  // Enhanced Chat class with modern AI assistant features
  class EnhancedCopilotChat {
    constructor(container, options = {}) {
      console.log('EnhancedCopilotChat constructor called with container:', container);
      
      if (!container) {
        throw new Error('Container is required for EnhancedCopilotChat');
      }
      
      this.container = container;
      this.options = {
        theme: 'light',
        autoSave: true,
        typingSpeed: 50,
        maxHistory: 100,
        features: {
          voiceInput: true,
          codeHighlight: true,
          fileUpload: true,
          contextAware: true,
          smartSuggestions: true
        },
        ...options
      };
      
      this.messages = [];
      this.isLoading = false;
      this.currentSession = null;
      this.chatSessions = new Map();
      this.sessionCounter = 0;
      this.typingIndicator = null;
      this.currentContext = new Set();
      this.voiceRecognition = null;
      this.speechSynthesis = null;
      
      // AI Features
      this.smartSuggestions = [];
      this.contextHistory = [];
      this.userPreferences = this.loadUserPreferences();
      this.analytics = {
        messagesCount: 0,
        sessionsCount: 0,
        averageResponseTime: 0,
        favoriteCommands: new Map()
      };
      
      try {
        this.init();
      } catch (error) {
        console.error('Error in EnhancedCopilotChat initialization:', error);
        this.renderErrorState(error);
        throw error;
      }
    }

    init() {
      console.log('Initializing Enhanced Copilot Chat...');
      try {
        this.setupEventListeners();
        this.initializeFeatures();
        this.render();
        this.loadChatHistory();
        this.setupKeyboardShortcuts();
        this.initializeAnalytics();
        console.log('Enhanced Copilot Chat initialized successfully');
      } catch (error) {
        console.error('Error during Enhanced Copilot Chat initialization:', error);
        this.renderErrorState(error);
        throw error;
      }
    }

    initializeFeatures() {
      // Initialize Voice Recognition
      if (this.options.features.voiceInput && 'webkitSpeechRecognition' in window) {
        this.initVoiceRecognition();
      }
      
      // Initialize Speech Synthesis
      if ('speechSynthesis' in window) {
        this.initSpeechSynthesis();
      }
      
      // Initialize Smart Suggestions
      if (this.options.features.smartSuggestions) {
        this.loadSmartSuggestions();
      }
      
      // Initialize Context Awareness
      if (this.options.features.contextAware) {
        this.initContextAwareness();
      }
    }

    render() {
      console.log('Rendering Enhanced Chat UI to container:', this.container);
      this.container.innerHTML = `
        <div class="copilot-enhanced-container" id="copilot-enhanced-container">
          <!-- Enhanced Header -->
          <div class="copilot-enhanced-header">
            <div class="copilot-header-brand">
              <div class="copilot-brand-icon">
                <i class="fa fa-robot"></i>
              </div>
              <span>AI Assistant</span>
            </div>
            
            <div class="copilot-header-status">
              <div class="copilot-status-dot"></div>
              <span id="copilot-status-text">Online</span>
            </div>
            
            <div class="copilot-header-actions">
              <button class="copilot-header-btn" id="copilot-voice-btn" title="Voice Input">
                <i class="fa fa-microphone"></i>
              </button>
              <button class="copilot-header-btn" id="copilot-context-btn" title="Context Panel">
                <i class="fa fa-layers"></i>
              </button>
              <button class="copilot-header-btn" id="copilot-settings-btn" title="Settings">
                <i class="fa fa-cog"></i>
              </button>
              <button class="copilot-header-btn" id="copilot-sessions-btn" title="Chat Sessions">
                <i class="fa fa-history"></i>
              </button>
            </div>
          </div>
          
          <!-- Enhanced Chat Area -->
          <div class="copilot-enhanced-chat">
            <div class="copilot-enhanced-messages" id="copilot-enhanced-messages">
              ${this.renderEmptyState()}
            </div>
            
            <!-- Enhanced Input Area -->
            <div class="copilot-enhanced-input">
              <div class="copilot-input-container-enhanced">
                <div class="copilot-input-toolbar">
                  <button class="copilot-toolbar-btn" id="copilot-code-btn" title="Code Mode">
                    <i class="fa fa-code"></i>
                    <span>Code</span>
                  </button>
                  <button class="copilot-toolbar-btn" id="copilot-file-btn" title="Attach File">
                    <i class="fa fa-paperclip"></i>
                    <span>File</span>
                  </button>
                  <button class="copilot-toolbar-btn" id="copilot-table-btn" title="Insert Table">
                    <i class="fa fa-table"></i>
                    <span>Table</span>
                  </button>
                  <button class="copilot-toolbar-btn" id="copilot-emoji-btn" title="Emoji">
                    <i class="fa fa-smile-o"></i>
                    <span>Emoji</span>
                  </button>
                </div>
                
                <textarea 
                  class="copilot-input-field-enhanced" 
                  id="copilot-input-field" 
                  placeholder="Ask me anything... (Press / for commands, Ctrl+Enter to send)"
                  rows="1"
                ></textarea>
                
                <div class="copilot-input-actions">
                  <button class="copilot-send-btn-enhanced" id="copilot-send-btn" title="Send Message">
                    <i class="fa fa-paper-plane"></i>
                  </button>
                </div>
              </div>
              
              <!-- Quick Suggestions -->
              <div class="copilot-quick-actions" id="copilot-quick-actions" style="display: none;">
                <!-- Dynamic quick actions will be inserted here -->
              </div>
            </div>
          </div>
          
          <!-- Context Side Panel -->
          <div class="copilot-side-panel" id="copilot-context-panel">
            <div class="copilot-panel-header">
              <div class="copilot-panel-title">
                <i class="fa fa-layers"></i>
                Context & Tools
              </div>
              <button class="copilot-panel-close" id="copilot-context-close">
                <i class="fa fa-times"></i>
              </button>
            </div>
            <div class="copilot-panel-content" id="copilot-context-content">
              ${this.renderContextPanel()}
            </div>
          </div>
          
          <!-- Sessions Side Panel -->
          <div class="copilot-side-panel" id="copilot-sessions-panel">
            <div class="copilot-panel-header">
              <div class="copilot-panel-title">
                <i class="fa fa-history"></i>
                Chat Sessions
              </div>
              <button class="copilot-panel-close" id="copilot-sessions-close">
                <i class="fa fa-times"></i>
              </button>
            </div>
            <div class="copilot-panel-content" id="copilot-sessions-content">
              ${this.renderSessionsPanel()}
            </div>
          </div>
          
          <!-- Settings Side Panel -->
          <div class="copilot-side-panel" id="copilot-settings-panel">
            <div class="copilot-panel-header">
              <div class="copilot-panel-title">
                <i class="fa fa-cog"></i>
                Settings & Preferences
              </div>
              <button class="copilot-panel-close" id="copilot-settings-close">
                <i class="fa fa-times"></i>
              </button>
            </div>
            <div class="copilot-panel-content" id="copilot-settings-content">
              ${this.renderSettingsPanel()}
            </div>
          </div>
        </div>
      `;
      
      this.attachEventListeners();
      this.setupAutoResize();
      this.updateSmartSuggestions();
    }

    renderEmptyState() {
      return `
        <div class="copilot-empty-state-enhanced">
          <div class="copilot-empty-icon-enhanced">
            <i class="fa fa-robot"></i>
          </div>
          <h2 class="copilot-empty-title-enhanced">AI Assistant Ready</h2>
          <p class="copilot-empty-subtitle-enhanced">
            I'm your intelligent assistant, ready to help with coding, analysis, documentation, and more. 
            Start a conversation or try one of the suggestions below.
          </p>
          
          <div class="copilot-suggestions-enhanced">
            <div class="copilot-suggestion-enhanced" data-suggestion="Analyze my database schema">
              <div class="copilot-suggestion-icon">
                <i class="fa fa-database"></i>
              </div>
              <div class="copilot-suggestion-title">Database Analysis</div>
              <div class="copilot-suggestion-desc">Analyze your database structure and relationships</div>
            </div>
            
            <div class="copilot-suggestion-enhanced" data-suggestion="Help me write Python code">
              <div class="copilot-suggestion-icon">
                <i class="fa fa-code"></i>
              </div>
              <div class="copilot-suggestion-title">Code Assistant</div>
              <div class="copilot-suggestion-desc">Get help with coding, debugging, and best practices</div>
            </div>
            
            <div class="copilot-suggestion-enhanced" data-suggestion="Create a new DocType for my app">
              <div class="copilot-suggestion-icon">
                <i class="fa fa-plus-circle"></i>
              </div>
              <div class="copilot-suggestion-title">DocType Creation</div>
              <div class="copilot-suggestion-desc">Create and configure new DocTypes with fields</div>
            </div>
            
            <div class="copilot-suggestion-enhanced" data-suggestion="Show me system performance">
              <div class="copilot-suggestion-icon">
                <i class="fa fa-chart-line"></i>
              </div>
              <div class="copilot-suggestion-title">System Monitoring</div>
              <div class="copilot-suggestion-desc">Monitor system performance and health metrics</div>
            </div>
          </div>
        </div>
      `;
    }

    renderContextPanel() {
      return `
        <div class="copilot-context-tabs">
          <button class="copilot-tab-btn active" data-tab="workspace">Workspace</button>
          <button class="copilot-tab-btn" data-tab="files">Files</button>
          <button class="copilot-tab-btn" data-tab="database">Database</button>
          <button class="copilot-tab-btn" data-tab="tools">Tools</button>
        </div>
        
        <div class="copilot-tab-content active" id="workspace-tab">
          <h5>Workspace Overview</h5>
          <div class="copilot-workspace-stats">
            <div class="stat-item">
              <div class="stat-value" id="doctype-count">-</div>
              <div>DocTypes</div>
            </div>
            <div class="stat-item">
              <div class="stat-value" id="table-count">-</div>
              <div>Tables</div>
            </div>
            <div class="stat-item">
              <div class="stat-value" id="app-count">-</div>
              <div>Apps</div>
            </div>
          </div>
          
          <div class="copilot-workspace-section">
            <h6>Recent Activity</h6>
            <div id="recent-activity">
              <p class="text-muted">Loading recent activity...</p>
            </div>
          </div>
        </div>
        
        <div class="copilot-tab-content" id="files-tab">
          <h5>File Explorer</h5>
          <div class="copilot-file-input">
            <input type="text" placeholder="Search files..." id="file-search">
            <button class="copilot-btn-primary" id="browse-files">
              <i class="fa fa-folder"></i> Browse
            </button>
          </div>
          <div class="copilot-file-list" id="file-list">
            <p class="text-muted">No files loaded</p>
          </div>
        </div>
        
        <div class="copilot-tab-content" id="database-tab">
          <h5>Database Explorer</h5>
          <div class="copilot-database-actions">
            <button class="copilot-btn-primary" id="load-tables">
              <i class="fa fa-refresh"></i> Load Tables
            </button>
            <button class="copilot-btn-secondary" id="db-stats">
              <i class="fa fa-chart-bar"></i> Statistics
            </button>
          </div>
          <div class="copilot-table-list" id="table-list">
            <p class="text-muted">Click "Load Tables" to explore database</p>
          </div>
        </div>
        
        <div class="copilot-tab-content" id="tools-tab">
          <h5>AI Tools</h5>
          <div class="copilot-tools-grid">
            <button class="copilot-tool-card" data-tool="code-generator">
              <i class="fa fa-code"></i>
              <span>Code Generator</span>
            </button>
            <button class="copilot-tool-card" data-tool="sql-builder">
              <i class="fa fa-database"></i>
              <span>SQL Builder</span>
            </button>
            <button class="copilot-tool-card" data-tool="api-tester">
              <i class="fa fa-plug"></i>
              <span>API Tester</span>
            </button>
            <button class="copilot-tool-card" data-tool="documentation">
              <i class="fa fa-book"></i>
              <span>Documentation</span>
            </button>
          </div>
        </div>
      `;
    }

    renderSessionsPanel() {
      return `
        <div class="copilot-sessions-actions">
          <button class="copilot-btn-primary" id="new-session">
            <i class="fa fa-plus"></i> New Chat
          </button>
          <button class="copilot-btn-secondary" id="export-sessions">
            <i class="fa fa-download"></i> Export
          </button>
          <button class="copilot-btn-secondary" id="import-sessions">
            <i class="fa fa-upload"></i> Import
          </button>
        </div>
        
        <div class="copilot-sessions-filter">
          <input type="text" placeholder="Search sessions..." id="session-search">
        </div>
        
        <div class="copilot-sessions-list" id="sessions-list">
          <!-- Sessions will be dynamically loaded here -->
        </div>
      `;
    }

    renderSettingsPanel() {
      return `
        <div class="copilot-settings-sections">
          <div class="copilot-setting-section">
            <h5>Appearance</h5>
            <div class="copilot-setting-item">
              <label>Theme</label>
              <select id="theme-select">
                <option value="light">Light</option>
                <option value="dark">Dark</option>
                <option value="auto">Auto</option>
              </select>
            </div>
            <div class="copilot-setting-item">
              <label>Font Size</label>
              <input type="range" id="font-size" min="12" max="18" value="14">
              <span id="font-size-value">14px</span>
            </div>
          </div>
          
          <div class="copilot-setting-section">
            <h5>AI Behavior</h5>
            <div class="copilot-setting-item">
              <label>Response Style</label>
              <select id="response-style">
                <option value="detailed">Detailed</option>
                <option value="concise">Concise</option>
                <option value="technical">Technical</option>
              </select>
            </div>
            <div class="copilot-setting-item">
              <label>Auto-suggest</label>
              <input type="checkbox" id="auto-suggest" checked>
            </div>
            <div class="copilot-setting-item">
              <label>Voice Output</label>
              <input type="checkbox" id="voice-output">
            </div>
          </div>
          
          <div class="copilot-setting-section">
            <h5>Privacy & Data</h5>
            <div class="copilot-setting-item">
              <label>Save Conversations</label>
              <input type="checkbox" id="save-conversations" checked>
            </div>
            <div class="copilot-setting-item">
              <label>Analytics</label>
              <input type="checkbox" id="analytics-enabled" checked>
            </div>
          </div>
          
          <div class="copilot-setting-section">
            <h5>Advanced</h5>
            <div class="copilot-setting-item">
              <label>API Provider</label>
              <select id="api-provider">
                <option value="openai">OpenAI</option>
                <option value="claude">Claude AI</option>
              </select>
            </div>
            <div class="copilot-setting-item">
              <label>Debug Mode</label>
              <input type="checkbox" id="debug-mode">
            </div>
          </div>
        </div>
        
        <div class="copilot-settings-actions">
          <button class="copilot-btn-primary" id="save-settings">
            <i class="fa fa-save"></i> Save Settings
          </button>
          <button class="copilot-btn-secondary" id="reset-settings">
            <i class="fa fa-undo"></i> Reset to Default
          </button>
        </div>
      `;
    }

    attachEventListeners() {
      // Enhanced input handling
      const inputField = document.getElementById('copilot-input-field');
      const sendBtn = document.getElementById('copilot-send-btn');
      
      if (inputField) {
        inputField.addEventListener('input', this.handleInputChange.bind(this));
        inputField.addEventListener('keydown', this.handleKeyDown.bind(this));
        inputField.addEventListener('paste', this.handlePaste.bind(this));
      }
      
      if (sendBtn) {
        sendBtn.addEventListener('click', this.handleSendMessage.bind(this));
      }
      
      // Header buttons
      this.setupHeaderButtons();
      
      // Panel management
      this.setupPanelManagement();
      
      // Toolbar buttons
      this.setupToolbarButtons();
      
      // Suggestion handling
      this.setupSuggestionHandling();
      
      // Context tabs
      this.setupContextTabs();
    }

    setupHeaderButtons() {
      // Voice button
      const voiceBtn = document.getElementById('copilot-voice-btn');
      if (voiceBtn) {
        voiceBtn.addEventListener('click', this.toggleVoiceInput.bind(this));
      }
      
      // Context button
      const contextBtn = document.getElementById('copilot-context-btn');
      if (contextBtn) {
        contextBtn.addEventListener('click', () => this.togglePanel('context'));
      }
      
      // Settings button
      const settingsBtn = document.getElementById('copilot-settings-btn');
      if (settingsBtn) {
        settingsBtn.addEventListener('click', () => this.togglePanel('settings'));
      }
      
      // Sessions button
      const sessionsBtn = document.getElementById('copilot-sessions-btn');
      if (sessionsBtn) {
        sessionsBtn.addEventListener('click', () => this.togglePanel('sessions'));
      }
    }

    setupPanelManagement() {
      // Panel close buttons
      document.querySelectorAll('.copilot-panel-close').forEach(btn => {
        btn.addEventListener('click', (e) => {
          const panel = e.target.closest('.copilot-side-panel');
          if (panel) {
            panel.classList.remove('open');
          }
        });
      });
    }

    setupToolbarButtons() {
      // Code mode button
      const codeBtn = document.getElementById('copilot-code-btn');
      if (codeBtn) {
        codeBtn.addEventListener('click', this.toggleCodeMode.bind(this));
      }
      
      // File attachment button
      const fileBtn = document.getElementById('copilot-file-btn');
      if (fileBtn) {
        fileBtn.addEventListener('click', this.handleFileAttachment.bind(this));
      }
    }

    setupSuggestionHandling() {
      // Handle suggestion clicks
      document.addEventListener('click', (e) => {
        const suggestion = e.target.closest('.copilot-suggestion-enhanced');
        if (suggestion) {
          const text = suggestion.getAttribute('data-suggestion');
          if (text) {
            this.insertMessage(text);
          }
        }
      });
    }

    setupContextTabs() {
      document.addEventListener('click', (e) => {
        if (e.target.matches('.copilot-tab-btn')) {
          const tabName = e.target.getAttribute('data-tab');
          this.switchContextTab(tabName);
        }
      });
    }

    setupKeyboardShortcuts() {
      document.addEventListener('keydown', (e) => {
        // Ctrl/Cmd + Enter to send
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
          e.preventDefault();
          this.handleSendMessage();
        }
        
        // Escape to close panels
        if (e.key === 'Escape') {
          this.closeAllPanels();
        }
        
        // Ctrl/Cmd + K for quick commands
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
          e.preventDefault();
          this.showCommandPalette();
        }
      });
    }

    handleInputChange(e) {
      const input = e.target;
      const value = input.value;
      
      // Auto-resize textarea
      this.autoResizeTextarea(input);
      
      // Show/hide quick actions based on input
      this.updateQuickActions(value);
      
      // Smart suggestions
      if (this.options.features.smartSuggestions) {
        this.updateSmartSuggestions(value);
      }
      
      // Command detection
      if (value.startsWith('/')) {
        this.showCommandSuggestions(value);
      }
    }

    handleKeyDown(e) {
      // Handle special key combinations
      if (e.key === 'Tab' && !e.shiftKey) {
        // Tab completion for commands
        e.preventDefault();
        this.handleTabCompletion();
      }
    }

    handlePaste(e) {
      // Handle file paste
      const items = e.clipboardData.items;
      for (let item of items) {
        if (item.type.indexOf('image') !== -1) {
          const file = item.getAsFile();
          this.handleImagePaste(file);
        }
      }
    }

    async handleSendMessage() {
      const inputField = document.getElementById('copilot-input-field');
      const message = inputField.value.trim();
      
      if (!message || this.isLoading) {
        return;
      }
      
      // Clear input
      inputField.value = '';
      this.autoResizeTextarea(inputField);
      
      // Add user message
      this.addMessage('user', message);
      
      // Show loading
      this.showLoadingMessage();
      
      try {
        // Track analytics
        this.analytics.messagesCount++;
        const startTime = Date.now();
        
        // Call API
        const response = await this.callCopilotAPI(message);
        
        // Track response time
        const responseTime = Date.now() - startTime;
        this.updateAnalytics('responseTime', responseTime);
        
        // Hide loading and show response
        this.hideLoadingMessage();
        this.addMessage('assistant', response.response);
        
        // Handle execution logs if available
        if (response.execution_logs && response.execution_logs.length > 0) {
          this.showExecutionLogs(response.execution_logs);
        }
        
        // Update context
        this.updateContext(message, response.response);
        
        // Save session
        if (this.options.autoSave) {
          this.saveCurrentSession();
        }
        
      } catch (error) {
        console.error('Error sending message:', error);
        this.hideLoadingMessage();
        this.showErrorMessage(error.message || 'Failed to send message');
      }
    }

    async callCopilotAPI(message) {
      const sessionName = this.currentSession || await this.createNewSession();
      
      const response = await fetch('/api/method/copilot.api.chat.send_message', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Frappe-CSRF-Token': frappe.csrf_token
        },
        body: JSON.stringify({
          session_name: sessionName,
          message: message
        })
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const data = await response.json();
      
      if (!data.message.success) {
        throw new Error(data.message.error || 'API request failed');
      }
      
      return data.message;
    }

    addMessage(role, content, options = {}) {
      const messagesContainer = document.getElementById('copilot-enhanced-messages');
      
      // Remove empty state if present
      const emptyState = messagesContainer.querySelector('.copilot-empty-state-enhanced');
      if (emptyState) {
        emptyState.remove();
      }
      
      const messageId = 'msg_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
      const timestamp = new Date().toISOString();
      
      const messageElement = document.createElement('div');
      messageElement.className = `copilot-enhanced-message ${role}`;
      messageElement.id = messageId;
      messageElement.innerHTML = `
        <div class="copilot-message-avatar-enhanced">
          <i class="fa fa-${role === 'user' ? 'user' : 'robot'}"></i>
        </div>
        <div class="copilot-message-content-enhanced">
          ${this.formatMessageContent(content)}
          <div class="copilot-message-actions">
            <button class="copilot-message-action-btn" title="Copy" onclick="navigator.clipboard.writeText(\`${content.replace(/`/g, '\\`')}\`)">
              <i class="fa fa-copy"></i>
            </button>
            ${role === 'assistant' ? `
              <button class="copilot-message-action-btn" title="Speak" onclick="chatInstance.speakMessage(\`${content.replace(/`/g, '\\`')}\`)">
                <i class="fa fa-volume-up"></i>
              </button>
              <button class="copilot-message-action-btn" title="Regenerate" onclick="chatInstance.regenerateMessage('${messageId}')">
                <i class="fa fa-refresh"></i>
              </button>
            ` : ''}
          </div>
        </div>
      `;
      
      messagesContainer.appendChild(messageElement);
      
      // Store message
      this.messages.push({
        id: messageId,
        role,
        content,
        timestamp,
        ...options
      });
      
      // Scroll to bottom
      this.scrollToBottom();
      
      // Apply syntax highlighting if needed
      if (this.options.features.codeHighlight) {
        this.highlightCode(messageElement);
      }
    }

    formatMessageContent(content) {
      // Enhanced markdown-like formatting
      let formatted = content
        // Code blocks
        .replace(/```(\w+)?\n([\s\S]*?)```/g, (match, lang, code) => {
          return `<div class="copilot-code-block">
            <div class="code-header">
              <span class="code-language">${lang || 'text'}</span>
              <button class="copy-code-btn" onclick="navigator.clipboard.writeText(\`${code.trim()}\`)">
                <i class="fa fa-copy"></i> Copy
              </button>
            </div>
            <pre><code class="language-${lang || 'text'}">${this.escapeHtml(code.trim())}</code></pre>
          </div>`;
        })
        // Inline code
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        // Bold
        .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
        // Italic
        .replace(/\*([^*]+)\*/g, '<em>$1</em>')
        // Links
        .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>')
        // Line breaks
        .replace(/\n/g, '<br>');
      
      return formatted;
    }

    escapeHtml(text) {
      const div = document.createElement('div');
      div.textContent = text;
      return div.innerHTML;
    }

    showLoadingMessage() {
      const messagesContainer = document.getElementById('copilot-enhanced-messages');
      
      const loadingElement = document.createElement('div');
      loadingElement.className = 'copilot-loading-enhanced';
      loadingElement.id = 'copilot-loading';
      loadingElement.innerHTML = `
        <div class="copilot-loading-avatar">
          <i class="fa fa-robot"></i>
        </div>
        <div class="copilot-loading-content">
          <div class="copilot-loading-text">AI is thinking...</div>
          <div class="copilot-loading-dots-enhanced">
            <div class="copilot-loading-dot-enhanced"></div>
            <div class="copilot-loading-dot-enhanced"></div>
            <div class="copilot-loading-dot-enhanced"></div>
          </div>
        </div>
      `;
      
      messagesContainer.appendChild(loadingElement);
      this.isLoading = true;
      this.scrollToBottom();
    }

    hideLoadingMessage() {
      const loadingElement = document.getElementById('copilot-loading');
      if (loadingElement) {
        loadingElement.remove();
      }
      this.isLoading = false;
    }

    showErrorMessage(message) {
      this.addMessage('assistant', `⚠️ **Error**: ${message}`, { type: 'error' });
    }

    scrollToBottom() {
      const messagesContainer = document.getElementById('copilot-enhanced-messages');
      if (messagesContainer) {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
      }
    }

    autoResizeTextarea(textarea) {
      textarea.style.height = 'auto';
      textarea.style.height = Math.min(textarea.scrollHeight, 160) + 'px';
    }

    // Voice Recognition Methods
    initVoiceRecognition() {
      if ('webkitSpeechRecognition' in window) {
        this.voiceRecognition = new webkitSpeechRecognition();
        this.voiceRecognition.continuous = false;
        this.voiceRecognition.interimResults = false;
        this.voiceRecognition.lang = 'en-US';
        
        this.voiceRecognition.onresult = (event) => {
          const result = event.results[0][0].transcript;
          const inputField = document.getElementById('copilot-input-field');
          if (inputField) {
            inputField.value = result;
            this.autoResizeTextarea(inputField);
          }
        };
        
        this.voiceRecognition.onerror = (event) => {
          console.error('Voice recognition error:', event.error);
          this.showNotification('Voice recognition failed', 'error');
        };
      }
    }

    toggleVoiceInput() {
      if (!this.voiceRecognition) {
        this.showNotification('Voice recognition not supported', 'error');
        return;
      }
      
      const voiceBtn = document.getElementById('copilot-voice-btn');
      
      if (this.voiceRecognition.isListening) {
        this.voiceRecognition.stop();
        voiceBtn.classList.remove('active');
        voiceBtn.innerHTML = '<i class="fa fa-microphone"></i>';
      } else {
        this.voiceRecognition.start();
        voiceBtn.classList.add('active');
        voiceBtn.innerHTML = '<i class="fa fa-microphone-slash"></i>';
        this.showNotification('Listening...', 'info');
      }
    }

    // Speech Synthesis Methods
    initSpeechSynthesis() {
      this.speechSynthesis = window.speechSynthesis;
    }

    speakMessage(text) {
      if (!this.speechSynthesis) {
        return;
      }
      
      // Stop any current speech
      this.speechSynthesis.cancel();
      
      // Create utterance
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.9;
      utterance.pitch = 1;
      utterance.volume = 0.8;
      
      // Speak
      this.speechSynthesis.speak(utterance);
    }

    // Panel Management
    togglePanel(panelName) {
      const panel = document.getElementById(`copilot-${panelName}-panel`);
      if (!panel) return;
      
      // Close other panels
      document.querySelectorAll('.copilot-side-panel').forEach(p => {
        if (p !== panel) {
          p.classList.remove('open');
        }
      });
      
      // Toggle current panel
      panel.classList.toggle('open');
      
      // Load panel content if opening
      if (panel.classList.contains('open')) {
        this.loadPanelContent(panelName);
      }
    }

    closeAllPanels() {
      document.querySelectorAll('.copilot-side-panel').forEach(panel => {
        panel.classList.remove('open');
      });
    }

    loadPanelContent(panelName) {
      switch (panelName) {
        case 'context':
          this.loadWorkspaceStats();
          break;
        case 'sessions':
          this.loadChatSessions();
          break;
        case 'settings':
          this.loadSettings();
          break;
      }
    }

    // Context Management
    switchContextTab(tabName) {
      // Update tab buttons
      document.querySelectorAll('.copilot-tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('data-tab') === tabName) {
          btn.classList.add('active');
        }
      });
      
      // Update tab content
      document.querySelectorAll('.copilot-tab-content').forEach(content => {
        content.classList.remove('active');
      });
      
      const activeContent = document.getElementById(`${tabName}-tab`);
      if (activeContent) {
        activeContent.classList.add('active');
      }
    }

    // Smart Suggestions
    updateSmartSuggestions(input = '') {
      const quickActions = document.getElementById('copilot-quick-actions');
      if (!quickActions) return;
      
      if (input.length > 0) {
        const suggestions = this.getSmartSuggestions(input);
        if (suggestions.length > 0) {
          quickActions.innerHTML = suggestions.map(suggestion => 
            `<button class="copilot-quick-action" data-action="${suggestion.action}">
              <i class="fa fa-${suggestion.icon}"></i>
              ${suggestion.text}
            </button>`
          ).join('');
          quickActions.style.display = 'flex';
        } else {
          quickActions.style.display = 'none';
        }
      } else {
        quickActions.style.display = 'none';
      }
    }

    getSmartSuggestions(input) {
      const suggestions = [];
      const lowerInput = input.toLowerCase();
      
      if (lowerInput.includes('create') || lowerInput.includes('new')) {
        suggestions.push({
          action: 'create_doctype',
          icon: 'plus-circle',
          text: 'Create DocType'
        });
      }
      
      if (lowerInput.includes('database') || lowerInput.includes('sql')) {
        suggestions.push({
          action: 'show_tables',
          icon: 'database',
          text: 'Show Tables'
        });
      }
      
      if (lowerInput.includes('code') || lowerInput.includes('python')) {
        suggestions.push({
          action: 'code_help',
          icon: 'code',
          text: 'Code Assistant'
        });
      }
      
      return suggestions;
    }

    // Utility Methods
    showNotification(message, type = 'info') {
      // Create notification element
      const notification = document.createElement('div');
      notification.className = `copilot-notification copilot-notification-${type}`;
      notification.innerHTML = `
        <div class="copilot-notification-content">
          <i class="fa fa-${type === 'error' ? 'exclamation-triangle' : 'info-circle'}"></i>
          ${message}
        </div>
      `;
      
      // Add to container
      this.container.appendChild(notification);
      
      // Auto remove after 3 seconds
      setTimeout(() => {
        if (notification.parentNode) {
          notification.parentNode.removeChild(notification);
        }
      }, 3000);
    }

    loadUserPreferences() {
      try {
        const stored = localStorage.getItem('copilot_preferences');
        return stored ? JSON.parse(stored) : {};
      } catch (error) {
        console.error('Error loading user preferences:', error);
        return {};
      }
    }

    saveUserPreferences() {
      try {
        localStorage.setItem('copilot_preferences', JSON.stringify(this.userPreferences));
      } catch (error) {
        console.error('Error saving user preferences:', error);
      }
    }

    async loadChatHistory() {
      try {
        const response = await fetch('/api/method/copilot.api.chat.get_chat_sessions', {
          headers: {
            'X-Frappe-CSRF-Token': frappe.csrf_token
          }
        });
        
        if (response.ok) {
          const data = await response.json();
          if (data.message) {
            this.processChatSessions(data.message);
          }
        }
      } catch (error) {
        console.error('Error loading chat history:', error);
      }
    }

    processChatSessions(sessions) {
      sessions.forEach(session => {
        this.chatSessions.set(session.name, session);
      });
      
      // Load the most recent session if available
      if (sessions.length > 0) {
        this.currentSession = sessions[0].name;
        this.loadSessionMessages(this.currentSession);
      }
    }

    async loadSessionMessages(sessionName) {
      try {
        const response = await fetch('/api/method/copilot.api.chat.get_chat_session', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Frappe-CSRF-Token': frappe.csrf_token
          },
          body: JSON.stringify({ session_name: sessionName })
        });
        
        if (response.ok) {
          const data = await response.json();
          if (data.message && data.message.messages) {
            this.loadMessages(data.message.messages);
          }
        }
      } catch (error) {
        console.error('Error loading session messages:', error);
      }
    }

    loadMessages(messages) {
      const messagesContainer = document.getElementById('copilot-enhanced-messages');
      messagesContainer.innerHTML = '';
      
      messages.forEach(msg => {
        if (msg.role !== 'system') {
          this.addMessage(msg.role, msg.content);
        }
      });
      
      if (messages.length === 0) {
        messagesContainer.innerHTML = this.renderEmptyState();
      }
    }

    // Additional helper methods would go here...
    insertMessage(text) {
      const inputField = document.getElementById('copilot-input-field');
      if (inputField) {
        inputField.value = text;
        inputField.focus();
        this.autoResizeTextarea(inputField);
      }
    }

    async createNewSession() {
      try {
        const response = await fetch('/api/method/copilot.api.chat.create_chat_session', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Frappe-CSRF-Token': frappe.csrf_token
          },
          body: JSON.stringify({
            title: `Chat ${new Date().toLocaleString()}`
          })
        });
        
        if (response.ok) {
          const data = await response.json();
          if (data.message) {
            this.currentSession = data.message;
            return data.message;
          }
        }
        
        throw new Error('Failed to create session');
      } catch (error) {
        console.error('Error creating new session:', error);
        throw error;
      }
    }

    // Initialize analytics tracking
    initializeAnalytics() {
      // Load existing analytics
      try {
        const stored = localStorage.getItem('copilot_analytics');
        if (stored) {
          this.analytics = { ...this.analytics, ...JSON.parse(stored) };
        }
      } catch (error) {
        console.error('Error loading analytics:', error);
      }
    }

    updateAnalytics(metric, value) {
      switch (metric) {
        case 'responseTime':
          const currentAvg = this.analytics.averageResponseTime || 0;
          const count = this.analytics.messagesCount || 1;
          this.analytics.averageResponseTime = (currentAvg * (count - 1) + value) / count;
          break;
      }
      
      // Save analytics
      try {
        localStorage.setItem('copilot_analytics', JSON.stringify(this.analytics));
      } catch (error) {
        console.error('Error saving analytics:', error);
      }
    }
  }

  // Global functions
  window.EnhancedCopilotChat = EnhancedCopilotChat;

  // Initialize enhanced chat when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeEnhancedCopilot);
  } else {
    initializeEnhancedCopilot();
  }

  function initializeEnhancedCopilot() {
    console.log('Initializing Enhanced Copilot Chat...');
    
    // Create the enhanced copilot button with improved styling
    const existingBtn = document.querySelector('.copilot-btn');
    if (!existingBtn) {
      const copilotBtn = document.createElement('a');
      copilotBtn.className = 'copilot-btn';
      copilotBtn.innerHTML = `
        <i class="fa fa-robot"></i>
        <span class="copilot-text">AI Assistant</span>
      `;
      copilotBtn.addEventListener('click', showEnhancedCopilotModal);
      
      // Add to navbar
      const navbar = document.querySelector('.navbar-right') || document.querySelector('.navbar-nav');
      if (navbar) {
        const listItem = document.createElement('li');
        listItem.appendChild(copilotBtn);
        navbar.appendChild(listItem);
      }
    }
  }

  function showEnhancedCopilotModal() {
    if (copilotModal && copilotModal.classList.contains('active')) {
      copilotModal.classList.remove('active');
      setTimeout(() => {
        copilotModal.style.display = 'none';
      }, 300);
      return;
    }

    if (!copilotModal) {
      copilotModal = document.createElement('div');
      copilotModal.className = 'copilot-modal-overlay';
      copilotModal.innerHTML = `
        <div class="copilot-modal">
          <div class="copilot-modal-header">
            <h2 class="copilot-modal-title">
              <i class="fa fa-robot"></i>
              Enhanced AI Assistant
            </h2>
            <div class="copilot-modal-actions">
              <button class="copilot-action-btn" id="copilot-new-chat" title="New Chat">
                <i class="fa fa-plus"></i>
                <span class="copilot-text">New</span>
              </button>
              <button class="copilot-action-btn" id="copilot-export" title="Export Chat">
                <i class="fa fa-download"></i>
                <span class="copilot-text">Export</span>
              </button>
              <button class="copilot-action-btn" id="copilot-help" title="Help">
                <i class="fa fa-question-circle"></i>
                <span class="copilot-text">Help</span>
              </button>
            </div>
            <button class="copilot-modal-close" id="copilot-close">
              <i class="fa fa-times"></i>
            </button>
          </div>
          <div class="copilot-modal-body">
            <div id="copilot-enhanced-container"></div>
          </div>
        </div>
      `;
      document.body.appendChild(copilotModal);

      // Close modal handler
      document.getElementById('copilot-close').addEventListener('click', () => {
        copilotModal.classList.remove('active');
        setTimeout(() => {
          copilotModal.style.display = 'none';
        }, 300);
      });

      // Close on overlay click
      copilotModal.addEventListener('click', (e) => {
        if (e.target === copilotModal) {
          copilotModal.classList.remove('active');
          setTimeout(() => {
            copilotModal.style.display = 'none';
          }, 300);
        }
      });

      // Initialize enhanced chat
      const container = document.getElementById('copilot-enhanced-container');
      if (container) {
        chatInstance = new EnhancedCopilotChat(container);
      }
    }

    copilotModal.style.display = 'flex';
    setTimeout(() => {
      copilotModal.classList.add('active');
    }, 10);
  }

})();
