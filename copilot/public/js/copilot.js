// Enhanced Copilot Chat - Modern AI Assistant Implementation
(function() {
  console.log('Enhanced Copilot Chat initialized with modern features');

  let copilotModal = null;
  let chatInstance = null;
  
  // Enhanced features configuration
  const ENHANCED_CONFIG = {
    version: "2.0.0",
    features: {
      voiceInput: true,
      codeHighlight: true,
      glassmorphism: true,
      animations: true,
      smartSuggestions: true,
      contextAware: true,
      fileUpload: true,
      typing: true
    },
    theme: {
      primaryColor: "#4f46e5",
      secondaryColor: "#7c3aed",
      glassmorphismOpacity: 0.9
    }
  };

  // Enhanced Chat class to manage modern AI assistant functionality
  class CopilotChat {
    constructor(container, options = {}) {
      console.log('Enhanced CopilotChat constructor called with container:', container);
      
      if (!container) {
        throw new Error('Container is required for Enhanced CopilotChat');
      }
      
      this.container = container;
      this.options = {
        theme: 'light',
        autoSave: true,
        animations: true,
        voiceInput: ENHANCED_CONFIG.features.voiceInput,
        glassmorphism: ENHANCED_CONFIG.features.glassmorphism,
        ...options
      };
      this.messages = [];
      this.isLoading = false;
      this.settingsVisible = false;
      this.currentSession = null;
      this.chatSessions = new Map(); // Store multiple chat sessions
      this.sessionCounter = 0;
      this.currentModel = 'openai';
      this.dbExplorerVisible = false;
      this.terminalVisible = false;
      
      // Enhanced features
      this.voiceRecognition = null;
      this.speechSynthesis = null;
      this.isRecording = false;
      this.typingIndicator = false;
      this.contextHistory = [];
      this.smartSuggestions = [];
      this.userPreferences = this.loadUserPreferences();
      this.currentTheme = this.userPreferences.theme || 'dark';
      
      // Initialize enhanced features
      this.initializeVoiceRecognition();
      this.initializeSpeechSynthesis();
      
      try {
        this.init();
        this.setupKeyboardShortcuts();
        console.log('Enhanced CopilotChat initialized successfully with all modern features');
      } catch (error) {
        console.error('Error in Enhanced CopilotChat initialization:', error);
        this.renderErrorState(error);
        throw error;
      }
    }

    // Load user preferences from localStorage
    loadUserPreferences() {
      try {
        const prefs = localStorage.getItem('copilot_preferences');
        return prefs ? JSON.parse(prefs) : {
          theme: 'dark',
          voiceEnabled: true,
          autoSuggest: true,
          animations: true,
          showTyping: true,  // Default to true
          ttsEnabled: false,
          voiceLang: 'en-US'
        };
      } catch (e) {
        console.warn('Failed to load user preferences:', e);
        return {
          theme: 'dark',
          voiceEnabled: true,
          autoSuggest: true,
          animations: true,
          showTyping: true,  // Default to true even on error
          ttsEnabled: false,
          voiceLang: 'en-US'
        };
      }
    }

    // Save user preferences to localStorage
    saveUserPreferences() {
      try {
        localStorage.setItem('copilot_preferences', JSON.stringify(this.userPreferences));
      } catch (e) {
        console.warn('Failed to save user preferences:', e);
      }
    }

    // Initialize voice recognition for voice input
    initializeVoiceRecognition() {
      if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        console.warn('Speech recognition not supported');
        this.options.voiceInput = false;
        return;
      }

      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      this.voiceRecognition = new SpeechRecognition();
      this.voiceRecognition.continuous = false;
      this.voiceRecognition.interimResults = true;
      this.voiceRecognition.lang = 'en-US';

      this.voiceRecognition.onstart = () => {
        this.isRecording = true;
        this.updateVoiceButton();
        this.showToast('🎤 Listening...', 'info');
      };

      this.voiceRecognition.onresult = (event) => {
        let finalTranscript = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
          if (event.results[i].isFinal) {
            finalTranscript += event.results[i][0].transcript;
          }
        }
        if (finalTranscript) {
          const input = this.container.querySelector('.copilot-input');
          if (input) {
            input.value = finalTranscript.trim();
            input.focus();
          }
        }
      };

      this.voiceRecognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        this.isRecording = false;
        this.updateVoiceButton();
        this.showToast('Voice recognition error', 'error');
      };

      this.voiceRecognition.onend = () => {
        this.isRecording = false;
        this.updateVoiceButton();
      };
    }

    // Initialize speech synthesis for voice output
    initializeSpeechSynthesis() {
      if (!('speechSynthesis' in window)) {
        console.warn('Speech synthesis not supported');
        return;
      }
      this.speechSynthesis = window.speechSynthesis;
    }

    // Setup keyboard shortcuts
    setupKeyboardShortcuts() {
      document.addEventListener('keydown', (e) => {
        // Ctrl/Cmd + K to open copilot
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
          e.preventDefault();
          this.toggleModal();
        }
        
        // Ctrl/Cmd + / to toggle settings
        if ((e.ctrlKey || e.metaKey) && e.key === '/') {
          e.preventDefault();
          this.toggleSettings();
        }
        
        // Escape to close modal
        if (e.key === 'Escape') {
          this.closeModal();
        }
      });
    }

    init() {
      console.log('Initializing CopilotChat...');
      try {
        this.render();
        this.attachEventListeners();
        this.loadChatHistory();
        console.log('CopilotChat initialized successfully');
      } catch (error) {
        console.error('Error during CopilotChat initialization:', error);
        this.renderErrorState(error);
        throw error;
      }
    }

    renderErrorState(error) {
      if (this.container) {
        this.container.innerHTML = `
          <div class="text-center" style="padding: 50px;">
            <i class="fa fa-exclamation-triangle fa-3x text-warning"></i>
            <h4>Error Loading Chat</h4>
            <p class="text-muted">Initialization failed: ${error.message}</p>
            <p class="text-muted">Please refresh the page and try again.</p>
            <button class="btn btn-primary" onclick="location.reload()">Refresh Page</button>
          </div>
        `;
      }
    }

    render() {
      console.log('Rendering chat UI to container:', this.container);
      this.container.innerHTML = `
        <div class="copilot-chat-container">
          <div class="copilot-chat-header">
            <div class="copilot-chat-title-section">
              <div class="copilot-session-info">
                <span id="copilot-current-session">Chat 1</span>
              </div>
            </div>
          </div>
          
          <div class="copilot-sessions-panel" id="copilot-sessions-panel">
            <div class="copilot-sessions-header">
              <h4><i class="fa fa-comments"></i> Chat Sessions</h4>
              <button class="copilot-close-btn" id="copilot-close-sessions">×</button>
            </div>
            <div class="copilot-sessions-actions">
              <button class="copilot-btn-primary" id="copilot-new-session">
                <i class="fa fa-plus"></i> New Chat
              </button>
              <button class="copilot-btn-secondary" id="copilot-export-sessions">
                <i class="fa fa-download"></i> Export
              </button>
            </div>
            <div class="copilot-sessions-list" id="copilot-sessions-list">
              <!-- Chat sessions will be listed here -->
            </div>
          </div>
          
          <div class="copilot-context-panel" id="copilot-context-panel">
            <div class="copilot-context-header">
              <h4><i class="fa fa-files-o"></i> Context Management</h4>
              <button class="copilot-close-btn" id="copilot-close-context">×</button>
            </div>
            <div class="copilot-context-tabs">
              <button class="copilot-tab-btn active" data-tab="files">Files</button>
              <button class="copilot-tab-btn" data-tab="workspace">Workspace</button>
              <button class="copilot-tab-btn" data-tab="search">Search</button>
              <button class="copilot-tab-btn" data-tab="database">Database</button>
            </div>
            <div class="copilot-context-content">
              <div class="copilot-tab-content active" id="copilot-tab-files">
                <div class="copilot-file-input">
                  <input type="text" id="copilot-file-path" placeholder="Enter file path..." />
                  <button id="copilot-add-file" class="copilot-btn-primary">Add File</button>
                </div>
                <div class="copilot-context-files" id="copilot-context-files">
                  <!-- Context files will be listed here -->
                </div>
              </div>
              <div class="copilot-tab-content" id="copilot-tab-workspace">
                <div class="copilot-workspace-info">
                  <button id="copilot-load-workspace" class="copilot-btn-primary">Load Workspace Overview</button>
                  <div id="copilot-workspace-content"></div>
                </div>
              </div>
              <div class="copilot-tab-content" id="copilot-tab-search">
                <div class="copilot-search-input">
                  <input type="text" id="copilot-search-query" placeholder="Search in workspace..." />
                  <button id="copilot-search-btn" class="copilot-btn-primary">Search</button>
                </div>
                <div class="copilot-search-results" id="copilot-search-results">
                  <!-- Search results will be shown here -->
                </div>
              </div>
              <div class="copilot-tab-content" id="copilot-tab-database">
                <div class="copilot-database-actions">
                  <button id="copilot-load-tables" class="copilot-btn-primary">Load All Tables</button>
                  <button id="copilot-db-stats" class="copilot-btn-secondary">Database Stats</button>
                </div>
                <div class="copilot-table-explorer">
                  <div class="copilot-table-search">
                    <input type="text" id="copilot-table-search" placeholder="Search tables..." />
                  </div>
                  <div class="copilot-table-list" id="copilot-table-list">
                    <!-- Tables will be listed here -->
                  </div>
                </div>
                <div class="copilot-table-details" id="copilot-table-details">
                  <!-- Table details will be shown here -->
                </div>
              </div>
            </div>
          </div>
          
          <div class="copilot-terminal-panel" id="copilot-terminal-panel">
            <div class="copilot-terminal-header">
              <h4><i class="fa fa-terminal"></i> Terminal</h4>
              <button class="copilot-close-btn" id="copilot-close-terminal">×</button>
            </div>
            <div class="copilot-terminal-content">
              <div class="copilot-terminal-input">
                <select id="copilot-terminal-type">
                  <option value="shell">Shell Command</option>
                  <option value="python">Python Code</option>
                </select>
                <textarea id="copilot-terminal-command" placeholder="Enter command or code..."></textarea>
                <button id="copilot-execute-btn" class="copilot-btn-primary">Execute</button>
              </div>
              <div class="copilot-terminal-output" id="copilot-terminal-output">
                <!-- Terminal output will be shown here -->
              </div>
            </div>
          </div>
          
          <div class="copilot-chat-messages" id="copilot-messages">
            ${this.renderEmptyState()}
            <div class="copilot-typing-indicator" id="copilot-typing" style="display: none;">
              <div class="copilot-typing-dots">
                <span></span>
                <span></span>
                <span></span>
              </div>
              <span class="copilot-typing-text">AI is thinking...</span>
            </div>
          </div>
          
          <div class="copilot-settings" id="copilot-settings">
            <div class="copilot-settings-title">
              <i class="fa fa-cog"></i> Chat Settings
              <button class="copilot-close-btn" id="copilot-close-settings">×</button>
            </div>
            
            <div class="copilot-settings-tabs">
              <button class="copilot-settings-tab active" data-tab="ai">AI Settings</button>
              <button class="copilot-settings-tab" data-tab="ui">UI Preferences</button>
              <button class="copilot-settings-tab" data-tab="voice">Voice & Audio</button>
            </div>
            
            <div class="copilot-settings-content">
              <div class="copilot-settings-tab-content active" id="copilot-settings-ai">
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">AI Provider</span>
                  <div class="copilot-setting-control">
                    <select id="copilot-provider-selector" class="copilot-select">
                      <option value="">Loading...</option>
                    </select>
                    <button id="copilot-refresh-configs" class="copilot-btn-small" title="Refresh configurations">
                      <i class="fa fa-refresh"></i>
                    </button>
                  </div>
                </div>
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Current Model</span>
                  <span class="copilot-setting-value" id="copilot-current-model">Loading...</span>
                </div>
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Status</span>
                  <span class="copilot-setting-value" id="copilot-connection-status">
                    <i class="fa fa-circle text-success"></i> Connected
                  </span>
                </div>
                <div class="copilot-settings-actions">
                  <button id="copilot-test-connection" class="copilot-btn-secondary">
                    <i class="fa fa-plug"></i> Test Connection
                  </button>
                </div>
              </div>
              
              <div class="copilot-settings-tab-content" id="copilot-settings-ui">
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Theme</span>
                  <select id="copilot-theme-selector" class="copilot-select">
                    <option value="dark">Dark</option>
                    <option value="light">Light</option>
                    <option value="auto">Auto</option>
                  </select>
                </div>
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Animations</span>
                  <label class="copilot-toggle">
                    <input type="checkbox" id="copilot-animations-toggle" checked>
                    <span class="copilot-toggle-slider"></span>
                  </label>
                </div>
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Show Typing Indicator</span>
                  <label class="copilot-toggle">
                    <input type="checkbox" id="copilot-typing-toggle" checked>
                    <span class="copilot-toggle-slider"></span>
                  </label>
                </div>
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Smart Suggestions</span>
                  <label class="copilot-toggle">
                    <input type="checkbox" id="copilot-suggestions-toggle" checked>
                    <span class="copilot-toggle-slider"></span>
                  </label>
                </div>
              </div>
              
              <div class="copilot-settings-tab-content" id="copilot-settings-voice">
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Voice Input</span>
                  <label class="copilot-toggle">
                    <input type="checkbox" id="copilot-voice-input-toggle" ${this.options.voiceInput ? 'checked' : ''}>
                    <span class="copilot-toggle-slider"></span>
                  </label>
                </div>
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Voice Language</span>
                  <select id="copilot-voice-lang" class="copilot-select">
                    <option value="en-US">English (US)</option>
                    <option value="en-GB">English (UK)</option>
                    <option value="es-ES">Spanish</option>
                    <option value="fr-FR">French</option>
                    <option value="de-DE">German</option>
                  </select>
                </div>
                <div class="copilot-setting-item">
                  <span class="copilot-setting-label">Read Responses Aloud</span>
                  <label class="copilot-toggle">
                    <input type="checkbox" id="copilot-tts-toggle">
                    <span class="copilot-toggle-slider"></span>
                  </label>
                </div>
              </div>
            </div>
          </div>
          
          <div class="copilot-chat-input">
            <div class="copilot-input-suggestions" id="copilot-suggestions">
              <!-- Quick suggestions will appear here -->
            </div>
            <div class="copilot-input-container">
              <div class="copilot-input-actions">
                <button class="copilot-input-action-btn" id="copilot-attach-file" title="Attach File">
                  <i class="fa fa-paperclip"></i>
                </button>
                <button class="copilot-input-action-btn" id="copilot-code-mode" title="Code Mode">
                  <i class="fa fa-code"></i>
                </button>
                <button class="copilot-input-action-btn" id="copilot-voice-btn" title="Voice Input" ${!this.options.voiceInput ? 'style="display: none;"' : ''}>
                  <i class="fa fa-microphone"></i>
                </button>
                <button class="copilot-input-action-btn" id="copilot-settings-toggle" title="Settings">
                  <i class="fa fa-cog"></i>
                </button>
              </div>
              <textarea 
                class="copilot-input-field" 
                id="copilot-input"
                placeholder="Ask me anything about Frappe, ERPNext, or your system..."
                rows="1"
              ></textarea>
              <button class="copilot-send-btn" id="copilot-send-btn">
                <i class="fa fa-paper-plane"></i>
              </button>
            </div>
          </div>
        </div>
      `;
      console.log('Chat UI rendered successfully');
    }

    renderEmptyState() {
      return `
        <div class="copilot-empty-state">
          <div class="copilot-empty-icon">
            <i class="fa fa-robot"></i>
          </div>
          <h4 class="copilot-empty-title">Welcome to Enhanced Bumble Bee!</h4>
          <p class="copilot-empty-subtitle">
            I'm your enhanced Frappe expert assistant with modern AI capabilities, ready to help with DocTypes, scripts, workflows, and more!
            <br><small style="color: #888;">✨ Now featuring voice input, smart suggestions, and enhanced UI</small>
          </p>
          <div class="copilot-quick-actions">
            <button class="copilot-quick-action" data-text="How do I create a new doctype?">
              <i class="fa fa-file-o"></i>
              <span>Create DocType</span>
            </button>
            <button class="copilot-quick-action" data-text="How do I customize a form?">
              <i class="fa fa-edit"></i>
              <span>Customize Form</span>
            </button>
            <button class="copilot-quick-action" data-text="How do I create a custom script?">
              <i class="fa fa-code"></i>
              <span>Custom Script</span>
            </button>
            <button class="copilot-quick-action" data-text="How do I backup my data?">
              <i class="fa fa-shield"></i>
              <span>Backup Data</span>
            </button>
            <button class="copilot-quick-action" data-text="Show me the database schema">
              <i class="fa fa-database"></i>
              <span>Database Schema</span>
            </button>
            <button class="copilot-quick-action" data-text="Help me debug an error">
              <i class="fa fa-bug"></i>
              <span>Debug Error</span>
            </button>
          </div>
          <div class="copilot-feature-highlights">
            <div class="copilot-feature">
              <i class="fa fa-microphone"></i>
              <span>Voice Input</span>
            </div>
            <div class="copilot-feature">
              <i class="fa fa-magic"></i>
              <span>Smart Suggestions</span>
            </div>
            <div class="copilot-feature">
              <i class="fa fa-bolt"></i>
              <span>Context Aware</span>
            </div>
          </div>
        </div>
      `;
    }

    attachEventListeners() {
      const input = this.container.querySelector('#copilot-input');
      const sendBtn = this.container.querySelector('#copilot-send-btn');
      
      // Look for action buttons in the modal header (they may not be in the chat container anymore)
      const modal = this.container.closest('.copilot-modal');
      const clearBtn = (modal && modal.querySelector('#copilot-clear-btn')) || this.container.querySelector('#copilot-clear-btn');
      const settingsBtn = (modal && modal.querySelector('#copilot-settings-btn')) || this.container.querySelector('#copilot-settings-btn');
      const contextBtn = (modal && modal.querySelector('#copilot-context-btn')) || this.container.querySelector('#copilot-context-btn');
      const terminalBtn = (modal && modal.querySelector('#copilot-terminal-btn')) || this.container.querySelector('#copilot-terminal-btn');
      const sessionsBtn = (modal && modal.querySelector('#copilot-sessions-btn')) || this.container.querySelector('#copilot-sessions-btn');
      const suggestions = this.container.querySelectorAll('.copilot-suggestion');

      // Send message
      sendBtn.addEventListener('click', () => this.sendMessage());
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          this.sendMessage();
        }
      });

      // Auto-resize textarea
      input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 120) + 'px';
      });

      // Clear chat
      if (clearBtn) clearBtn.addEventListener('click', () => this.clearChat());

      // Toggle settings
      if (settingsBtn) settingsBtn.addEventListener('click', () => this.toggleSettings());

      // Context management
      if (contextBtn) contextBtn.addEventListener('click', () => this.toggleContextPanel());
      
      // Terminal
      if (terminalBtn) terminalBtn.addEventListener('click', () => this.toggleTerminalPanel());
      
      // Sessions management
      if (sessionsBtn) sessionsBtn.addEventListener('click', () => this.toggleSessionsPanel());

      // Session panel event listeners
      this.attachSessionPanelListeners();

      // Enhanced features event listeners
      this.attachEnhancedEventListeners();
      
      // Settings panel event listeners
      this.attachSettingsPanelListeners();

      // Context panel event listeners
      this.attachContextPanelListeners();
      
      // Terminal panel event listeners
      this.attachTerminalPanelListeners();
      
      // Input action buttons
      this.attachInputActionListeners();

      // Suggestion clicks
      suggestions.forEach(suggestion => {
        suggestion.addEventListener('click', () => {
          const text = suggestion.getAttribute('data-text');
          input.value = text;
          this.sendMessage();
        });
      });

      // Settings panel controls
      this.attachSettingsPanelListeners();
    }

    attachContextPanelListeners() {
      const closeContextBtn = this.container.querySelector('#copilot-close-context');
      const tabBtns = this.container.querySelectorAll('.copilot-tab-btn');
      const addFileBtn = this.container.querySelector('#copilot-add-file');
      const loadWorkspaceBtn = this.container.querySelector('#copilot-load-workspace');
      const searchBtn = this.container.querySelector('#copilot-search-btn');
      const loadTablesBtn = this.container.querySelector('#copilot-load-tables');
      const dbStatsBtn = this.container.querySelector('#copilot-db-stats');
      
      if (closeContextBtn) {
        closeContextBtn.addEventListener('click', () => this.toggleContextPanel());
      }
      
      // Tab switching
      tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
          const tabName = btn.dataset.tab;
          this.switchContextTab(tabName);
        });
      });
      
      // Add file to context
      if (addFileBtn) {
        addFileBtn.addEventListener('click', () => this.addFileToContext());
      }
      
      // Load workspace overview
      if (loadWorkspaceBtn) {
        loadWorkspaceBtn.addEventListener('click', () => this.loadWorkspaceOverview());
      }
      
      // Search workspace
      if (searchBtn) {
        searchBtn.addEventListener('click', () => this.searchWorkspace());
      }
      
      // Database functions
      if (loadTablesBtn) {
        loadTablesBtn.addEventListener('click', () => this.loadDatabaseTables());
      }
      
      if (dbStatsBtn) {
        dbStatsBtn.addEventListener('click', () => this.loadDatabaseStats());
      }
      
      // Table search functionality
      const tableSearchInput = this.container.querySelector('#copilot-table-search');
      if (tableSearchInput) {
        tableSearchInput.addEventListener('input', (e) => this.filterTables(e.target.value));
      }
      
      // Enter key handlers
      const filePathInput = this.container.querySelector('#copilot-file-path');
      const searchInput = this.container.querySelector('#copilot-search-query');
      
      if (filePathInput) {
        filePathInput.addEventListener('keydown', (e) => {
          if (e.key === 'Enter') {
            this.addFileToContext();
          }
        });
      }
      
      if (searchInput) {
        searchInput.addEventListener('keydown', (e) => {
          if (e.key === 'Enter') {
            this.searchWorkspace();
          }
        });
      }
    }

    attachTerminalPanelListeners() {
      const closeTerminalBtn = this.container.querySelector('#copilot-close-terminal');
      const executeBtn = this.container.querySelector('#copilot-execute-btn');
      const commandInput = this.container.querySelector('#copilot-terminal-command');
      
      if (closeTerminalBtn) {
        closeTerminalBtn.addEventListener('click', () => this.toggleTerminalPanel());
      }
      
      if (executeBtn) {
        executeBtn.addEventListener('click', () => this.executeTerminalCommand());
      }
      
      if (commandInput) {
        commandInput.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' && e.ctrlKey) {
            e.preventDefault();
            this.executeTerminalCommand();
          }
        });
      }
    }

    attachInputActionListeners() {
      const attachFileBtn = this.container.querySelector('#copilot-attach-file');
      const codeModeBtn = this.container.querySelector('#copilot-code-mode');
      
      if (attachFileBtn) {
        attachFileBtn.addEventListener('click', () => this.showFileAttachDialog());
      }
      
      if (codeModeBtn) {
        codeModeBtn.addEventListener('click', () => this.toggleCodeMode());
      }
    }

    // Enhanced features event listeners
    attachEnhancedEventListeners() {
      // Voice input button
      const voiceBtn = this.container.querySelector('#copilot-voice-btn');
      if (voiceBtn) {
        voiceBtn.addEventListener('click', () => this.toggleVoiceInput());
      }

      // Settings toggle button
      const settingsToggleBtn = this.container.querySelector('#copilot-settings-toggle');
      if (settingsToggleBtn) {
        settingsToggleBtn.addEventListener('click', () => this.toggleSettings());
      }

      // Quick action buttons
      const quickActions = this.container.querySelectorAll('.copilot-quick-action');
      quickActions.forEach(action => {
        action.addEventListener('click', () => {
          const text = action.getAttribute('data-text');
          const input = this.container.querySelector('#copilot-input');
          if (input) {
            input.value = text;
            this.sendMessage();
          }
        });
      });

      // Settings tabs
      const settingsTabs = this.container.querySelectorAll('.copilot-settings-tab');
      settingsTabs.forEach(tab => {
        tab.addEventListener('click', () => {
          this.switchSettingsTab(tab.dataset.tab);
        });
      });

      // Close settings button
      const closeSettingsBtn = this.container.querySelector('#copilot-close-settings');
      if (closeSettingsBtn) {
        closeSettingsBtn.addEventListener('click', () => this.toggleSettings());
      }
    }

    // Enhanced settings panel listeners
    attachSettingsPanelListeners() {
      const providerSelector = this.container.querySelector('#copilot-provider-selector');
      const refreshConfigsBtn = this.container.querySelector('#copilot-refresh-configs');
      const testConnectionBtn = this.container.querySelector('#copilot-test-connection');

      // UI Preferences
      const themeSelector = this.container.querySelector('#copilot-theme-selector');
      const animationsToggle = this.container.querySelector('#copilot-animations-toggle');
      const typingToggle = this.container.querySelector('#copilot-typing-toggle');
      const suggestionsToggle = this.container.querySelector('#copilot-suggestions-toggle');

      // Voice settings
      const voiceInputToggle = this.container.querySelector('#copilot-voice-input-toggle');
      const voiceLangSelector = this.container.querySelector('#copilot-voice-lang');
      const ttsToggle = this.container.querySelector('#copilot-tts-toggle');

      if (providerSelector) {
        providerSelector.addEventListener('change', (e) => this.switchConfiguration(e.target.value));
      }

      if (refreshConfigsBtn) {
        refreshConfigsBtn.addEventListener('click', () => this.loadAvailableConfigurations());
      }

      if (testConnectionBtn) {
        testConnectionBtn.addEventListener('click', () => this.testConnection());
      }

      // Theme selector
      if (themeSelector) {
        themeSelector.value = this.userPreferences.theme || 'dark';
        themeSelector.addEventListener('change', (e) => this.changeTheme(e.target.value));
      }

      // Animations toggle
      if (animationsToggle) {
        animationsToggle.checked = this.userPreferences.animations !== false;
        animationsToggle.addEventListener('change', (e) => this.toggleAnimations(e.target.checked));
      }

      // Typing indicator toggle
      if (typingToggle) {
        typingToggle.checked = this.userPreferences.showTyping !== false;
        typingToggle.addEventListener('change', (e) => this.toggleTypingIndicator(e.target.checked));
      }

      // Smart suggestions toggle
      if (suggestionsToggle) {
        suggestionsToggle.checked = this.userPreferences.autoSuggest !== false;
        suggestionsToggle.addEventListener('change', (e) => this.toggleSmartSuggestions(e.target.checked));
      }

      // Voice input toggle
      if (voiceInputToggle) {
        voiceInputToggle.addEventListener('change', (e) => this.toggleVoiceInputSetting(e.target.checked));
      }

      // Voice language selector
      if (voiceLangSelector) {
        voiceLangSelector.addEventListener('change', (e) => this.changeVoiceLanguage(e.target.value));
      }

      // Text-to-speech toggle
      if (ttsToggle) {
        ttsToggle.addEventListener('change', (e) => this.toggleTTS(e.target.checked));
      }

      // Load configurations when settings are first rendered
      this.loadAvailableConfigurations();
    }

    sendMessage() {
      const input = this.container.querySelector('#copilot-input');
      const message = input.value.trim();
      
      if (!message || this.isLoading) return;

      // Add user message
      this.addMessage('user', message);
      input.value = '';
      input.style.height = 'auto';

      // Show loading
      this.showLoading();

      // Simulate API call (replace with actual API integration)
      this.callCopilotAPI(message);
    }

    addMessage(role, content) {
      const message = { role, content, timestamp: new Date() };
      this.messages.push(message);
      
      const messagesContainer = this.container.querySelector('#copilot-messages');
      
      // Remove empty state if it exists
      const emptyState = messagesContainer.querySelector('.copilot-empty-state');
      if (emptyState) {
        emptyState.remove();
      }

      // Create message element
      const messageEl = document.createElement('div');
      messageEl.className = `copilot-message ${role}`;
      
      // Different avatars for different roles
      let avatar = '<i class="fa fa-robot"></i>';
      if (role === 'user') {
        avatar = frappe.session.user.charAt(0).toUpperCase();
      } else if (role === 'system') {
        avatar = '<i class="fa fa-cog"></i>';
      }
      
      messageEl.innerHTML = `
        <div class="copilot-message-avatar ${role}">
          ${avatar}
        </div>
        <div class="copilot-message-content">
          ${this.formatMessage(content, role)}
        </div>
      `;

      messagesContainer.appendChild(messageEl);
      this.scrollToBottom();
      this.saveChatHistory();
    }

    formatMessage(content, role = 'assistant') {
      // Handle system messages (context, execution results)
      if (role === 'system') {
        if (content.includes('[FILE CONTEXT]')) {
          return this.formatFileContextMessage(content);
        } else if (content.includes('[CODE EXECUTION]')) {
          return this.formatCodeExecutionMessage(content);
        } else if (content.includes('Executed')) {
          return `<div class="copilot-system-message"><i class="fa fa-info-circle"></i> ${content}</div>`;
        }
      }

      // Basic markdown-like formatting
      let formatted = content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`(.*?)`/g, '<code>$1</code>')
        .replace(/\n/g, '<br>');

      // Handle code blocks with language detection
      formatted = formatted.replace(/```(\w+)?\n([\s\S]*?)```/g, (match, lang, code) => {
        const language = lang || 'text';
        const escapedCode = code.replace(/'/g, "\\'").replace(/"/g, '\\"').replace(/\n/g, '\\n');
        return `<div class="copilot-code-block">
          <div class="code-header">
            <span class="code-language">${language}</span>
            <button class="copy-code-btn" onclick="copyCodeToClipboard('${escapedCode}')">
              <i class="fa fa-copy"></i> Copy
            </button>
          </div>
          <pre><code class="language-${language}">${code}</code></pre>
        </div>`;
      });

      // Handle simple code blocks without language
      formatted = formatted.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');

      // Handle tables (basic support)
      formatted = this.formatTables(formatted);

      // Handle lists
      formatted = this.formatLists(formatted);

      return `<div class="copilot-message-text">${formatted}</div>`;
    }

    formatFileContextMessage(content) {
      const lines = content.split('\n');
      const filePath = lines[0].replace('[FILE CONTEXT] ', '').replace(':', '');
      const codeContent = lines.slice(1).join('\n').replace(/^```\n/, '').replace(/\n```$/, '');
      
      return `
        <div class="copilot-context-message">
          <div class="context-header">
            <i class="fa fa-file-code-o"></i>
            <span class="context-title">Added to Context: ${filePath}</span>
            <button class="context-toggle-btn" onclick="this.parentNode.parentNode.querySelector('.context-content').classList.toggle('collapsed')">
              <i class="fa fa-chevron-down"></i>
            </button>
          </div>
          <div class="context-content collapsed">
            <pre><code>${codeContent}</code></pre>
          </div>
        </div>
      `;
    }

    formatCodeExecutionMessage(content) {
      const lines = content.split('\n');
      const language = lines[0].replace('[CODE EXECUTION] ', '').replace(':', '');
      
      let codeSection = '';
      let outputSection = '';
      let inOutput = false;
      
      for (let i = 1; i < lines.length; i++) {
        if (lines[i].startsWith('Output:')) {
          inOutput = true;
          continue;
        }
        
        if (inOutput) {
          outputSection += lines[i] + '\n';
        } else {
          codeSection += lines[i] + '\n';
        }
      }
      
      return `
        <div class="copilot-execution-message">
          <div class="execution-header">
            <i class="fa fa-terminal"></i>
            <span class="execution-title">Code Execution: ${language}</span>
          </div>
          <div class="execution-code">
            <pre><code>${codeSection.replace(/^```.*\n/, '').replace(/\n```$/, '')}</code></pre>
          </div>
          <div class="execution-output">
            <strong>Output:</strong>
            <pre><code>${outputSection.replace(/^```\n/, '').replace(/\n```$/, '')}</code></pre>
          </div>
        </div>
      `;
    }

    formatTables(content) {
      // Basic table formatting (MD-style tables)
      return content.replace(/\|(.+)\|\n\|[-\s\|]+\|\n((\|.+\|\n?)+)/g, (match, header, separator, rows) => {
        const headerCells = header.split('|').map(cell => cell.trim()).filter(cell => cell);
        const rowData = rows.split('\n').filter(row => row.trim())
          .map(row => row.split('|').map(cell => cell.trim()).filter(cell => cell));
        
        let table = '<table class="copilot-table"><thead><tr>';
        headerCells.forEach(cell => {
          table += `<th>${cell}</th>`;
        });
        table += '</tr></thead><tbody>';
        
        rowData.forEach(row => {
          table += '<tr>';
          row.forEach(cell => {
            table += `<td>${cell}</td>`;
          });
          table += '</tr>';
        });
        
        table += '</tbody></table>';
        return table;
      });
    }

    formatLists(content) {
      // Handle unordered lists
      content = content.replace(/^[\s]*[-*+]\s+(.+)$/gm, '<li>$1</li>');
      content = content.replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>');
      
      // Handle ordered lists
      content = content.replace(/^\s*\d+\.\s+(.+)$/gm, '<li>$1</li>');
      content = content.replace(/(<li>.*<\/li>)/s, '<ol>$1</ol>');
      
      return content;
    }

    showLoading() {
      console.log('showLoading called, userPreferences:', this.userPreferences);
      this.isLoading = true;
      
      // Always try to show typing indicator first
      const typingEl = this.container.querySelector('#copilot-typing');
      console.log('Typing element found:', typingEl);
      
      if (typingEl) {
        typingEl.style.display = 'flex';
        this.scrollToBottom();
        console.log('Typing indicator should now be visible');
        return;
      }
      
      // Fallback to original loading if typing indicator not found
      const messagesContainer = this.container.querySelector('#copilot-messages');
      
      const loadingEl = document.createElement('div');
      loadingEl.className = 'copilot-message assistant';
      loadingEl.innerHTML = `
        <div class="copilot-message-avatar">
          <i class="fa fa-robot"></i>
        </div>
        <div class="copilot-loading">
          <span>Thinking</span>
          <div class="copilot-loading-dots">
            <div class="copilot-loading-dot"></div>
            <div class="copilot-loading-dot"></div>
            <div class="copilot-loading-dot"></div>
          </div>
        </div>
      `;
      loadingEl.id = 'copilot-loading-message';

      messagesContainer.appendChild(loadingEl);
      this.scrollToBottom();
    }

    hideLoading() {
      console.log('hideLoading called');
      this.isLoading = false;
      
      // Hide typing indicator
      const typingEl = this.container.querySelector('#copilot-typing');
      if (typingEl) {
        typingEl.style.display = 'none';
        console.log('Typing indicator hidden');
      }
      
      // Remove fallback loading message
      const loadingEl = this.container.querySelector('#copilot-loading-message');
      if (loadingEl) {
        loadingEl.remove();
        console.log('Loading message removed');
      }
    }

    async callCopilotAPI(message) {
      try {
        // Ensure we have an active chat session
        if (!this.currentSession) {
          await this.createChatSession();
        }
        
        // Send message to the AI via Frappe API
        const response = await frappe.call({
          method: 'copilot.api.chat.send_message',
          args: {
            session_name: this.currentSession,
            message: message
          }
        });
        
        this.hideLoading();
        
        if (response.message.success) {
          // Display execution logs first if they exist
          if (response.message.execution_logs && response.message.execution_logs.length > 0) {
            this.addExecutionLogs(response.message.execution_logs);
          }
          
          // Then display the assistant's response
          this.addMessage('assistant', response.message.response);
        } else {
          throw new Error(response.message.error || 'Unknown error occurred');
        }
        
      } catch (error) {
        console.error('Copilot API error:', error);
        this.hideLoading();
        this.addMessage('assistant', 'I apologize, but I encountered an error. Please try again later.');
        
        this.showNotification('Error connecting to Copilot service', 'error');
      }
    }

    clearChat() {
      this.showConfirmDialog(
        'Clear Chat History',
        'Are you sure you want to clear the chat history? This will start a new session.',
        async () => {
          try {
            // Clear current session and create a new one
            localStorage.removeItem('copilot_current_session');
            this.currentSession = null;
            this.messages = [];
            
            // Create new session
            await this.createChatSession();
            
            // Update UI
            const messagesContainer = this.container.querySelector('#copilot-messages');
            messagesContainer.innerHTML = this.renderEmptyState();
            this.attachEventListeners(); // Re-attach suggestion listeners
            
            // Show success message
            this.showNotification('New chat session started', 'success');
          } catch (error) {
            console.error('Error clearing chat:', error);
            this.showNotification('Failed to start new session', 'error');
          }
        }
      );
    }

    toggleSettings() {
      this.settingsVisible = !this.settingsVisible;
      const settingsPanel = this.container.querySelector('#copilot-settings');
      
      if (this.settingsVisible) {
        settingsPanel.classList.add('active');
      } else {
        settingsPanel.classList.remove('active');
      }
    }

    scrollToBottom() {
      const messagesContainer = this.container.querySelector('#copilot-messages');
      setTimeout(() => {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
      }, 100);
    }

    async createChatSession() {
      try {
        const response = await frappe.call({
          method: 'copilot.api.chat.create_chat_session',
          args: {
            title: `Chat Session - ${new Date().toLocaleString()}`
          }
        });
        
        this.currentSession = response.message;
        console.log('Created new chat session:', this.currentSession);
        
        // Save session to localStorage for persistence
        localStorage.setItem('copilot_current_session', this.currentSession);
        
        return this.currentSession;
      } catch (error) {
        console.error('Error creating chat session:', error);
        
        // Check if it's a configuration issue
        if (error.message && error.message.includes('No active Copilot configuration')) {
          this.showNotification('Please configure Copilot settings first. Go to Setup > Copilot Chat Configuration', 'error');
        } else {
          this.showNotification('Failed to create chat session', 'error');
        }
        throw error;
      }
    }

    async loadChatHistory() {
      try {
        // Try to get existing session from localStorage
        const savedSession = localStorage.getItem('copilot_current_session');
        
        if (savedSession) {
          // Verify session still exists and load its messages
          const response = await frappe.call({
            method: 'copilot.api.chat.get_chat_session',
            args: {
              session_name: savedSession
            }
          });
          
          if (response.message) {
            this.currentSession = savedSession;
            this.messages = response.message.messages || [];
            this.renderMessages();
            console.log('Loaded existing chat session:', this.currentSession);
            return;
          }
        }
        
        // No existing session or session not found, will create new one when needed
        console.log('No existing chat session found');
        
      } catch (error) {
        console.error('Error loading chat history:', error);
        // Clear invalid session
        localStorage.removeItem('copilot_current_session');
        this.currentSession = null;
      }
    }

    saveChatHistory() {
      // With API-based chat, history is automatically saved on the server
      // We just save the current session ID locally for persistence
      if (this.currentSession) {
        localStorage.setItem('copilot_current_session', this.currentSession);
      }
    }

    renderMessages() {
      const messagesContainer = this.container.querySelector('#copilot-messages');
      messagesContainer.innerHTML = '';
      
      if (this.messages.length === 0) {
        messagesContainer.innerHTML = this.renderEmptyState();
        this.attachEventListeners(); // Re-attach suggestion listeners
        return;
      }
      
      this.messages.forEach(message => {
        // Skip certain system messages from rendering (like initial system prompt)
        if (message.role === 'system' && !message.content.includes('[FILE CONTEXT]') && !message.content.includes('[CODE EXECUTION]')) {
          return;
        }
        
        const messageEl = document.createElement('div');
        messageEl.className = `copilot-message ${message.role}`;
        
        // Different avatars for different roles
        let avatar = '<i class="fa fa-robot"></i>';
        if (message.role === 'user') {
          avatar = frappe.session.user.charAt(0).toUpperCase();
        } else if (message.role === 'system') {
          avatar = '<i class="fa fa-cog"></i>';
        }
        
        messageEl.innerHTML = `
          <div class="copilot-message-avatar ${message.role}">
            ${avatar}
          </div>
          <div class="copilot-message-content">
            ${this.formatMessage(message.content, message.role)}
          </div>
        `;
        messagesContainer.appendChild(messageEl);
      });
      
      this.scrollToBottom();
    }

    addExecutionLogs(executionLogs) {
      console.log('Execution logs received:', executionLogs);
      console.log('Type of execution logs:', typeof executionLogs);
      console.log('Is array:', Array.isArray(executionLogs));
      
      if (!executionLogs) return;
      
      const messagesContainer = this.container.querySelector('#copilot-messages');
      
      // Create execution logs element
      const logsEl = document.createElement('div');
      logsEl.className = 'copilot-message system';
      
      logsEl.innerHTML = `
        <div class="copilot-message-avatar system">
          <i class="fa fa-cog"></i>
        </div>
        <div class="copilot-message-content">
          ${this.formatExecutionLogs(executionLogs)}
        </div>
      `;

      messagesContainer.appendChild(logsEl);
      this.scrollToBottom();
    }

    formatExecutionLogs(executionLogs) {
      console.log('formatExecutionLogs called with:', executionLogs, 'Type:', typeof executionLogs);
      
      // Handle different formats of execution logs
      let logs = [];
      
      try {
        if (Array.isArray(executionLogs)) {
          logs = executionLogs;
        } else if (typeof executionLogs === 'string') {
          logs = [executionLogs];
        } else if (typeof executionLogs === 'object' && executionLogs !== null) {
          // Handle case where executionLogs might be an object with nested logs
          if (executionLogs.execution_log) {
            logs = executionLogs.execution_log;
          } else {
            logs = Object.values(executionLogs).flat();
          }
        } else {
          console.warn('Unexpected executionLogs format:', executionLogs);
          return '<div class="execution-logs-error">Invalid execution logs format</div>';
        }
        
        // Ensure logs is an array
        if (!Array.isArray(logs)) {
          logs = [logs];
        }
        
        // Filter out any non-string values and convert to strings safely
        logs = logs.filter(log => log != null).map(log => {
          try {
            if (typeof log === 'string') {
              return log;
            } else if (typeof log === 'object') {
              return JSON.stringify(log, null, 2);
            } else {
              return String(log);
            }
          } catch (e) {
            console.warn('Error converting log to string:', log, e);
            return 'Invalid log entry';
          }
        });
        
        if (logs.length === 0) {
          return '';
        }
        
        let logsHtml = `
          <div class="copilot-execution-logs">
            <div class="execution-logs-header">
              <i class="fa fa-play-circle"></i>
              <span class="logs-title">Execution Details</span>
              <button class="logs-toggle-btn" onclick="this.parentNode.parentNode.querySelector('.execution-logs-content').classList.toggle('collapsed')">
                <i class="fa fa-chevron-down"></i>
              </button>
            </div>
            <div class="execution-logs-content">
        `;
        
        logs.forEach((log, index) => {
          try {
            const stepNumber = index + 1;
            let stepIcon = '<i class="fa fa-check-circle"></i>';
            let stepClass = 'success';
            
            const logStr = String(log || '');
            
            // Safely check for keywords
            const logLower = logStr.toLowerCase();
            if (logStr.includes('❌') || logLower.includes('error:') || logLower.includes('failed:')) {
              stepIcon = '<i class="fa fa-exclamation-circle"></i>';
              stepClass = 'error';
            } else if (logStr.includes('⚠️') || logLower.includes('warning:')) {
              stepIcon = '<i class="fa fa-warning"></i>';
              stepClass = 'warning';
            } else if (logStr.includes('🚀') || logLower.includes('starting')) {
              stepIcon = '<i class="fa fa-play-circle"></i>';
              stepClass = 'info';
            } else if (logStr.includes('✅') || logLower.includes('success')) {
              stepIcon = '<i class="fa fa-check-circle"></i>';
              stepClass = 'success';
            }
            
            logsHtml += `
              <div class="execution-step ${stepClass}">
                <div class="step-header">
                  <span class="step-number">${stepNumber}</span>
                  ${stepIcon}
                  <span class="step-text">${this.escapeHtml(logStr)}</span>
                </div>
              </div>
            `;
          } catch (e) {
            console.warn('Error processing log entry:', log, e);
            logsHtml += `
              <div class="execution-step error">
                <div class="step-header">
                  <span class="step-number">${index + 1}</span>
                  <i class="fa fa-exclamation-circle"></i>
                  <span class="step-text">Error processing log entry</span>
                </div>
              </div>
            `;
          }
        });
        
        logsHtml += `
            </div>
          </div>
        `;
        
        return logsHtml;
        
      } catch (e) {
        console.error('Error in formatExecutionLogs:', e);
        return '<div class="execution-logs-error">Error formatting execution logs</div>';
      }
    }

    escapeHtml(text) {
      const div = document.createElement('div');
      div.textContent = text;
      return div.innerHTML;
    }

    showNotification(message, type = 'info') {
      // Create notification element
      const notification = document.createElement('div');
      notification.className = `copilot-notification copilot-notification-${type}`;
      notification.innerHTML = `
        <div class="copilot-notification-content">
          <i class="fa fa-${type === 'success' ? 'check' : type === 'error' ? 'exclamation-triangle' : 'info'}"></i>
          <span>${message}</span>
        </div>
      `;
      
      // Add to top of container
      this.container.insertBefore(notification, this.container.firstChild);
      
      // Auto remove after 3 seconds
      setTimeout(() => {
        if (notification.parentNode) {
          notification.remove();
        }
      }, 3000);
    }

    showConfirmDialog(title, message, onConfirm, onCancel) {
      // Create confirmation dialog overlay
      const overlay = document.createElement('div');
      overlay.className = 'copilot-confirm-overlay';
      overlay.innerHTML = `
        <div class="copilot-confirm-dialog">
          <div class="copilot-confirm-header">
            <h4>${title}</h4>
          </div>
          <div class="copilot-confirm-body">
            <p>${message}</p>
          </div>
          <div class="copilot-confirm-actions">
            <button class="copilot-confirm-btn copilot-confirm-cancel">Cancel</button>
            <button class="copilot-confirm-btn copilot-confirm-confirm">Confirm</button>
          </div>
        </div>
      `;
      
      // Add event listeners
      overlay.querySelector('.copilot-confirm-cancel').addEventListener('click', () => {
        overlay.remove();
        if (onCancel) onCancel();
      });
      
      overlay.querySelector('.copilot-confirm-confirm').addEventListener('click', () => {
        overlay.remove();
        if (onConfirm) onConfirm();
      });
      
      // Close on overlay click
      overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
          overlay.remove();
          if (onCancel) onCancel();
        }
      });
      
      // Add to body
      document.body.appendChild(overlay);
      
      // Show with animation
      setTimeout(() => {
        overlay.classList.add('active');
      }, 10);
    }

    async loadAvailableConfigurations() {
      try {
        const response = await frappe.call({
          method: 'copilot.api.chat.get_available_configurations'
        });

        if (response.message) {
          this.updateConfigurationSelector(response.message);
        }
      } catch (error) {
        console.error('Error loading configurations:', error);
        this.showNotification('Failed to load AI configurations', 'error');
      }
    }

    updateConfigurationSelector(configurations) {
      const selector = this.container.querySelector('#copilot-provider-selector');
      const currentModelSpan = this.container.querySelector('#copilot-current-model');
      
      if (!selector) return;

      // Clear existing options
      selector.innerHTML = '';

      // Find active configuration
      let activeConfig = configurations.find(config => config.enabled);
      
      configurations.forEach(config => {
        const option = document.createElement('option');
        option.value = config.name;
        option.textContent = `${config.provider} - ${config.model}`;
        if (config.enabled) {
          option.selected = true;
        }
        selector.appendChild(option);
      });

      // Update current model display
      if (currentModelSpan && activeConfig) {
        currentModelSpan.innerHTML = `
          <span class="provider-badge ${activeConfig.provider.toLowerCase().replace(' ', '-')}">${activeConfig.provider}</span>
          ${activeConfig.model}
        `;
      }
    }

    async switchConfiguration(configName) {
      if (!configName) return;

      try {
        // Show loading state
        const statusSpan = this.container.querySelector('#copilot-connection-status');
        if (statusSpan) {
          statusSpan.innerHTML = '<i class="fa fa-spinner fa-spin"></i> Switching...';
        }

        const response = await frappe.call({
          method: 'copilot.api.chat.switch_configuration',
          args: {
            config_name: configName
          }
        });

        if (response.message.success) {
          // Update UI
          const currentModelSpan = this.container.querySelector('#copilot-current-model');
          if (currentModelSpan) {
            currentModelSpan.innerHTML = `
              <span class="provider-badge ${response.message.config.provider.toLowerCase().replace(' ', '-')}">${response.message.config.provider}</span>
              ${response.message.config.model}
            `;
          }

          // Update status
          if (statusSpan) {
            statusSpan.innerHTML = '<i class="fa fa-circle text-success"></i> Connected';
          }

          // Show success notification
          this.showNotification(response.message.message, 'success');

          // Clear current session to force new session with new config
          this.currentSession = null;
          localStorage.removeItem('copilot_current_session');

        } else {
          throw new Error(response.message.error || 'Failed to switch configuration');
        }

      } catch (error) {
        console.error('Error switching configuration:', error);
        
        // Reset status
        const statusSpan = this.container.querySelector('#copilot-connection-status');
        if (statusSpan) {
          statusSpan.innerHTML = '<i class="fa fa-circle text-danger"></i> Error';
        }

        this.showNotification('Failed to switch AI provider', 'error');
      }
    }

    async testConnection() {
      try {
        // Show loading state
        const statusSpan = this.container.querySelector('#copilot-connection-status');
        const testBtn = this.container.querySelector('#copilot-test-connection');
        
        if (statusSpan) {
          statusSpan.innerHTML = '<i class="fa fa-spinner fa-spin"></i> Testing...';
        }
        
        if (testBtn) {
          testBtn.disabled = true;
          testBtn.innerHTML = '<i class="fa fa-spinner fa-spin"></i> Testing...';
        }

        // Create a temporary session for testing
        const testSession = await this.createChatSession();
        
        // Send a simple test message
        const response = await frappe.call({
          method: 'copilot.api.chat.send_message',
          args: {
            session_name: testSession,
            message: 'Hello! This is a connection test. Please respond with "Connection successful!"'
          }
        });

        if (response.message.success) {
          // Update status
          if (statusSpan) {
            statusSpan.innerHTML = '<i class="fa fa-circle text-success"></i> Connected';
          }
          
          this.showNotification('Connection test successful!', 'success');
        } else {
          throw new Error(response.message.error || 'Connection test failed');
        }

      } catch (error) {
        console.error('Connection test failed:', error);
        
        // Update status
        const statusSpan = this.container.querySelector('#copilot-connection-status');
        if (statusSpan) {
          statusSpan.innerHTML = '<i class="fa fa-circle text-danger"></i> Error';
        }

        this.showNotification('Connection test failed', 'error');
      } finally {
        // Reset test button
        const testBtn = this.container.querySelector('#copilot-test-connection');
        if (testBtn) {
          testBtn.disabled = false;
          testBtn.innerHTML = '<i class="fa fa-plug"></i> Test Connection';
        }
      }
    }

    destroy() {
      if (this.container) {
        this.container.innerHTML = '';
      }
    }
  }

  // Custom modal class
  class CopilotModal {
    constructor() {
      this.isVisible = false;
      this.element = null;
      this.chatInstance = null;
    }

    create() {
      if (this.element) return;

      // Create modal overlay
      this.element = document.createElement('div');
      this.element.className = 'copilot-modal-overlay';
      this.element.innerHTML = `
        <div class="copilot-modal">
          <div class="copilot-modal-header">
            <h3 class="copilot-modal-title">
              <i class="fa fa-bug"></i>
              Bumble Bee
            </h3>
            <div class="copilot-modal-actions">
              <button class="copilot-action-btn" id="copilot-sessions-btn" title="Manage Chat Sessions">
                <i class="fa fa-comments"></i>
                Sessions
              </button>
              <button class="copilot-action-btn" id="copilot-context-btn" title="Manage Context">
                <i class="fa fa-files-o"></i>
                Context
              </button>
              <button class="copilot-action-btn" id="copilot-terminal-btn" title="Terminal">
                <i class="fa fa-terminal"></i>
                Terminal
              </button>
              <button class="copilot-action-btn" id="copilot-clear-btn">
                <i class="fa fa-trash"></i>
                Clear
              </button>
              <button class="copilot-action-btn" id="copilot-settings-btn">
                <i class="fa fa-cog"></i>
                Settings
              </button>
              <button class="copilot-modal-close">
                <i class="fa fa-times"></i>
              </button>
            </div>
          </div>
          <div class="copilot-modal-body">
            <div id="copilot-js-container"></div>
          </div>
        </div>
      `;

      // Add event listeners
      this.element.querySelector('.copilot-modal-close').addEventListener('click', () => this.hide());
      this.element.addEventListener('click', (e) => {
        if (e.target === this.element) this.hide();
      });

      // Add escape key listener
      this.escapeHandler = (e) => {
        if (e.key === 'Escape' && this.isVisible) {
          this.hide();
        }
      };
      document.addEventListener('keydown', this.escapeHandler);

      document.body.appendChild(this.element);
    }

    show() {
      console.log('Showing custom Copilot modal...');
      this.create();
      
      this.element.style.display = 'flex';
      this.isVisible = true;
      
      // Add active class with slight delay for animation
      setTimeout(() => {
        this.element.classList.add('active');
      }, 10);

      // Create chat instance
      setTimeout(() => {
        const container = document.getElementById('copilot-js-container');
        if (container && !this.chatInstance) {
          console.log('Creating chat instance in custom modal...');
          try {
            // Verify container is properly attached to DOM
            if (!container.parentNode) {
              throw new Error('Container is not attached to DOM');
            }
            
            this.chatInstance = new CopilotChat(container, {
              onClose: () => this.hide()
            });
            console.log('Chat instance created successfully');
          } catch (error) {
            console.error('Error creating chat instance:', error);
            container.innerHTML = `
              <div class="text-center" style="padding: 50px;">
                <i class="fa fa-exclamation-triangle fa-3x text-warning"></i>
                <h4>Error Loading Chat</h4>
                <p class="text-muted">Failed to initialize chat: ${error.message}</p>
                <p class="text-muted">Please refresh the page and try again.</p>
                <button class="btn btn-primary" onclick="location.reload()">Refresh Page</button>
              </div>
            `;
          }
        } else if (!container) {
          console.error('Chat container not found in DOM');
        }
      }, 200); // Increased delay to ensure DOM is ready
    }

    hide() {
      if (!this.isVisible) return;
      
      console.log('Hiding custom Copilot modal...');
      this.element.classList.remove('active');
      this.isVisible = false;
      
      setTimeout(() => {
        if (this.element) {
          this.element.style.display = 'none';
        }
      }, 300);

      // Destroy chat instance
      if (this.chatInstance) {
        this.chatInstance.destroy();
        this.chatInstance = null;
      }
    }

    destroy() {
      if (this.element) {
        this.element.remove();
        this.element = null;
      }
      if (this.chatInstance) {
        this.chatInstance.destroy();
        this.chatInstance = null;
      }
      if (this.escapeHandler) {
        document.removeEventListener('keydown', this.escapeHandler);
      }
      this.isVisible = false;
    }
  }

  // Global function to open Copilot modal
  window.openCopilotModal = function() {
    console.log('Opening custom Copilot modal...');
    
    // Create modal if not exists
    if (!copilotModal) {
      copilotModal = new CopilotModal();
    }

    // Show the modal
    copilotModal.show();
  };

  // Global reference for methods called from inline HTML
  window.copilotChat = null;

  // Global function to copy code to clipboard
  window.copyCodeToClipboard = function(code) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(code).then(() => {
        // Show a brief success indicator
        const btn = event.target.closest('.copy-code-btn');
        if (btn) {
          const originalText = btn.innerHTML;
          btn.innerHTML = '<i class="fa fa-check"></i> Copied';
          setTimeout(() => {
            btn.innerHTML = originalText;
          }, 2000);
        }
      }).catch(err => {
        console.error('Failed to copy code:', err);
      });
    } else {
      // Fallback for older browsers
      const textArea = document.createElement('textarea');
      textArea.value = code;
      document.body.appendChild(textArea);
      textArea.select();
      try {
        document.execCommand('copy');
        const btn = event.target.closest('.copy-code-btn');
        if (btn) {
          const originalText = btn.innerHTML;
          btn.innerHTML = '<i class="fa fa-check"></i> Copied';
          setTimeout(() => {
            btn.innerHTML = originalText;
          }, 2000);
        }
      } catch (err) {
        console.error('Failed to copy code:', err);
      } finally {
        document.body.removeChild(textArea);
      }
    }
  };

  // Create and mount Copilot button
  function mountCopilotButton() {
    console.log('Mounting Copilot button...');
    
    // Remove existing button if any
    const existingBtn = document.getElementById('copilot-chat-btn');
    if (existingBtn) {
      existingBtn.remove();
    }

    // Create button
    const button = document.createElement('button');
    button.id = 'copilot-chat-btn';
    button.className = 'btn copilot-btn';
    button.title = 'Bumble Bee Assistant - Ask me anything about Frappe! (Ctrl+Shift+C)';
    button.innerHTML = `
      <i class="fa fa-robot"></i>
      <span class="copilot-text">AI Assistant</span>
    `;
    
    // Add click handler
    button.addEventListener('click', function() {
      openCopilotModal();
    });

    // Add to navbar
    const navbar = document.querySelector('.navbar-nav.navbar-right');
    if (navbar) {
      const li = document.createElement('li');
      li.appendChild(button);
      navbar.appendChild(li);
      console.log('Copilot button mounted successfully');
    } else {
      console.warn('Navbar not found, trying alternative locations...');
      
      // Try alternative navbar locations
      const altNavbar = document.querySelector('.navbar-right') || 
                       document.querySelector('.nav.navbar-nav') ||
                       document.querySelector('.navbar');
      
      if (altNavbar) {
        const li = document.createElement('li');
        li.appendChild(button);
        altNavbar.appendChild(li);
        console.log('Copilot button mounted to alternative navbar location');
      } else {
        // Add as fixed button if no navbar found
        button.style.position = 'fixed';
        button.style.top = '20px';
        button.style.right = '20px';
        button.style.zIndex = '9999';
        document.body.appendChild(button);
        console.log('Copilot button mounted as fixed button');
      }
    }
  }

  // Keyboard shortcut
  document.addEventListener('keydown', function(e) {
    if (e.ctrlKey && e.shiftKey && e.key === 'C') {
      e.preventDefault();
      openCopilotModal();
    }
  });

  // Initialize when DOM is ready
  $(document).ready(function() {
    console.log('DOM ready, mounting Copilot app...');
    
    // Wait a bit for the page to fully load
    setTimeout(() => {
      mountCopilotButton();
    }, 1000);
  });

  // Re-mount on page navigation
  $(document).on('page-change', function() {
    console.log('Page changed, re-mounting Copilot app...');
    setTimeout(() => {
      mountCopilotButton();
    }, 500);
  });

  // Context Management Methods
  CopilotChat.prototype.toggleContextPanel = function() {
    const panel = this.container.querySelector('#copilot-context-panel');
    const isVisible = panel.style.display === 'block';
    panel.style.display = isVisible ? 'none' : 'block';
    
    // Close terminal panel if open
    if (!isVisible) {
      const terminalPanel = this.container.querySelector('#copilot-terminal-panel');
      terminalPanel.style.display = 'none';
    }
  };

  CopilotChat.prototype.switchContextTab = function(tabName) {
    const tabBtns = this.container.querySelectorAll('.copilot-tab-btn');
    const tabContents = this.container.querySelectorAll('.copilot-tab-content');
    
    // Remove active class from all tabs
    tabBtns.forEach(btn => btn.classList.remove('active'));
    tabContents.forEach(content => content.classList.remove('active'));
    
    // Add active class to selected tab
    const selectedBtn = this.container.querySelector(`[data-tab="${tabName}"]`);
    const selectedContent = this.container.querySelector(`#copilot-tab-${tabName}`);
    
    if (selectedBtn) selectedBtn.classList.add('active');
    if (selectedContent) selectedContent.classList.add('active');
  };

  CopilotChat.prototype.addFileToContext = async function() {
    const filePathInput = this.container.querySelector('#copilot-file-path');
    const filePath = filePathInput.value.trim();
    
    if (!filePath) return;
    
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.add_file_to_context',
        args: {
          session_name: this.currentSession,
          file_path: filePath
        }
      });
      
      if (response.message.success) {
        this.showNotification(`Added ${filePath} to context`, 'success');
        filePathInput.value = '';
        this.updateContextFilesList();
      } else {
        this.showNotification(response.message.error, 'error');
      }
    } catch (error) {
      console.error('Error adding file to context:', error);
      this.showNotification('Error adding file to context', 'error');
    }
  };

  CopilotChat.prototype.loadWorkspaceOverview = async function() {
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.get_workspace_overview'
      });
      
      if (response.message.success) {
        this.displayWorkspaceOverview(response.message);
      } else {
        this.showNotification(response.message.error, 'error');
      }
    } catch (error) {
      console.error('Error loading workspace overview:', error);
      this.showNotification('Error loading workspace overview', 'error');
    }
  };

  CopilotChat.prototype.displayWorkspaceOverview = function(data) {
    const contentDiv = this.container.querySelector('#copilot-workspace-content');
    
    const html = `
      <div class="copilot-workspace-summary">
        <h5>Workspace: ${data.workspace_path}</h5>
        <div class="copilot-workspace-stats">
          <div class="stat-item">
            <strong>Apps:</strong> ${data.installed_apps.length}
          </div>
          <div class="stat-item">
            <strong>Recent Files:</strong> ${data.recent_files.length}
          </div>
        </div>
        
        <div class="copilot-workspace-section">
          <h6>Installed Apps</h6>
          <div class="copilot-app-list">
            ${data.installed_apps.map(app => 
              `<span class="copilot-app-tag">${app}</span>`
            ).join('')}
          </div>
        </div>
        
        <div class="copilot-workspace-section">
          <h6>Recent Files</h6>
          <div class="copilot-file-list">
            ${data.recent_files.slice(0, 10).map(file => 
              `<div class="copilot-file-item" data-path="${file.path}">
                <i class="fa fa-file-o"></i>
                <span class="file-name">${file.name}</span>
                <span class="file-size">${this.formatFileSize(file.size)}</span>
              </div>`
            ).join('')}
          </div>
        </div>
      </div>
    `;
    
    contentDiv.innerHTML = html;
    
    // Add click handlers for files
    contentDiv.querySelectorAll('.copilot-file-item').forEach(item => {
      item.addEventListener('click', () => {
        this.addFileToContextFromPath(item.dataset.path);
      });
    });
  };

  CopilotChat.prototype.searchWorkspace = async function() {
    const searchInput = this.container.querySelector('#copilot-search-query');
    const query = searchInput.value.trim();
    
    if (!query) return;
    
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.search_workspace',
        args: {
          query: query,
          max_results: 20
        }
      });
      
      if (response.message.success) {
        this.displaySearchResults(response.message);
      } else {
        this.showNotification(response.message.error, 'error');
      }
    } catch (error) {
      console.error('Error searching workspace:', error);
      this.showNotification('Error searching workspace', 'error');
    }
  };

  CopilotChat.prototype.displaySearchResults = function(data) {
    const resultsDiv = this.container.querySelector('#copilot-search-results');
    
    if (!data.results || data.results.length === 0) {
      resultsDiv.innerHTML = '<p class="copilot-no-results">No results found</p>';
      return;
    }
    
    const html = `
      <div class="copilot-search-summary">
        Found ${data.total_results} results
      </div>
      <div class="copilot-search-list">
        ${data.results.map(result => 
          `<div class="copilot-search-item" data-path="${result.file_path}">
            <div class="search-item-header">
              <i class="fa fa-file-code-o"></i>
              <span class="file-path">${result.file_path}</span>
            </div>
            <div class="search-item-matches">
              ${result.matches.slice(0, 3).map(match => 
                `<div class="search-match">
                  <span class="line-number">Line ${match.line_number}:</span>
                  <code>${this.highlightSearchTerm(match.line_content, data.search_term)}</code>
                </div>`
              ).join('')}
            </div>
          </div>`
        ).join('')}
      </div>
    `;
    
    resultsDiv.innerHTML = html;
    
    // Add click handlers
    resultsDiv.querySelectorAll('.copilot-search-item').forEach(item => {
      item.addEventListener('click', () => {
        this.addFileToContextFromPath(item.dataset.path);
      });
    });
  };

  // Terminal Methods
  CopilotChat.prototype.toggleTerminalPanel = function() {
    const panel = this.container.querySelector('#copilot-terminal-panel');
    const isVisible = panel.style.display === 'block';
    panel.style.display = isVisible ? 'none' : 'block';
    
    // Close context panel if open
    if (!isVisible) {
      const contextPanel = this.container.querySelector('#copilot-context-panel');
      contextPanel.style.display = 'none';
    }
  };

  CopilotChat.prototype.executeTerminalCommand = async function() {
    const typeSelect = this.container.querySelector('#copilot-terminal-type');
    const commandInput = this.container.querySelector('#copilot-terminal-command');
    const outputDiv = this.container.querySelector('#copilot-terminal-output');
    
    const type = typeSelect.value;
    const command = commandInput.value.trim();
    
    if (!command) return;
    
    // Show loading state
    outputDiv.innerHTML = '<div class="copilot-terminal-loading">Executing...</div>';
    
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.execute_code_with_output',
        args: {
          session_name: this.currentSession,
          code: command,
          language: type
        }
      });
      
      if (response.message.success) {
        this.displayTerminalOutput(response.message);
        // Also add to chat context
        this.addMessage('system', `Executed ${type}: ${command}`);
      } else {
        outputDiv.innerHTML = `<div class="copilot-terminal-error">Error: ${response.message.error}</div>`;
      }
    } catch (error) {
      console.error('Error executing command:', error);
      outputDiv.innerHTML = `<div class="copilot-terminal-error">Error: ${error.message}</div>`;
    }
  };

  CopilotChat.prototype.displayTerminalOutput = function(data) {
    const outputDiv = this.container.querySelector('#copilot-terminal-output');
    
    let outputHtml = `
      <div class="copilot-terminal-result">
        <div class="terminal-command">
          <strong>${data.language}:</strong> ${data.code}
        </div>
    `;
    
    if (data.result) {
      if (data.language === 'shell') {
        outputHtml += `
          <div class="terminal-output">
            <div class="output-section">
              <strong>Return Code:</strong> ${data.result.return_code}
            </div>
        `;
        if (data.result.stdout) {
          outputHtml += `
            <div class="output-section">
              <strong>Output:</strong>
              <pre class="output-content">${data.result.stdout}</pre>
            </div>
          `;
        }
        if (data.result.stderr) {
          outputHtml += `
            <div class="output-section error">
              <strong>Error:</strong>
              <pre class="output-content">${data.result.stderr}</pre>
            </div>
          `;
        }
      } else {
        outputHtml += `
          <div class="output-section">
            <strong>Result:</strong>
            <pre><code>${JSON.stringify(data.result, null, 2)}</code></pre>
          </div>
        `;
      }
    }
    
    outputHtml += '</div></div>';
    outputDiv.innerHTML = outputHtml;
  };

  // Input Action Methods
  CopilotChat.prototype.showFileAttachDialog = function() {
    const dialog = frappe.msgprint({
      title: 'Attach File to Context',
      message: `
        <div class="file-attach-dialog">
          <label for="file-path-input">File Path:</label>
          <input type="text" id="file-path-input" class="form-control" placeholder="Enter file path...">
          <br>
          <button class="btn btn-primary" onclick="copilotChat.attachFileFromDialog()">Attach File</button>
        </div>
      `,
      indicator: 'blue'
    });
  };

  CopilotChat.prototype.attachFileFromDialog = async function() {
    const input = document.querySelector('#file-path-input');
    const filePath = input ? input.value.trim() : '';
    
    if (filePath) {
      await this.addFileToContextFromPath(filePath);
      frappe.hide_msgprint();
    }
  };

  CopilotChat.prototype.addFileToContextFromPath = async function(filePath) {
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.add_file_to_context',
        args: {
          session_name: this.currentSession,
          file_path: filePath
        }
      });
      
      if (response.message.success) {
        this.showNotification(`Added ${filePath} to context`, 'success');
        this.updateContextFilesList();
      } else {
        this.showNotification(response.message.error, 'error');
      }
    } catch (error) {
      console.error('Error adding file to context:', error);
      this.showNotification('Error adding file to context', 'error');
    }
  };

  CopilotChat.prototype.toggleCodeMode = function() {
    const input = this.container.querySelector('#copilot-input');
    const codeModeBtn = this.container.querySelector('#copilot-code-mode');
    
    if (input.classList.contains('code-mode')) {
      input.classList.remove('code-mode');
      codeModeBtn.classList.remove('active');
      input.placeholder = 'Ask me anything about Frappe, ERPNext, or your system...';
    } else {
      input.classList.add('code-mode');
      codeModeBtn.classList.add('active');
      input.placeholder = 'Enter Python code or shell commands to execute...';
    }
  };

  // Utility Methods
  CopilotChat.prototype.updateContextFilesList = function() {
    // This would be called to refresh the context files list
    // Implementation depends on how context is stored
  };

  CopilotChat.prototype.formatFileSize = function(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  CopilotChat.prototype.highlightSearchTerm = function(content, term) {
    const regex = new RegExp(`(${term})`, 'gi');
    return content.replace(regex, '<mark>$1</mark>');
  };

  // Database Methods
  CopilotChat.prototype.loadDatabaseTables = async function() {
    const tableListDiv = this.container.querySelector('#copilot-table-list');
    
    // Show loading state
    tableListDiv.innerHTML = '<div class="loading">Loading tables...</div>';
    
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.send_message',
        args: {
          session_name: this.currentSession,
          message: 'Get all database tables using get_all_tables tool',
          tool_request: true
        }
      });
      
      if (response.message.success) {
        // Parse the tool response to extract table data
        const toolResponse = response.message.response;
        if (toolResponse && toolResponse.includes('get_all_tables')) {
          // Try to extract JSON from the response
          try {
            const match = toolResponse.match(/\{.*"success":\s*true.*\}/s);
            if (match) {
              const tableData = JSON.parse(match[0]);
              this.displayTables(tableData);
              this.allTables = tableData; // Store for filtering
            }
          } catch (parseError) {
            console.error('Error parsing table data:', parseError);
            this.showNotification('Error parsing table data', 'error');
          }
        }
      } else {
        tableListDiv.innerHTML = '<div class="error">Error loading tables</div>';
      }
    } catch (error) {
      console.error('Error loading tables:', error);
      tableListDiv.innerHTML = '<div class="error">Error loading tables</div>';
    }
  };

  CopilotChat.prototype.displayTables = function(data) {
    const tableListDiv = this.container.querySelector('#copilot-table-list');
    
    if (!data.doctype_tables && !data.custom_tables && !data.system_tables) {
      tableListDiv.innerHTML = '<div class="no-data">No tables found</div>';
      return;
    }
    
    let html = `<div class="tables-summary">Total: ${data.total_tables} tables</div>`;
    
    // DocType tables
    if (data.doctype_tables && data.doctype_tables.length > 0) {
      html += `
        <div class="table-category">
          <h4>DocType Tables (${data.doctype_tables.length})</h4>
          <div class="table-items">
      `;
      data.doctype_tables.forEach(table => {
        html += `
          <div class="table-item" data-table="${table.table_name}" data-doctype="${table.doctype}">
            <div class="table-name">${table.doctype}</div>
            <div class="table-info">${table.module} ${table.is_single ? '(Single)' : ''}</div>
          </div>
        `;
      });
      html += '</div></div>';
    }
    
    // Custom tables
    if (data.custom_tables && data.custom_tables.length > 0) {
      html += `
        <div class="table-category">
          <h4>Custom Tables (${data.custom_tables.length})</h4>  
          <div class="table-items">
      `;
      data.custom_tables.forEach(table => {
        html += `
          <div class="table-item" data-table="${table.table_name}" data-doctype="${table.doctype}">
            <div class="table-name">${table.doctype}</div>
            <div class="table-info">Custom ${table.is_single ? '(Single)' : ''}</div>
          </div>
        `;
      });
      html += '</div></div>';
    }
    
    // System tables
    if (data.system_tables && data.system_tables.length > 0) {
      html += `
        <div class="table-category">
          <h4>System Tables (${data.system_tables.length})</h4>
          <div class="table-items">
      `;
      data.system_tables.forEach(table => {
        html += `
          <div class="table-item" data-table="${table.table_name}">
            <div class="table-name">${table.table_name}</div>
            <div class="table-info">System</div>
          </div>
        `;
      });
      html += '</div></div>';
    }
    
    tableListDiv.innerHTML = html;
    
    // Add click handlers to table items
    const tableItems = tableListDiv.querySelectorAll('.table-item');
    tableItems.forEach(item => {
      item.addEventListener('click', () => {
        const tableName = item.dataset.table;
        const doctype = item.dataset.doctype;
        this.loadTableDetails(tableName, doctype);
      });
    });
  };

  CopilotChat.prototype.filterTables = function(searchTerm) {
    if (!this.allTables) return;
    
    if (!searchTerm) {
      this.displayTables(this.allTables);
      return;
    }
    
    const filtered = {
      total_tables: 0,
      doctype_tables: [],
      custom_tables: [],
      system_tables: []
    };
    
    const term = searchTerm.toLowerCase();
    
    // Filter DocType tables
    if (this.allTables.doctype_tables) {
      filtered.doctype_tables = this.allTables.doctype_tables.filter(table => 
        table.doctype.toLowerCase().includes(term) ||
        table.module.toLowerCase().includes(term)
      );
    }
    
    // Filter custom tables
    if (this.allTables.custom_tables) {
      filtered.custom_tables = this.allTables.custom_tables.filter(table =>
        table.doctype.toLowerCase().includes(term) ||
        table.module.toLowerCase().includes(term)
      );
    }
    
    // Filter system tables
    if (this.allTables.system_tables) {
      filtered.system_tables = this.allTables.system_tables.filter(table =>
        table.table_name.toLowerCase().includes(term)
      );
    }
    
    filtered.total_tables = filtered.doctype_tables.length + 
                           filtered.custom_tables.length + 
                           filtered.system_tables.length;
    
    this.displayTables(filtered);
  };

  CopilotChat.prototype.loadTableDetails = async function(tableName, doctype) {
    const detailsDiv = this.container.querySelector('#copilot-table-details');
    
    // Show loading state
    detailsDiv.innerHTML = '<div class="loading">Loading table details...</div>';
    
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.send_message',
        args: {
          session_name: this.currentSession,
          message: `Describe table ${tableName} using describe_table tool`,
          tool_request: true
        }
      });
      
      if (response.message.success) {
        // Parse the tool response
        const toolResponse = response.message.response;
        try {
          const match = toolResponse.match(/\{.*"success":\s*true.*\}/s);
          if (match) {
            const tableDetails = JSON.parse(match[0]);
            this.displayTableDetails(tableDetails, tableName);
          }
        } catch (parseError) {
          console.error('Error parsing table details:', parseError);
          detailsDiv.innerHTML = '<div class="error">Error parsing table details</div>';
        }
      } else {
        detailsDiv.innerHTML = '<div class="error">Error loading table details</div>';
      }
    } catch (error) {
      console.error('Error loading table details:', error);
      detailsDiv.innerHTML = '<div class="error">Error loading table details</div>';
    }
  };

  CopilotChat.prototype.displayTableDetails = function(data, tableName) {
    const detailsDiv = this.container.querySelector('#copilot-table-details');
    
    let html = `
      <div class="table-details-header">
        <h3>${tableName}</h3>
        <div class="table-stats">Rows: ${data.row_count || 0}</div>
      </div>
    `;
    
    // Show columns
    if (data.columns && data.columns.length > 0) {
      html += `
        <div class="table-section">
          <h4>Columns (${data.columns.length})</h4>
          <div class="columns-list">
      `;
      data.columns.forEach(col => {
        html += `
          <div class="column-item">
            <div class="column-name">${col.Field}</div>
            <div class="column-type">${col.Type}</div>
            <div class="column-attrs">
              ${col.Null === 'NO' ? 'NOT NULL' : ''}
              ${col.Key === 'PRI' ? 'PRIMARY' : ''}
              ${col.Key === 'UNI' ? 'UNIQUE' : ''}
              ${col.Default ? `DEFAULT: ${col.Default}` : ''}
            </div>
          </div>
        `;
      });
      html += '</div></div>';
    }
    
    // Show DocType fields if available
    if (data.doctype_info && data.doctype_info.fields) {
      html += `
        <div class="table-section">
          <h4>DocType Fields</h4>
          <div class="doctype-fields">
      `;
      data.doctype_info.fields.slice(0, 10).forEach(field => {
        html += `
          <div class="field-item">
            <div class="field-name">${field.fieldname}</div>
            <div class="field-label">${field.label || ''}</div>
            <div class="field-type">${field.fieldtype}</div>
          </div>
        `;
      });
      if (data.doctype_info.fields.length > 10) {
        html += `<div class="more-fields">... and ${data.doctype_info.fields.length - 10} more fields</div>`;
      }
      html += '</div></div>';
    }
    
    // Add action buttons
    html += `
      <div class="table-actions">
        <button class="copilot-btn-primary" onclick="copilotChat.queryTableData('${tableName}')">
          Preview Data
        </button>
        <button class="copilot-btn-secondary" onclick="copilotChat.addTableToContext('${tableName}')">
          Add to Context
        </button>
      </div>
    `;
    
    detailsDiv.innerHTML = html;
  };

  CopilotChat.prototype.queryTableData = async function(tableName) {
    const detailsDiv = this.container.querySelector('#copilot-table-details');
    
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.send_message',
        args: {
          session_name: this.currentSession,
          message: `Query first 10 rows from table ${tableName} using query_table_data tool`,
          tool_request: true
        }
      });
      
      if (response.message.success) {
        // Add data preview to the existing details
        const dataPreviewDiv = document.createElement('div');
        dataPreviewDiv.className = 'table-data-preview';
        dataPreviewDiv.innerHTML = '<h4>Data Preview</h4><div class="loading">Loading data...</div>';
        detailsDiv.appendChild(dataPreviewDiv);
        
        // Parse the tool response
        const toolResponse = response.message.response;
        try {
          const match = toolResponse.match(/\{.*"success":\s*true.*\}/s);
          if (match) {
            const queryResult = JSON.parse(match[0]);
            this.displayTableData(queryResult, dataPreviewDiv);
          }
        } catch (parseError) {
          dataPreviewDiv.innerHTML = '<h4>Data Preview</h4><div class="error">Error parsing data</div>';
        }
      }
    } catch (error) {
      console.error('Error querying table data:', error);
    }
  };

  CopilotChat.prototype.displayTableData = function(data, container) {
    if (!data.data || data.data.length === 0) {
      container.innerHTML = '<h4>Data Preview</h4><div class="no-data">No data found</div>';
      return;
    }
    
    const rows = data.data;
    const columns = Object.keys(rows[0]);
    
    let html = `
      <h4>Data Preview (${data.row_count} rows)</h4>
      <div class="data-table-wrapper">
        <table class="data-table">
          <thead>
            <tr>
    `;
    
    columns.forEach(col => {
      html += `<th>${col}</th>`;
    });
    html += '</tr></thead><tbody>';
    
    rows.forEach(row => {
      html += '<tr>';
      columns.forEach(col => {
        const value = row[col] || '';
        const displayValue = typeof value === 'string' && value.length > 50 
          ? value.substring(0, 50) + '...' 
          : value;
        html += `<td>${displayValue}</td>`;
      });
      html += '</tr>';
    });
    
    html += '</tbody></table></div>';
    container.innerHTML = html;
  };

  CopilotChat.prototype.addTableToContext = function(tableName) {
    this.addMessage('system', `Added table ${tableName} to context for analysis`);
    this.showNotification(`Table ${tableName} added to context`, 'success');
  };

  CopilotChat.prototype.loadDatabaseStats = async function() {
    try {
      const response = await frappe.call({
        method: 'copilot.api.chat.send_message',
        args: {
          session_name: this.currentSession,
          message: 'Get database statistics using get_database_statistics tool',
          tool_request: true
        }
      });
      
      if (response.message.success) {
        // Parse and display in a dialog or notification
        const toolResponse = response.message.response;
        try {
          const match = toolResponse.match(/\{.*"success":\s*true.*\}/s);
          if (match) {
            const statsData = JSON.parse(match[0]);
            this.displayDatabaseStats(statsData);
          }
        } catch (parseError) {
          this.showNotification('Error parsing database statistics', 'error');
        }
      }
    } catch (error) {
      console.error('Error loading database stats:', error);
      this.showNotification('Error loading database statistics', 'error');
    }
  };

  CopilotChat.prototype.displayDatabaseStats = function(data) {
    const stats = data.database || {};
    const userStats = data.user_stats || {};
    const doctypeStats = data.doctype_stats || {};
    
    const message = `
**Database Statistics:**
- Database: ${stats.name}
- Size: ${stats.size_mb} MB
- Total Users: ${userStats.total_users} (${userStats.active_users} active)
- Total DocTypes: ${doctypeStats.total_doctypes} (${doctypeStats.custom_doctypes} custom)
- Child Tables: ${doctypeStats.child_tables}
    `;
    
    this.addMessage('system', message);
    this.showNotification('Database statistics loaded', 'success');
  };

  // Session Management Methods
  CopilotChat.prototype.createNewSession = async function() {
    try {
      this.sessionCounter++;
      const sessionName = `Chat ${this.sessionCounter}`;
      
      // Create session in backend
      const response = await frappe.call({
        method: 'copilot.api.chat.create_chat_session',
        args: {
          title: sessionName
        }
      });
      
      if (response.message) {
        const sessionId = response.message;
        
        const newSession = {
          id: sessionId,
          name: sessionName,
          messages: [],
          createdAt: new Date(),
          updatedAt: new Date()
        };
        
        this.chatSessions.set(sessionId, newSession);
        this.switchToSession(sessionId);
        
        // Only update UI elements if they exist
        try {
          this.updateSessionsList();
          this.showNotification(`Created new chat: ${sessionName}`, 'success');
        } catch (error) {
          console.error('Error updating UI after session creation:', error);
        }
        
        return sessionId;
      }
    } catch (error) {
      console.error('Error creating new session:', error);
      // Fallback to local session
      this.sessionCounter++;
      const sessionId = `local_session_${Date.now()}_${this.sessionCounter}`;
      const sessionName = `Chat ${this.sessionCounter}`;
      
      const newSession = {
        id: sessionId,
        name: sessionName,
        messages: [],
        createdAt: new Date(),
        updatedAt: new Date()
      };
      
      this.chatSessions.set(sessionId, newSession);
      this.switchToSession(sessionId);
      
      try {
        this.updateSessionsList();
        this.showNotification(`Created new chat: ${sessionName} (local)`, 'warning');
      } catch (error) {
        console.error('Error updating UI after fallback session creation:', error);
      }
      
      return sessionId;
    }
  };

  CopilotChat.prototype.switchToSession = function(sessionId) {
    if (this.currentSession) {
      // Save current session messages
      const currentSessionData = this.chatSessions.get(this.currentSession);
      if (currentSessionData) {
        currentSessionData.messages = [...this.messages];
        currentSessionData.updatedAt = new Date();
        this.chatSessions.set(this.currentSession, currentSessionData);
      }
    }
    
    this.currentSession = sessionId;
    const sessionData = this.chatSessions.get(sessionId);
    
    if (sessionData) {
      this.messages = [...sessionData.messages];
      this.renderMessages();
      this.updateCurrentSessionDisplay(sessionData.name);
      this.saveChatHistory();
    }
  };

  CopilotChat.prototype.deleteSession = async function(sessionId) {
    if (this.chatSessions.size <= 1) {
      this.showNotification('Cannot delete the last remaining chat session', 'warning');
      return;
    }
    
    const sessionData = this.chatSessions.get(sessionId);
    if (!sessionData) return;
    
    const confirmDelete = confirm(`Are you sure you want to delete "${sessionData.name}"?`);
    if (!confirmDelete) return;
    
    this.chatSessions.delete(sessionId);
    
    // If we deleted the current session, switch to another one
    if (this.currentSession === sessionId) {
      const remainingSessions = Array.from(this.chatSessions.keys());
      if (remainingSessions.length > 0) {
        this.switchToSession(remainingSessions[0]);
      } else {
        // Create a new session if no sessions remain
        await this.createNewSession();
      }
    }
    
    this.updateSessionsList();
    this.showNotification(`Deleted chat: ${sessionData.name}`, 'success');
  };

  CopilotChat.prototype.renameSession = function(sessionId, newName) {
    const sessionData = this.chatSessions.get(sessionId);
    if (!sessionData) return;
    
    sessionData.name = newName;
    sessionData.updatedAt = new Date();
    this.chatSessions.set(sessionId, sessionData);
    
    if (this.currentSession === sessionId) {
      this.updateCurrentSessionDisplay(newName);
    }
    
    this.updateSessionsList();
    this.saveChatHistory();
  };

  CopilotChat.prototype.toggleSessionsPanel = function() {
    const panel = this.container.querySelector('#copilot-sessions-panel');
    const isVisible = panel.style.display === 'block';
    panel.style.display = isVisible ? 'none' : 'block';
    
    if (!isVisible) {
      this.updateSessionsList();
      // Close other panels
      this.container.querySelector('#copilot-context-panel').style.display = 'none';
      this.container.querySelector('#copilot-terminal-panel').style.display = 'none';
    }
  };

  CopilotChat.prototype.attachSessionPanelListeners = function() {
    const closeSessionsBtn = this.container.querySelector('#copilot-close-sessions');
    const newSessionBtn = this.container.querySelector('#copilot-new-session');
    const exportSessionsBtn = this.container.querySelector('#copilot-export-sessions');
    
    if (closeSessionsBtn) {
      closeSessionsBtn.addEventListener('click', () => {
        this.container.querySelector('#copilot-sessions-panel').style.display = 'none';
      });
    }
    
    if (newSessionBtn) {
      newSessionBtn.addEventListener('click', async () => {
        await this.createNewSession();
      });
    }
    
    if (exportSessionsBtn) {
      exportSessionsBtn.addEventListener('click', () => {
        this.exportSessions();
      });
    }
  };

  CopilotChat.prototype.updateSessionsList = function() {
    const sessionsList = this.container.querySelector('#copilot-sessions-list');
    if (!sessionsList) return;
    
    const sessions = Array.from(this.chatSessions.entries())
      .sort((a, b) => b[1].updatedAt - a[1].updatedAt);
    
    const html = sessions.map(([sessionId, sessionData]) => {
      const isActive = sessionId === this.currentSession;
      const messageCount = sessionData.messages.length;
      const lastUpdate = this.formatRelativeTime(sessionData.updatedAt);
      
      return `
        <div class="copilot-session-item ${isActive ? 'active' : ''}" data-session-id="${sessionId}">
          <div class="session-item-header">
            <div class="session-name" data-session-id="${sessionId}">${sessionData.name}</div>
            <div class="session-actions">
              <button class="session-action-btn session-rename-btn" data-session-id="${sessionId}" title="Rename">
                <i class="fa fa-edit"></i>
              </button>
              <button class="session-action-btn session-delete-btn" data-session-id="${sessionId}" title="Delete">
                <i class="fa fa-trash"></i>
              </button>
            </div>
          </div>
          <div class="session-item-meta">
            <span class="session-message-count">${messageCount} messages</span>
            <span class="session-last-update">${lastUpdate}</span>
          </div>
        </div>
      `;
    }).join('');
    
    sessionsList.innerHTML = html;
    
    // Add event listeners for session items
    sessionsList.querySelectorAll('.session-name').forEach(nameEl => {
      nameEl.addEventListener('click', (e) => {
        const sessionId = e.target.getAttribute('data-session-id');
        this.switchToSession(sessionId);
        this.toggleSessionsPanel(); // Close panel after switching
      });
    });
    
    sessionsList.querySelectorAll('.session-rename-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const sessionId = e.target.closest('[data-session-id]').getAttribute('data-session-id');
        this.showRenameDialog(sessionId);
      });
    });
    
    sessionsList.querySelectorAll('.session-delete-btn').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        e.stopPropagation();
        const sessionId = e.target.closest('[data-session-id]').getAttribute('data-session-id');
        await this.deleteSession(sessionId);
      });
    });
  };

  CopilotChat.prototype.updateCurrentSessionDisplay = function(sessionName) {
    try {
      if (!this.container) {
        console.warn('Container not available for updating session display');
        return;
      }
      
      const currentSessionEl = this.container.querySelector('#copilot-current-session');
      if (currentSessionEl && sessionName) {
        currentSessionEl.textContent = sessionName;
        console.log(`Updated session display to: ${sessionName}`);
      } else {
        console.warn('Session display element not found or no session name provided');
      }
    } catch (error) {
      console.error('Error updating session display:', error);
    }
  };

  CopilotChat.prototype.showRenameDialog = function(sessionId) {
    const sessionData = this.chatSessions.get(sessionId);
    if (!sessionData) return;
    
    const newName = prompt('Enter new name for this chat:', sessionData.name);
    if (newName && newName.trim() && newName.trim() !== sessionData.name) {
      this.renameSession(sessionId, newName.trim());
    }
  };

  CopilotChat.prototype.exportSessions = function() {
    const sessionsData = Array.from(this.chatSessions.entries()).map(([sessionId, sessionData]) => ({
      id: sessionId,
      name: sessionData.name,
      messages: sessionData.messages,
      createdAt: sessionData.createdAt,
      updatedAt: sessionData.updatedAt
    }));
    
    const exportData = {
      exportedAt: new Date(),
      totalSessions: sessionsData.length,
      sessions: sessionsData
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    
    const a = document.createElement('a');
    a.href = url;
    a.download = `copilot-chat-sessions-${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    this.showNotification('Chat sessions exported successfully', 'success');
  };

  CopilotChat.prototype.formatRelativeTime = function(date) {
    const now = new Date();
    const diff = now - date;
    const minutes = Math.floor(diff / (1000 * 60));
    const hours = Math.floor(diff / (1000 * 60 * 60));
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    
    if (minutes < 1) return 'just now';
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    return `${days}d ago`;
  };

  // Override loadChatHistory to load sessions
  const originalLoadChatHistory = CopilotChat.prototype.loadChatHistory;
  CopilotChat.prototype.loadChatHistory = async function() {
    console.log('Loading chat sessions...');
    try {
      // First try to load backend sessions
      try {
        console.log('Attempting to load backend sessions...');
        const backendResponse = await frappe.call({
          method: 'copilot.api.chat.get_chat_sessions'
        });
        
        if (backendResponse.message && backendResponse.message.length > 0) {
          console.log(`Found ${backendResponse.message.length} backend sessions`);
          this.chatSessions.clear();
          this.sessionCounter = 0;
          
          for (const backendSession of backendResponse.message) {
            const sessionData = {
              id: backendSession.name,
              name: backendSession.session_title,
              messages: [], // Will load messages when session is selected
              createdAt: new Date(backendSession.created_on),
              updatedAt: new Date(backendSession.last_updated)
            };
            
            this.chatSessions.set(backendSession.name, sessionData);
            this.sessionCounter++;
          }
          
          // Set the most recent session as current
          if (this.chatSessions.size > 0) {
            const sessions = Array.from(this.chatSessions.entries())
              .sort((a, b) => b[1].updatedAt - a[1].updatedAt);
            this.currentSession = sessions[0][0];
            
            // Load messages for current session
            try {
              const sessionResponse = await frappe.call({
                method: 'copilot.api.chat.get_chat_session',
                args: { session_name: this.currentSession }
              });
              
              if (sessionResponse.message && sessionResponse.message.messages) {
                this.messages = sessionResponse.message.messages.map(msg => ({
                  role: msg.role,
                  content: msg.content,
                  timestamp: msg.timestamp
                }));
                
                // Update session data
                const currentSessionData = this.chatSessions.get(this.currentSession);
                currentSessionData.messages = [...this.messages];
                this.chatSessions.set(this.currentSession, currentSessionData);
              }
            } catch (msgError) {
              console.warn('Could not load messages for current session:', msgError);
            }
            
            setTimeout(() => {
              try {
                const currentSessionData = this.chatSessions.get(this.currentSession);
                if (currentSessionData && this.container) {
                  this.updateCurrentSessionDisplay(currentSessionData.name);
                }
              } catch (displayError) {
                console.warn('Error updating session display:', displayError);
              }
            }, 200);
          }
          
          // Save to localStorage for offline access
          this.saveChatHistory();
          
          console.log('Backend sessions loaded successfully');
        } else {
          console.log('No backend sessions found');
        }
      } catch (backendError) {
        console.log('Backend sessions not available, trying localStorage:', backendError.message);
      }
      
      // If no backend sessions, try localStorage
      if (this.chatSessions.size === 0) {
        const saved = localStorage.getItem('copilot_chat_sessions');
        if (saved) {
          console.log('Found saved sessions data');
          const sessionsData = JSON.parse(saved);
          
          // Validate the data structure
          if (!sessionsData || typeof sessionsData !== 'object') {
            throw new Error('Invalid sessions data structure');
          }
          
          // Restore sessions
          this.chatSessions.clear();
          if (sessionsData.sessions && Array.isArray(sessionsData.sessions)) {
            console.log(`Restoring ${sessionsData.sessions.length} sessions`);
            sessionsData.sessions.forEach(sessionData => {
              // Validate session data
              if (sessionData && sessionData.id && sessionData.name) {
                try {
                  sessionData.createdAt = new Date(sessionData.createdAt);
                  sessionData.updatedAt = new Date(sessionData.updatedAt);
                  sessionData.messages = sessionData.messages || [];
                  this.chatSessions.set(sessionData.id, sessionData);
                  console.log(`Restored session: ${sessionData.name}`);
                } catch (dateError) {
                  console.warn('Error parsing session dates, using current date:', dateError);
                  sessionData.createdAt = new Date();
                  sessionData.updatedAt = new Date();
                  sessionData.messages = sessionData.messages || [];
                  this.chatSessions.set(sessionData.id, sessionData);
                }
              } else {
                console.warn('Skipping invalid session data:', sessionData);
              }
            });
          }
          
          this.sessionCounter = sessionsData.sessionCounter || this.chatSessions.size;
          
          // Set current session
          if (sessionsData.currentSession && this.chatSessions.has(sessionsData.currentSession)) {
            this.currentSession = sessionsData.currentSession;
            const currentSessionData = this.chatSessions.get(this.currentSession);
            this.messages = [...(currentSessionData.messages || [])];
            console.log(`Set current session: ${currentSessionData.name} with ${this.messages.length} messages`);
            
            // Only update display if the UI is rendered and container exists
            setTimeout(() => {
              try {
                if (currentSessionData.name && this.container) {
                  this.updateCurrentSessionDisplay(currentSessionData.name);
                }
              } catch (displayError) {
                console.warn('Error updating session display:', displayError);
              }
            }, 200);
          }
        } else {
          console.log('No saved sessions found');
        }
      }
      
      // Create first session if none loaded
      if (this.chatSessions.size === 0) {
        console.log('Creating first session');
        await this.createFirstSession();
      }
      
      // Only render messages if container exists
      if (this.container && this.container.querySelector('#copilot-messages')) {
        this.renderMessages();
      } else {
        console.log('Container not ready for rendering messages, deferring...');
        setTimeout(() => {
          if (this.container && this.container.querySelector('#copilot-messages')) {
            this.renderMessages();
          }
        }, 300);
      }
      
      console.log('Chat sessions loaded successfully');
    } catch (error) {
      console.error('Error loading chat history:', error);
      // Clear corrupted data and start fresh
      localStorage.removeItem('copilot_chat_sessions');
      this.chatSessions.clear();
      await this.createFirstSession();
      
      // Only render if container is ready
      if (this.container && this.container.querySelector('#copilot-messages')) {
        this.renderMessages();
      }
    }
  };

  // Helper method to create the first session
  CopilotChat.prototype.createFirstSession = async function() {
    console.log('Creating first session...');
    try {
      this.sessionCounter = 1;
      const sessionName = 'Chat 1';
      
      // Create session in backend
      const response = await frappe.call({
        method: 'copilot.api.chat.create_chat_session',
        args: {
          title: sessionName
        }
      });
      
      if (response.message) {
        const sessionId = response.message;
        
        const newSession = {
          id: sessionId,
          name: sessionName,
          messages: [],
          createdAt: new Date(),
          updatedAt: new Date()
        };
        
        this.chatSessions.set(sessionId, newSession);
        this.currentSession = sessionId;
        this.messages = [];
        
        console.log(`Created first session: ${sessionName} (${sessionId})`);
        
        setTimeout(() => {
          try {
            if (this.container) {
              this.updateCurrentSessionDisplay(sessionName);
            }
          } catch (error) {
            console.warn('Error updating session display after creating first session:', error);
          }
        }, 200);
        
        this.saveChatHistory();
      }
    } catch (error) {
      console.error('Error creating first session:', error);
      // Fallback to local session for now
      this.sessionCounter = 1;
      const sessionId = `local_session_${Date.now()}_1`;
      const sessionName = 'Chat 1';
      
      const newSession = {
        id: sessionId,
        name: sessionName,
        messages: [],
        createdAt: new Date(),
        updatedAt: new Date()
      };
      
      this.chatSessions.set(sessionId, newSession);
      this.currentSession = sessionId;
      this.messages = [];
      
      console.log(`Created fallback session: ${sessionName} (${sessionId})`);
      
      setTimeout(() => {
        try {
          if (this.container) {
            this.updateCurrentSessionDisplay(sessionName);
          }
        } catch (error) {
          console.warn('Error updating session display after creating fallback session:', error);
        }
      }, 200);
    }
  };

  // Override saveChatHistory to save sessions
  const originalSaveChatHistory = CopilotChat.prototype.saveChatHistory;
  CopilotChat.prototype.saveChatHistory = function() {
    try {
      // Update current session before saving
      if (this.currentSession) {
        const currentSessionData = this.chatSessions.get(this.currentSession);
        if (currentSessionData) {
          currentSessionData.messages = [...this.messages];
          currentSessionData.updatedAt = new Date();
          this.chatSessions.set(this.currentSession, currentSessionData);
        }
      }
      
      const sessionsData = {
        currentSession: this.currentSession,
        sessionCounter: this.sessionCounter,
        sessions: Array.from(this.chatSessions.values())
      };
      
      localStorage.setItem('copilot_chat_sessions', JSON.stringify(sessionsData));
    } catch (error) {
      console.error('Error saving chat sessions:', error);
    }
  };

  // Override clearChat to only clear current session
  const originalClearChat = CopilotChat.prototype.clearChat;
  CopilotChat.prototype.clearChat = function() {
    if (confirm('Clear all messages in this chat session?')) {
      this.messages = [];
      this.renderMessages();
      this.saveChatHistory();
      this.showNotification('Chat session cleared', 'success');
    }
  };

  // Enhanced Methods for Modern AI Assistant Features
  
  // Voice input functionality
  CopilotChat.prototype.toggleVoiceInput = function() {
    if (!this.voiceRecognition) {
      this.showToast('Voice recognition not supported', 'error');
      return;
    }

    if (this.isRecording) {
      this.voiceRecognition.stop();
    } else {
      this.voiceRecognition.start();
    }
  };

  CopilotChat.prototype.updateVoiceButton = function() {
    const voiceBtn = this.container.querySelector('#copilot-voice-btn');
    if (voiceBtn) {
      const icon = voiceBtn.querySelector('i');
      if (this.isRecording) {
        icon.className = 'fa fa-stop';
        voiceBtn.classList.add('recording');
        voiceBtn.title = 'Stop Recording';
      } else {
        icon.className = 'fa fa-microphone';
        voiceBtn.classList.remove('recording');
        voiceBtn.title = 'Voice Input';
      }
    }
  };

  // Settings panel functionality
  CopilotChat.prototype.switchSettingsTab = function(tabName) {
    // Remove active class from all tabs and content
    this.container.querySelectorAll('.copilot-settings-tab').forEach(tab => {
      tab.classList.remove('active');
    });
    this.container.querySelectorAll('.copilot-settings-tab-content').forEach(content => {
      content.classList.remove('active');
    });

    // Add active class to selected tab and content
    const selectedTab = this.container.querySelector(`[data-tab="${tabName}"]`);
    const selectedContent = this.container.querySelector(`#copilot-settings-${tabName}`);
    
    if (selectedTab && selectedContent) {
      selectedTab.classList.add('active');
      selectedContent.classList.add('active');
    }
  };

  // Theme management
  CopilotChat.prototype.changeTheme = function(theme) {
    this.userPreferences.theme = theme;
    this.currentTheme = theme;
    this.saveUserPreferences();
    
    // Apply theme to the modal container
    const modal = this.container.closest('.copilot-modal');
    if (modal) {
      modal.className = modal.className.replace(/theme-\w+/, '');
      modal.classList.add(`theme-${theme}`);
    }
    
    this.showToast(`Theme changed to ${theme}`, 'success');
  };

  // Animation controls
  CopilotChat.prototype.toggleAnimations = function(enabled) {
    this.userPreferences.animations = enabled;
    this.saveUserPreferences();
    
    const modal = this.container.closest('.copilot-modal');
    if (modal) {
      if (enabled) {
        modal.classList.remove('no-animations');
      } else {
        modal.classList.add('no-animations');
      }
    }
    
    this.showToast(`Animations ${enabled ? 'enabled' : 'disabled'}`, 'info');
  };

  // Typing indicator controls
  CopilotChat.prototype.toggleTypingIndicator = function(enabled) {
    this.userPreferences.showTyping = enabled;
    this.saveUserPreferences();
    this.showToast(`Typing indicator ${enabled ? 'enabled' : 'disabled'}`, 'info');
  };

  CopilotChat.prototype.showTypingIndicator = function() {
    // Show typing indicator by default, only hide if explicitly disabled
    const showTyping = this.userPreferences && this.userPreferences.showTyping !== false;
    if (!showTyping) return;
    
    const typingEl = this.container.querySelector('#copilot-typing');
    if (typingEl) {
      typingEl.style.display = 'flex';
      this.scrollToBottom();
    }
  };

  CopilotChat.prototype.hideTypingIndicator = function() {
    const typingEl = this.container.querySelector('#copilot-typing');
    if (typingEl) {
      typingEl.style.display = 'none';
    }
  };

  // Smart suggestions
  CopilotChat.prototype.toggleSmartSuggestions = function(enabled) {
    this.userPreferences.autoSuggest = enabled;
    this.saveUserPreferences();
    this.showToast(`Smart suggestions ${enabled ? 'enabled' : 'disabled'}`, 'info');
  };

  // Voice settings
  CopilotChat.prototype.toggleVoiceInputSetting = function(enabled) {
    this.userPreferences.voiceEnabled = enabled;
    this.options.voiceInput = enabled;
    this.saveUserPreferences();
    
    const voiceBtn = this.container.querySelector('#copilot-voice-btn');
    if (voiceBtn) {
      voiceBtn.style.display = enabled ? 'block' : 'none';
    }
    
    this.showToast(`Voice input ${enabled ? 'enabled' : 'disabled'}`, 'info');
  };

  CopilotChat.prototype.changeVoiceLanguage = function(lang) {
    if (this.voiceRecognition) {
      this.voiceRecognition.lang = lang;
    }
    this.userPreferences.voiceLang = lang;
    this.saveUserPreferences();
    this.showToast(`Voice language changed to ${lang}`, 'info');
  };

  CopilotChat.prototype.toggleTTS = function(enabled) {
    this.userPreferences.ttsEnabled = enabled;
    this.saveUserPreferences();
    this.showToast(`Text-to-speech ${enabled ? 'enabled' : 'disabled'}`, 'info');
  };

  // Enhanced message display with typing animation
  CopilotChat.prototype.addMessageWithTyping = function(role, content) {
    if (role === 'assistant' && this.userPreferences.showTyping) {
      this.showTypingIndicator();
      
      // Simulate typing delay
      setTimeout(() => {
        this.hideTypingIndicator();
        this.addMessage(role, content);
        
        // Read aloud if TTS is enabled
        if (this.userPreferences.ttsEnabled && this.speechSynthesis) {
          this.speakText(content);
        }
      }, 1500);
    } else {
      this.addMessage(role, content);
    }
  };

  // Text-to-speech functionality
  CopilotChat.prototype.speakText = function(text) {
    if (!this.speechSynthesis || !this.userPreferences.ttsEnabled) return;
    
    // Cancel any ongoing speech
    this.speechSynthesis.cancel();
    
    // Create utterance
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.8;
    utterance.pitch = 1;
    utterance.volume = 0.8;
    
    this.speechSynthesis.speak(utterance);
  };

  // Toast notifications
  CopilotChat.prototype.showToast = function(message, type = 'info') {
    // Create toast container if it doesn't exist
    let toastContainer = document.querySelector('.copilot-toast-container');
    if (!toastContainer) {
      toastContainer = document.createElement('div');
      toastContainer.className = 'copilot-toast-container';
      document.body.appendChild(toastContainer);
    }

    // Create toast element
    const toast = document.createElement('div');
    toast.className = `copilot-toast copilot-toast-${type}`;
    toast.innerHTML = `
      <div class="copilot-toast-content">
        <i class="fa fa-${this.getToastIcon(type)}"></i>
        <span>${message}</span>
      </div>
    `;

    toastContainer.appendChild(toast);

    // Animate in
    setTimeout(() => toast.classList.add('show'), 100);

    // Auto remove
    setTimeout(() => {
      toast.classList.remove('show');
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  };

  CopilotChat.prototype.getToastIcon = function(type) {
    const icons = {
      success: 'check-circle',
      error: 'exclamation-circle',
      warning: 'warning',
      info: 'info-circle'
    };
    return icons[type] || 'info-circle';
  };

  // Override addMessage to use enhanced version
  const originalAddMessage = CopilotChat.prototype.addMessage;
  CopilotChat.prototype.addMessage = function(role, content) {
    // Call original method
    originalAddMessage.call(this, role, content);
    
    // Add enhanced features
    if (role === 'assistant' && this.userPreferences.ttsEnabled && this.speechSynthesis) {
      // Add a small delay to avoid overlapping with typing animation
      setTimeout(() => {
        this.speakText(content);
      }, 500);
    }
  };

})();
