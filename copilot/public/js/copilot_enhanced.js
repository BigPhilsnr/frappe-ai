/**
 * Enhanced Copilot Chat - Modern AI Assistant Interface
 * Advanced features, smooth animations, comprehensive functionality
 */

class EnhancedCopilotChat {
    constructor() {
        this.isOpen = false;
        this.currentSession = null;
        this.sessions = [];
        this.messages = [];
        this.isLoading = false;
        this.isGenerating = false;
        this.messageHistory = [];
        this.currentMessageIndex = -1;
        this.suggestions = [];
        this.searchContext = [];
        this.activeFilters = new Set();
        this.favorites = new Set();
        this.shortcuts = new Map();
        this.settings = {
            theme: 'auto',
            fontSize: 'medium',
            animations: true,
            sounds: false,
            autoscroll: true,
            suggestions: true,
            quickActions: true,
            keyboardShortcuts: true
        };
        
        // Advanced features
        this.contextPanel = null;
        this.terminal = null;
        this.databaseExplorer = null;
        this.fileExplorer = null;
        this.codeEditor = null;
        this.notebook = null;
        
        // Real-time features
        this.typingIndicator = null;
        this.onlineUsers = new Set();
        this.collaborationMode = false;
        
        // Voice features
        this.speechRecognition = null;
        this.speechSynthesis = null;
        this.voiceEnabled = false;
        
        // Initialize the chat system
        this.init();
    }

    /**
     * Initialize the enhanced copilot chat system
     */
    async init() {
        try {
            await this.loadSettings();
            await this.loadSessions();
            this.setupEventListeners();
            this.setupKeyboardShortcuts();
            this.initializeVoiceFeatures();
            this.setupPerformanceMonitoring();
            this.checkBrowserCompatibility();
            
            console.log('Enhanced Copilot Chat initialized successfully');
        } catch (error) {
            console.error('Failed to initialize Enhanced Copilot Chat:', error);
            this.showNotification('Failed to initialize chat system', 'error');
        }
    }

    /**
     * Load user settings from storage
     */
    async loadSettings() {
        try {
            const savedSettings = localStorage.getItem('copilot_enhanced_settings');
            if (savedSettings) {
                this.settings = { ...this.settings, ...JSON.parse(savedSettings) };
            }
            this.applySettings();
        } catch (error) {
            console.error('Failed to load settings:', error);
        }
    }

    /**
     * Apply current settings to the interface
     */
    applySettings() {
        const root = document.documentElement;
        
        // Apply theme
        if (this.settings.theme !== 'auto') {
            root.setAttribute('data-theme', this.settings.theme);
        }
        
        // Apply font size
        root.setAttribute('data-font-size', this.settings.fontSize);
        
        // Apply animations preference
        if (!this.settings.animations) {
            root.style.setProperty('--copilot-transition-fast', '0ms');
            root.style.setProperty('--copilot-transition-base', '0ms');
            root.style.setProperty('--copilot-transition-slow', '0ms');
        }
    }

    /**
     * Save current settings to storage
     */
    saveSettings() {
        try {
            localStorage.setItem('copilot_enhanced_settings', JSON.stringify(this.settings));
            this.showNotification('Settings saved successfully', 'success');
        } catch (error) {
            console.error('Failed to save settings:', error);
            this.showNotification('Failed to save settings', 'error');
        }
    }

    /**
     * Load chat sessions from storage
     */
    async loadSessions() {
        try {
            const savedSessions = localStorage.getItem('copilot_enhanced_sessions');
            if (savedSessions) {
                this.sessions = JSON.parse(savedSessions);
            }
            
            // Load current session if available
            const currentSessionId = localStorage.getItem('copilot_current_session');
            if (currentSessionId) {
                this.currentSession = this.sessions.find(s => s.id === currentSessionId);
                if (this.currentSession) {
                    this.messages = this.currentSession.messages || [];
                }
            }
        } catch (error) {
            console.error('Failed to load sessions:', error);
        }
    }

    /**
     * Save sessions to storage
     */
    saveSessions() {
        try {
            localStorage.setItem('copilot_enhanced_sessions', JSON.stringify(this.sessions));
            if (this.currentSession) {
                localStorage.setItem('copilot_current_session', this.currentSession.id);
            }
        } catch (error) {
            console.error('Failed to save sessions:', error);
        }
    }

    /**
     * Create and show the enhanced chat interface
     */
    show() {
        if (this.isOpen) return;
        
        this.createChatInterface();
        this.isOpen = true;
        
        // Add entrance animation
        requestAnimationFrame(() => {
            const overlay = document.querySelector('.copilot-modal-overlay');
            if (overlay) {
                overlay.classList.add('active');
            }
        });
        
        // Focus on input field
        setTimeout(() => {
            const input = document.querySelector('.copilot-input-field');
            if (input) input.focus();
        }, 300);
    }

    /**
     * Hide the chat interface
     */
    hide() {
        if (!this.isOpen) return;
        
        const overlay = document.querySelector('.copilot-modal-overlay');
        if (overlay) {
            overlay.classList.remove('active');
            setTimeout(() => {
                overlay.remove();
                this.isOpen = false;
            }, 300);
        }
    }

    /**
     * Create the main chat interface HTML
     */
    createChatInterface() {
        const existingOverlay = document.querySelector('.copilot-modal-overlay');
        if (existingOverlay) {
            existingOverlay.remove();
        }

        const overlay = document.createElement('div');
        overlay.className = 'copilot-modal-overlay';
        overlay.innerHTML = this.getChatHTML();

        document.body.appendChild(overlay);
        this.setupChatEventListeners();
        this.renderMessages();
        this.updateSessionInfo();
    }

    /**
     * Generate the main chat interface HTML
     */
    getChatHTML() {
        return `
            <div class="copilot-modal">
                <div class="copilot-modal-header">
                    <h2 class="copilot-modal-title">
                        <i class="fa fa-robot"></i>
                        Enhanced AI Copilot
                    </h2>
                    <div class="copilot-modal-actions">
                        <button class="copilot-action-btn" onclick="copilotChat.toggleContextPanel()">
                            <i class="fa fa-layers"></i>
                            <span>Context</span>
                        </button>
                        <button class="copilot-action-btn" onclick="copilotChat.toggleTerminal()">
                            <i class="fa fa-terminal"></i>
                            <span>Terminal</span>
                        </button>
                        <button class="copilot-action-btn" onclick="copilotChat.toggleDatabase()">
                            <i class="fa fa-database"></i>
                            <span>Database</span>
                        </button>
                        <button class="copilot-action-btn" onclick="copilotChat.toggleSettings()">
                            <i class="fa fa-cog"></i>
                            <span>Settings</span>
                        </button>
                        <button class="copilot-action-btn" onclick="copilotChat.toggleVoice()">
                            <i class="fa fa-microphone${this.voiceEnabled ? ' text-primary' : ''}"></i>
                            <span>Voice</span>
                        </button>
                    </div>
                    <button class="copilot-modal-close" onclick="copilotChat.hide()">
                        <i class="fa fa-times"></i>
                    </button>
                </div>
                <div class="copilot-modal-body">
                    <div class="copilot-chat-container">
                        <div class="copilot-chat-header">
                            <div class="copilot-chat-title-section">
                                <h3 class="copilot-chat-title">
                                    <i class="fa fa-comments"></i>
                                    AI Assistant
                                </h3>
                                <div class="copilot-session-info">
                                    ${this.getSessionInfo()}
                                </div>
                            </div>
                            <div class="copilot-chat-actions">
                                <button class="copilot-action-btn" onclick="copilotChat.newSession()">
                                    <i class="fa fa-plus"></i>
                                    <span>New Chat</span>
                                </button>
                                <button class="copilot-action-btn" onclick="copilotChat.showSessions()">
                                    <i class="fa fa-history"></i>
                                    <span>History</span>
                                </button>
                                <button class="copilot-action-btn" onclick="copilotChat.exportChat()">
                                    <i class="fa fa-download"></i>
                                    <span>Export</span>
                                </button>
                                <button class="copilot-action-btn" onclick="copilotChat.clearChat()">
                                    <i class="fa fa-trash"></i>
                                    <span>Clear</span>
                                </button>
                            </div>
                        </div>
                        <div class="copilot-chat-messages" id="copilot-messages">
                            ${this.getMessagesHTML()}
                        </div>
                        <div class="copilot-chat-input">
                            <div class="copilot-input-container">
                                <textarea 
                                    class="copilot-input-field" 
                                    id="copilot-input"
                                    placeholder="Ask me anything... (Ctrl+Enter to send, ↑↓ for history)"
                                    rows="1"
                                ></textarea>
                                <button class="copilot-send-btn" id="copilot-send" onclick="copilotChat.sendMessage()">
                                    <i class="fa fa-paper-plane"></i>
                                </button>
                            </div>
                            ${this.getSuggestionsHTML()}
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    /**
     * Get session information display
     */
    getSessionInfo() {
        if (this.currentSession) {
            const messageCount = this.currentSession.messages ? this.currentSession.messages.length : 0;
            return `Session: ${this.currentSession.name} • ${messageCount} messages`;
        }
        return 'New Session';
    }

    /**
     * Get messages HTML content
     */
    getMessagesHTML() {
        if (this.messages.length === 0) {
            return this.getEmptyStateHTML();
        }
        
        return this.messages.map(message => this.getMessageHTML(message)).join('');
    }

    /**
     * Get empty state HTML
     */
    getEmptyStateHTML() {
        return `
            <div class="copilot-empty-state">
                <div class="copilot-empty-icon">
                    <i class="fa fa-robot"></i>
                </div>
                <h3 class="copilot-empty-title">Welcome to Enhanced AI Copilot</h3>
                <p class="copilot-empty-subtitle">
                    Your intelligent coding assistant with advanced features including terminal access, 
                    database integration, context awareness, and voice support.
                </p>
                <div class="copilot-suggestions">
                    <div class="copilot-suggestion" onclick="copilotChat.sendSuggestion('Explain this codebase structure')">
                        📂 Analyze codebase
                    </div>
                    <div class="copilot-suggestion" onclick="copilotChat.sendSuggestion('Show me the database schema')">
                        🗄️ Database schema
                    </div>
                    <div class="copilot-suggestion" onclick="copilotChat.sendSuggestion('Help me debug an issue')">
                        🐛 Debug assistance
                    </div>
                    <div class="copilot-suggestion" onclick="copilotChat.sendSuggestion('Generate API documentation')">
                        📖 Generate docs
                    </div>
                    <div class="copilot-suggestion" onclick="copilotChat.sendSuggestion('Review my code quality')">
                        ⭐ Code review
                    </div>
                    <div class="copilot-suggestion" onclick="copilotChat.sendSuggestion('Create unit tests')">
                        🧪 Unit tests
                    </div>
                </div>
            </div>
        `;
    }

    /**
     * Get individual message HTML
     */
    getMessageHTML(message) {
        const timestamp = new Date(message.timestamp).toLocaleTimeString();
        const messageClass = `copilot-message ${message.role}`;
        
        return `
            <div class="${messageClass}" data-message-id="${message.id}">
                <div class="copilot-message-avatar">
                    ${this.getAvatarIcon(message.role)}
                </div>
                <div class="copilot-message-content">
                    ${this.formatMessageContent(message.content)}
                    <div class="copilot-message-meta">
                        <span class="copilot-message-time">${timestamp}</span>
                        ${this.getMessageActions(message)}
                    </div>
                </div>
            </div>
        `;
    }

    /**
     * Get avatar icon for message role
     */
    getAvatarIcon(role) {
        const icons = {
            user: '<i class="fa fa-user"></i>',
            assistant: '<i class="fa fa-robot"></i>',
            system: '<i class="fa fa-cog"></i>'
        };
        return icons[role] || icons.system;
    }

    /**
     * Format message content with markdown support
     */
    formatMessageContent(content) {
        if (!content) return '';
        
        // Basic markdown support
        let formatted = content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
            .replace(/\n/g, '<br>');
        
        return formatted;
    }

    /**
     * Get message action buttons
     */
    getMessageActions(message) {
        return `
            <div class="copilot-message-actions">
                <button class="copilot-action-btn" onclick="copilotChat.copyMessage('${message.id}')">
                    <i class="fa fa-copy"></i>
                </button>
                <button class="copilot-action-btn" onclick="copilotChat.editMessage('${message.id}')">
                    <i class="fa fa-edit"></i>
                </button>
                <button class="copilot-action-btn" onclick="copilotChat.deleteMessage('${message.id}')">
                    <i class="fa fa-trash"></i>
                </button>
            </div>
        `;
    }

    /**
     * Get suggestions HTML
     */
    getSuggestionsHTML() {
        if (!this.settings.suggestions || this.suggestions.length === 0) {
            return '';
        }
        
        return `
            <div class="copilot-quick-suggestions">
                ${this.suggestions.map(suggestion => 
                    `<div class="copilot-suggestion" onclick="copilotChat.sendSuggestion('${suggestion}')">
                        ${suggestion}
                    </div>`
                ).join('')}
            </div>
        `;
    }

    /**
     * Setup event listeners for the chat interface
     */
    setupChatEventListeners() {
        const input = document.getElementById('copilot-input');
        const sendBtn = document.getElementById('copilot-send');
        const overlay = document.querySelector('.copilot-modal-overlay');

        // Input field event listeners
        if (input) {
            input.addEventListener('input', this.handleInputChange.bind(this));
            input.addEventListener('keydown', this.handleInputKeydown.bind(this));
            input.addEventListener('paste', this.handleInputPaste.bind(this));
        }

        // Send button
        if (sendBtn) {
            sendBtn.addEventListener('click', this.sendMessage.bind(this));
        }

        // Overlay click to close
        if (overlay) {
            overlay.addEventListener('click', (e) => {
                if (e.target === overlay) {
                    this.hide();
                }
            });
        }

        // Auto-resize textarea
        this.setupAutoResize();
    }

    /**
     * Setup keyboard shortcuts
     */
    setupKeyboardShortcuts() {
        if (!this.settings.keyboardShortcuts) return;

        document.addEventListener('keydown', (e) => {
            // Global shortcuts
            if (e.ctrlKey || e.metaKey) {
                switch (e.key) {
                    case 'k':
                        e.preventDefault();
                        this.show();
                        break;
                    case 'Escape':
                        e.preventDefault();
                        this.hide();
                        break;
                }
            }

            // Chat-specific shortcuts (when chat is open)
            if (this.isOpen) {
                if (e.ctrlKey || e.metaKey) {
                    switch (e.key) {
                        case 'Enter':
                            e.preventDefault();
                            this.sendMessage();
                            break;
                        case 'n':
                            e.preventDefault();
                            this.newSession();
                            break;
                        case 'h':
                            e.preventDefault();
                            this.showSessions();
                            break;
                        case 'e':
                            e.preventDefault();
                            this.exportChat();
                            break;
                    }
                }
            }
        });
    }

    /**
     * Handle input field changes
     */
    handleInputChange(e) {
        const input = e.target;
        
        // Auto-resize
        this.resizeTextarea(input);
        
        // Update suggestions
        this.updateSuggestions(input.value);
        
        // Show typing indicator (for collaboration)
        if (this.collaborationMode) {
            this.showTypingIndicator();
        }
    }

    /**
     * Handle input field keydown events
     */
    handleInputKeydown(e) {
        const input = e.target;
        
        // Handle Enter key
        if (e.key === 'Enter') {
            if (e.ctrlKey || e.metaKey) {
                e.preventDefault();
                this.sendMessage();
            } else if (!e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        }
        
        // Handle arrow keys for message history
        if (e.key === 'ArrowUp') {
            e.preventDefault();
            this.navigateMessageHistory('up');
        } else if (e.key === 'ArrowDown') {
            e.preventDefault();
            this.navigateMessageHistory('down');
        }
        
        // Handle Tab key for autocomplete
        if (e.key === 'Tab') {
            e.preventDefault();
            this.handleTabComplete(input);
        }
    }

    /**
     * Handle paste events
     */
    handleInputPaste(e) {
        const items = e.clipboardData.items;
        
        for (let item of items) {
            if (item.type.indexOf('image') !== -1) {
                e.preventDefault();
                const file = item.getAsFile();
                this.handleImageUpload(file);
                break;
            }
        }
    }

    /**
     * Setup auto-resize for textarea
     */
    setupAutoResize() {
        const textarea = document.getElementById('copilot-input');
        if (textarea) {
            textarea.style.height = 'auto';
            textarea.style.height = Math.min(textarea.scrollHeight, 160) + 'px';
        }
    }

    /**
     * Resize textarea based on content
     */
    resizeTextarea(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 160) + 'px';
    }

    /**
     * Send a message
     */
    async sendMessage(text = null) {
        const input = document.getElementById('copilot-input');
        const message = text || (input ? input.value.trim() : '');
        
        if (!message || this.isLoading) return;
        
        // Clear input
        if (input) {
            input.value = '';
            this.resizeTextarea(input);
        }
        
        // Add to message history
        this.messageHistory.unshift(message);
        this.currentMessageIndex = -1;
        
        // Create user message
        const userMessage = {
            id: this.generateId(),
            role: 'user',
            content: message,
            timestamp: new Date().toISOString()
        };
        
        // Add message to chat
        this.addMessage(userMessage);
        
        // Show loading indicator
        this.showLoading();
        
        try {
            // Send to API
            const response = await this.callAPI(message);
            
            // Hide loading
            this.hideLoading();
            
            // Add assistant response
            const assistantMessage = {
                id: this.generateId(),
                role: 'assistant',
                content: response,
                timestamp: new Date().toISOString()
            };
            
            this.addMessage(assistantMessage);
            
            // Update suggestions
            this.updateSuggestions();
            
            // Save session
            this.saveCurrentSession();
            
        } catch (error) {
            this.hideLoading();
            this.showError('Failed to get response from AI assistant');
            console.error('API call failed:', error);
        }
    }

    /**
     * Add a message to the chat
     */
    addMessage(message) {
        this.messages.push(message);
        this.renderNewMessage(message);
        this.scrollToBottom();
    }

    /**
     * Render a new message in the chat
     */
    renderNewMessage(message) {
        const messagesContainer = document.getElementById('copilot-messages');
        if (!messagesContainer) return;
        
        // Remove empty state if present
        const emptyState = messagesContainer.querySelector('.copilot-empty-state');
        if (emptyState) {
            emptyState.remove();
        }
        
        // Create message element
        const messageElement = document.createElement('div');
        messageElement.innerHTML = this.getMessageHTML(message);
        messageElement.className = 'copilot-message-wrapper';
        
        // Add with animation
        messagesContainer.appendChild(messageElement.firstElementChild);
    }

    /**
     * Render all messages
     */
    renderMessages() {
        const messagesContainer = document.getElementById('copilot-messages');
        if (!messagesContainer) return;
        
        messagesContainer.innerHTML = this.getMessagesHTML();
        this.scrollToBottom();
    }

    /**
     * Show loading indicator
     */
    showLoading() {
        this.isLoading = true;
        const messagesContainer = document.getElementById('copilot-messages');
        if (!messagesContainer) return;
        
        const loadingElement = document.createElement('div');
        loadingElement.className = 'copilot-loading';
        loadingElement.id = 'copilot-loading';
        loadingElement.innerHTML = `
            <div class="copilot-message-avatar">
                <i class="fa fa-robot"></i>
            </div>
            <span>AI is thinking</span>
            <div class="copilot-loading-dots">
                <div class="copilot-loading-dot"></div>
                <div class="copilot-loading-dot"></div>
                <div class="copilot-loading-dot"></div>
            </div>
        `;
        
        messagesContainer.appendChild(loadingElement);
        this.scrollToBottom();
    }

    /**
     * Hide loading indicator
     */
    hideLoading() {
        this.isLoading = false;
        const loadingElement = document.getElementById('copilot-loading');
        if (loadingElement) {
            loadingElement.remove();
        }
    }

    /**
     * Scroll to bottom of messages
     */
    scrollToBottom() {
        if (!this.settings.autoscroll) return;
        
        const messagesContainer = document.getElementById('copilot-messages');
        if (messagesContainer) {
            setTimeout(() => {
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }, 100);
        }
    }

    /**
     * Call the API to get AI response
     */
    async callAPI(message) {
        try {
            const response = await fetch('/api/method/copilot.api.chat.send_message', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Frappe-CSRF-Token': frappe.csrf_token
                },
                body: JSON.stringify({
                    message: message,
                    context: this.getContext(),
                    session_id: this.currentSession?.id,
                    model: this.settings.model || 'claude-sonnet-4',
                    temperature: this.settings.temperature || 0.7
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const data = await response.json();
            
            if (data.message && data.message.message) {
                return data.message.message;
            } else {
                throw new Error('Invalid response format');
            }
        } catch (error) {
            console.error('API call failed:', error);
            throw error;
        }
    }

    /**
     * Get context for the AI
     */
    getContext() {
        const context = {
            current_doctype: cur_frm ? cur_frm.doctype : null,
            current_page: frappe.get_route_str(),
            user: frappe.session.user,
            workspace: this.getWorkspaceContext(),
            recent_messages: this.messages.slice(-10)
        };
        
        // Add additional context from panels
        if (this.contextPanel) {
            context.additional = this.contextPanel.getContext();
        }
        
        return context;
    }

    /**
     * Get workspace context
     */
    getWorkspaceContext() {
        return {
            route: frappe.get_route(),
            current_form: cur_frm ? {
                doctype: cur_frm.doctype,
                name: cur_frm.docname,
                fields: Object.keys(cur_frm.fields_dict)
            } : null,
            recent_docs: frappe.boot.user_info?.recent_documents || []
        };
    }

    /**
     * Create a new chat session
     */
    newSession() {
        const session = {
            id: this.generateId(),
            name: `Chat ${new Date().toLocaleDateString()}`,
            created: new Date().toISOString(),
            messages: [],
            context: this.getWorkspaceContext()
        };
        
        this.currentSession = session;
        this.sessions.unshift(session);
        this.messages = [];
        
        this.renderMessages();
        this.updateSessionInfo();
        this.saveSessions();
        
        this.showNotification('New chat session created', 'success');
    }

    /**
     * Save current session
     */
    saveCurrentSession() {
        if (!this.currentSession) {
            this.newSession();
            return;
        }
        
        this.currentSession.messages = [...this.messages];
        this.currentSession.updated = new Date().toISOString();
        
        // Update session in sessions array
        const index = this.sessions.findIndex(s => s.id === this.currentSession.id);
        if (index >= 0) {
            this.sessions[index] = this.currentSession;
        } else {
            this.sessions.unshift(this.currentSession);
        }
        
        this.saveSessions();
    }

    /**
     * Clear current chat
     */
    clearChat() {
        if (confirm('Are you sure you want to clear this chat?')) {
            this.messages = [];
            if (this.currentSession) {
                this.currentSession.messages = [];
            }
            this.renderMessages();
            this.saveSessions();
            this.showNotification('Chat cleared', 'success');
        }
    }

    /**
     * Export current chat
     */
    exportChat() {
        const data = {
            session: this.currentSession,
            messages: this.messages,
            exported: new Date().toISOString()
        };
        
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = `copilot-chat-${Date.now()}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        this.showNotification('Chat exported successfully', 'success');
    }

    /**
     * Show sessions history
     */
    showSessions() {
        // Implementation for sessions management modal
        console.log('Showing sessions:', this.sessions);
    }

    /**
     * Update session info display
     */
    updateSessionInfo() {
        const sessionInfo = document.querySelector('.copilot-session-info');
        if (sessionInfo) {
            sessionInfo.textContent = this.getSessionInfo();
        }
    }

    /**
     * Generate unique ID
     */
    generateId() {
        return Date.now().toString(36) + Math.random().toString(36).substr(2);
    }

    /**
     * Show notification
     */
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `copilot-notification ${type}`;
        notification.innerHTML = `
            <div class="copilot-notification-content">
                <i class="fa fa-${type === 'success' ? 'check' : type === 'error' ? 'exclamation-triangle' : 'info'}"></i>
                <span>${message}</span>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }

    /**
     * Show error message
     */
    showError(message) {
        this.showNotification(message, 'error');
    }

    /**
     * Send a suggestion
     */
    sendSuggestion(suggestion) {
        this.sendMessage(suggestion);
    }

    /**
     * Navigate message history
     */
    navigateMessageHistory(direction) {
        const input = document.getElementById('copilot-input');
        if (!input || this.messageHistory.length === 0) return;
        
        if (direction === 'up') {
            if (this.currentMessageIndex < this.messageHistory.length - 1) {
                this.currentMessageIndex++;
            }
        } else {
            if (this.currentMessageIndex > -1) {
                this.currentMessageIndex--;
            }
        }
        
        if (this.currentMessageIndex >= 0) {
            input.value = this.messageHistory[this.currentMessageIndex];
        } else {
            input.value = '';
        }
        
        this.resizeTextarea(input);
    }

    /**
     * Handle tab completion
     */
    handleTabComplete(input) {
        // Implementation for intelligent autocomplete
        console.log('Tab completion for:', input.value);
    }

    /**
     * Handle image upload
     */
    handleImageUpload(file) {
        // Implementation for image analysis
        console.log('Image uploaded:', file);
        this.showNotification('Image analysis coming soon', 'info');
    }

    /**
     * Update suggestions based on input
     */
    updateSuggestions(input = '') {
        // Smart suggestions based on context and input
        this.suggestions = this.generateSmartSuggestions(input);
    }

    /**
     * Generate smart suggestions
     */
    generateSmartSuggestions(input) {
        const suggestions = [];
        
        // Context-aware suggestions
        if (cur_frm) {
            suggestions.push(`Explain the ${cur_frm.doctype} document`);
            suggestions.push(`Help me fill this ${cur_frm.doctype} form`);
        }
        
        // Code-related suggestions
        if (input.includes('code') || input.includes('function')) {
            suggestions.push('Review this code');
            suggestions.push('Add error handling');
            suggestions.push('Optimize performance');
        }
        
        // Database suggestions
        if (input.includes('database') || input.includes('query')) {
            suggestions.push('Show table relationships');
            suggestions.push('Optimize this query');
            suggestions.push('Explain database schema');
        }
        
        return suggestions.slice(0, 6);
    }

    /**
     * Initialize voice features
     */
    initializeVoiceFeatures() {
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            this.speechRecognition = new SpeechRecognition();
            this.speechRecognition.continuous = false;
            this.speechRecognition.interimResults = false;
            this.speechRecognition.lang = 'en-US';
            
            this.speechRecognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                const input = document.getElementById('copilot-input');
                if (input) {
                    input.value = transcript;
                    this.resizeTextarea(input);
                }
            };
            
            this.speechRecognition.onerror = (event) => {
                console.error('Speech recognition error:', event.error);
                this.showNotification('Voice recognition failed', 'error');
            };
        }
        
        if ('speechSynthesis' in window) {
            this.speechSynthesis = window.speechSynthesis;
        }
    }

    /**
     * Toggle voice input
     */
    toggleVoice() {
        if (!this.speechRecognition) {
            this.showNotification('Voice recognition not supported', 'error');
            return;
        }
        
        if (this.voiceEnabled) {
            this.speechRecognition.stop();
            this.voiceEnabled = false;
            this.showNotification('Voice input disabled', 'info');
        } else {
            this.speechRecognition.start();
            this.voiceEnabled = true;
            this.showNotification('Voice input enabled - speak now', 'success');
        }
        
        // Update voice button appearance
        const voiceBtn = document.querySelector('.copilot-action-btn [class*="microphone"]');
        if (voiceBtn) {
            voiceBtn.className = `fa fa-microphone${this.voiceEnabled ? ' text-primary' : ''}`;
        }
    }

    /**
     * Speak text using text-to-speech
     */
    speak(text) {
        if (!this.speechSynthesis || !this.settings.sounds) return;
        
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 0.9;
        utterance.pitch = 1;
        utterance.volume = 0.8;
        
        this.speechSynthesis.speak(utterance);
    }

    /**
     * Toggle context panel
     */
    toggleContextPanel() {
        // Implementation for context panel
        console.log('Toggling context panel');
        this.showNotification('Context panel coming soon', 'info');
    }

    /**
     * Toggle terminal
     */
    toggleTerminal() {
        // Implementation for terminal integration
        console.log('Toggling terminal');
        this.showNotification('Terminal integration coming soon', 'info');
    }

    /**
     * Toggle database explorer
     */
    toggleDatabase() {
        // Implementation for database explorer
        console.log('Toggling database explorer');
        this.showNotification('Database explorer coming soon', 'info');
    }

    /**
     * Toggle settings panel
     */
    toggleSettings() {
        // Implementation for settings panel
        console.log('Toggling settings');
        this.showNotification('Settings panel coming soon', 'info');
    }

    /**
     * Copy message content
     */
    copyMessage(messageId) {
        const message = this.messages.find(m => m.id === messageId);
        if (message) {
            navigator.clipboard.writeText(message.content);
            this.showNotification('Message copied to clipboard', 'success');
        }
    }

    /**
     * Edit message
     */
    editMessage(messageId) {
        const message = this.messages.find(m => m.id === messageId);
        if (message) {
            const input = document.getElementById('copilot-input');
            if (input) {
                input.value = message.content;
                this.resizeTextarea(input);
                input.focus();
            }
        }
    }

    /**
     * Delete message
     */
    deleteMessage(messageId) {
        if (confirm('Are you sure you want to delete this message?')) {
            this.messages = this.messages.filter(m => m.id !== messageId);
            this.renderMessages();
            this.saveCurrentSession();
            this.showNotification('Message deleted', 'success');
        }
    }

    /**
     * Setup performance monitoring
     */
    setupPerformanceMonitoring() {
        // Monitor performance and optimize if needed
        if ('PerformanceObserver' in window) {
            const observer = new PerformanceObserver((list) => {
                const entries = list.getEntries();
                entries.forEach((entry) => {
                    if (entry.duration > 100) {
                        console.warn('Slow operation detected:', entry);
                    }
                });
            });
            
            observer.observe({ entryTypes: ['measure'] });
        }
    }

    /**
     * Check browser compatibility
     */
    checkBrowserCompatibility() {
        const requiredFeatures = [
            'fetch',
            'Promise',
            'localStorage',
            'requestAnimationFrame'
        ];
        
        const missingFeatures = requiredFeatures.filter(feature => !(feature in window));
        
        if (missingFeatures.length > 0) {
            console.warn('Missing browser features:', missingFeatures);
            this.showNotification('Some features may not work in this browser', 'warning');
        }
    }

    /**
     * Setup global event listeners
     */
    setupEventListeners() {
        // Handle window resize
        window.addEventListener('resize', () => {
            this.handleResize();
        });
        
        // Handle visibility change
        document.addEventListener('visibilitychange', () => {
            if (document.visibilityState === 'visible') {
                this.handleVisibilityChange(true);
            } else {
                this.handleVisibilityChange(false);
            }
        });
        
        // Handle online/offline status
        window.addEventListener('online', () => {
            this.showNotification('Connection restored', 'success');
        });
        
        window.addEventListener('offline', () => {
            this.showNotification('Connection lost', 'warning');
        });
    }

    /**
     * Handle window resize
     */
    handleResize() {
        // Adjust interface for different screen sizes
        const modal = document.querySelector('.copilot-modal');
        if (modal && this.isOpen) {
            // Responsive adjustments handled by CSS
        }
    }

    /**
     * Handle visibility change
     */
    handleVisibilityChange(visible) {
        if (visible) {
            // Resume operations
            this.loadSessions();
        } else {
            // Pause non-essential operations
            this.saveCurrentSession();
        }
    }
}

// Initialize enhanced copilot chat
let copilotChat;

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        copilotChat = new EnhancedCopilotChat();
    });
} else {
    copilotChat = new EnhancedCopilotChat();
}

// Global functions for backward compatibility
window.showCopilotChat = () => copilotChat?.show();
window.hideCopilotChat = () => copilotChat?.hide();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = EnhancedCopilotChat;
}

// Export for ES6 modules
if (typeof window !== 'undefined') {
    window.EnhancedCopilotChat = EnhancedCopilotChat;
}
