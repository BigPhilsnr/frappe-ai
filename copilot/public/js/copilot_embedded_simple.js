// Copilot Chat Embedded - Simple Version with chat_strands
(function() {
  console.log('Copilot Chat Embedded Simple initialized');

  class CopilotChatEmbedded {
    constructor(container) {
      this.container = container;
      this.currentSession = null;
      this.messages = [];
      
      this.init();
    }

    init() {
      this.render();
      this.attachEventListeners();
      this.setupSocketListeners();
      this.loadOrCreateSession();
    }

    setupSocketListeners() {
      if (!frappe.socketio || !frappe.socketio.socket) {
        console.warn('⚠️ Frappe Socket.IO not available');
        return;
      }

      const socket = frappe.socketio.socket;
      console.log('✅ Socket.IO setup - Socket ID:', socket.id);
      console.log('✅ Current user room:', frappe.session.user);

      // Listen for processing started
      socket.on('copilot_processing_started', (data) => {
        console.log('🚀 Copilot processing started:', data);
        this.showTypingIndicator();
      });

      // Listen for agent activity
      socket.on('copilot_agent_activity', (data) => {
        console.log('🤖 Agent activity:', data);
        this.updateTypingIndicator(data.agent, data.status);
      });

      // Listen for processing completed
      socket.on('copilot_processing_completed', (data) => {
        console.log('Copilot processing completed:', data);
        this.hideTypingIndicator();
        if (data.response) {
          // Check if this is a recent message (within last 5 seconds)
          const timeSinceLastMessage = this.lastMessageTime ? (Date.now() - this.lastMessageTime) : 0;
          if (timeSinceLastMessage < 5000) {
            // Clear any existing assistant messages from the last 2 seconds to prevent duplicates
            const messages = this.container.querySelectorAll('.copilot-embedded-message-assistant');
            const lastMessage = messages[messages.length - 1];
            if (lastMessage && lastMessage.dataset.timestamp) {
              const messageAge = Date.now() - parseInt(lastMessage.dataset.timestamp);
              if (messageAge < 2000) {
                lastMessage.remove();
              }
            }
          }
          this.addMessage('assistant', data.response);
        }
      });

      // Listen for processing error
      socket.on('copilot_processing_error', (data) => {
        console.error('❌ Copilot processing error:', data);
        this.hideTypingIndicator();
        this.addMessage('assistant', `Error: ${data.error || 'An error occurred'}`);
      });

      console.log('✅ Socket listeners set up successfully');
      console.log('📡 Listening for events: copilot_processing_started, copilot_agent_activity, copilot_processing_completed, copilot_processing_error');
    }

    render() {
      this.container.innerHTML = `
        <div class="copilot-embedded-container">
          <!-- Header -->
          <div class="copilot-embedded-header">
            <div class="copilot-embedded-title">
              <i class="fa fa-comments"></i>
              <span>Copilot Assistant</span>
            </div>
            <div class="copilot-embedded-actions">
              <button class="copilot-embedded-btn" id="copilot-new-chat" title="New Chat">
                <i class="fa fa-plus"></i>
              </button>
              <button class="copilot-embedded-btn" id="copilot-clear-chat" title="Clear Chat">
                <i class="fa fa-trash"></i>
              </button>
            </div>
          </div>

          <!-- Messages Container -->
          <div class="copilot-embedded-messages" id="copilot-messages">
            <div class="copilot-embedded-empty">
              <i class="fa fa-comments" style="font-size: 48px; opacity: 0.3;"></i>
              <p>Start a conversation with Copilot</p>
              <div class="copilot-embedded-suggestions">
                <button class="copilot-suggestion-btn">Show all doctypes</button>
                <button class="copilot-suggestion-btn">Get database statistics</button>
                <button class="copilot-suggestion-btn">List recent documents</button>
              </div>
            </div>
          </div>

          <!-- Input Container -->
          <div class="copilot-embedded-input-container">
            <textarea 
              class="copilot-embedded-input" 
              id="copilot-input" 
              placeholder="Type your message..."
              rows="1"
            ></textarea>
            <button class="copilot-embedded-send-btn" id="copilot-send-btn">
              <i class="fa fa-paper-plane"></i>
            </button>
          </div>
        </div>
      `;
    }

    attachEventListeners() {
      const input = this.container.querySelector('#copilot-input');
      const sendBtn = this.container.querySelector('#copilot-send-btn');
      const newChatBtn = this.container.querySelector('#copilot-new-chat');
      const clearChatBtn = this.container.querySelector('#copilot-clear-chat');

      // Send message
      sendBtn.addEventListener('click', () => this.sendMessage());
      
      // Enter to send, Shift+Enter for new line
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          this.sendMessage();
        }
      });

      // Auto-resize textarea
      input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 150) + 'px';
      });

      // New chat
      newChatBtn.addEventListener('click', () => this.createNewChat());

      // Clear chat
      clearChatBtn.addEventListener('click', () => this.clearChat());

      // Suggestion buttons
      const suggestionBtns = this.container.querySelectorAll('.copilot-suggestion-btn');
      suggestionBtns.forEach(btn => {
        btn.addEventListener('click', () => {
          input.value = btn.textContent;
          this.sendMessage();
        });
      });
    }

    async loadOrCreateSession() {
      try {
        // Try to load existing session
        const savedSession = localStorage.getItem('copilot_embedded_session');
        
        if (savedSession) {
          this.currentSession = savedSession;
          console.log('Loaded existing session:', this.currentSession);
        } else {
          await this.createSession();
        }
      } catch (error) {
        console.error('Error loading session:', error);
        await this.createSession();
      }
    }

    async createSession() {
      try {
        const response = await frappe.call({
          method: 'copilot.api.chat_strands.create_chat_session',
          args: {
            title: `Chat - ${new Date().toLocaleString()}`
          }
        });

        if (response.message) {
          this.currentSession = response.message;
          localStorage.setItem('copilot_embedded_session', this.currentSession);
          console.log('Created new session:', this.currentSession);
        }
      } catch (error) {
        console.error('Error creating session:', error);
        this.showError('Failed to create chat session');
      }
    }

    async sendMessage() {
      const input = this.container.querySelector('#copilot-input');
      const message = input.value.trim();

      if (!message) return;

      // Clear input and reset height
      input.value = '';
      input.style.height = 'auto';

      // Add user message to UI
      this.addMessage('user', message);

      // Note: Typing indicator and response will be handled by socket events
      // Show typing indicator as fallback
      this.showTypingIndicator();

      try {
        // Ensure we have a session
        if (!this.currentSession) {
          await this.createSession();
        }

        // Track if socket provided response
        let socketResponseReceived = false;
        const socketTimeout = setTimeout(() => {
          if (!socketResponseReceived) {
            console.warn('Socket response timeout, using HTTP response as fallback');
          }
        }, 2000);

        // Send to chat_strands API
        const response = await frappe.call({
          method: 'copilot.api.chat_strands.send_message',
          args: {
            session_name: this.currentSession,
            message: message
          }
        });

        clearTimeout(socketTimeout);

        // Always hide typing indicator and show response as fallback
        // Socket events will update in real-time if available
        if (response.message && response.message.success) {
          // Give socket 500ms to respond, otherwise use HTTP response
          setTimeout(() => {
            if (!socketResponseReceived) {
              this.hideTypingIndicator();
              this.addMessage('assistant', response.message.response);
            }
          }, 500);
        } else {
          this.hideTypingIndicator();
          this.addMessage('assistant', response.message?.error || 'Failed to get response');
        }

        // Mark that we can check for socket responses
        this.lastMessageTime = Date.now();
        
      } catch (error) {
        console.error('Error sending message:', error);
        this.hideTypingIndicator();
        this.addMessage('assistant', 'Sorry, I encountered an error. Please try again.');
      }
    }

    addMessage(role, content) {
      const messagesContainer = this.container.querySelector('#copilot-messages');
      
      // Remove empty state
      const emptyState = messagesContainer.querySelector('.copilot-embedded-empty');
      if (emptyState) {
        emptyState.remove();
      }

      // Create message element
      const messageDiv = document.createElement('div');
      messageDiv.className = `copilot-embedded-message copilot-embedded-message-${role}`;
      messageDiv.dataset.timestamp = Date.now();
      
      const avatar = document.createElement('div');
      avatar.className = 'copilot-embedded-avatar';
      avatar.innerHTML = role === 'user' 
        ? '<i class="fa fa-user"></i>' 
        : '<i class="fa fa-robot"></i>';

      const messageContent = document.createElement('div');
      messageContent.className = 'copilot-embedded-message-content';
      
      // Handle markdown/HTML in assistant messages
      if (role === 'assistant') {
        messageContent.innerHTML = this.formatMessage(content);
      } else {
        messageContent.textContent = content;
      }

      messageDiv.appendChild(avatar);
      messageDiv.appendChild(messageContent);
      
      messagesContainer.appendChild(messageDiv);
      this.scrollToBottom();

      // Store message
      this.messages.push({ role, content });
    }

    formatMessage(content) {
      // Basic formatting (you can enhance this with a markdown library)
      let formatted = content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\n/g, '<br>');

      // Handle code blocks
      formatted = formatted.replace(/```(\w+)?\n([\s\S]*?)```/g, (match, lang, code) => {
        return `<pre><code class="language-${lang || 'text'}">${code.trim()}</code></pre>`;
      });

      return formatted;
    }

    showTypingIndicator() {
      const messagesContainer = this.container.querySelector('#copilot-messages');
      
      // Remove existing typing indicator
      const existing = this.container.querySelector('#copilot-typing-indicator');
      if (existing) existing.remove();
      
      const typingDiv = document.createElement('div');
      typingDiv.className = 'copilot-embedded-typing';
      typingDiv.id = 'copilot-typing-indicator';
      typingDiv.innerHTML = `
        <div class="copilot-embedded-avatar">
          <i class="fa fa-robot"></i>
        </div>
        <div class="copilot-embedded-typing-content">
          <div class="copilot-embedded-typing-dots">
            <span></span>
            <span></span>
            <span></span>
          </div>
          <div class="copilot-embedded-typing-status" style="font-size: 11px; opacity: 0.7; margin-top: 4px;">
            Processing...
          </div>
        </div>
      `;
      
      messagesContainer.appendChild(typingDiv);
      this.scrollToBottom();
    }

    updateTypingIndicator(agent, status) {
      const typing = this.container.querySelector('#copilot-typing-indicator');
      if (!typing) {
        this.showTypingIndicator();
        return;
      }

      const statusText = typing.querySelector('.copilot-embedded-typing-status');
      if (statusText) {
        const agentNames = {
          'orchestrator': 'Orchestrator',
          'database_agent': 'Database Agent',
          'document_agent': 'Document Agent',
          'system_agent': 'System Agent',
          'analytics_agent': 'Analytics Agent',
          'file_agent': 'File Agent',
          'communication_agent': 'Communication Agent',
          'memory_agent': 'Memory Agent'
        };
        
        const displayAgent = agentNames[agent] || agent;
        statusText.textContent = `${displayAgent} working...`;
      }
    }

    hideTypingIndicator() {
      const typing = this.container.querySelector('#copilot-typing-indicator');
      if (typing) {
        typing.remove();
      }
    }

    scrollToBottom() {
      const messagesContainer = this.container.querySelector('#copilot-messages');
      messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    async createNewChat() {
      if (confirm('Start a new chat session? Current chat will be saved.')) {
        this.currentSession = null;
        this.messages = [];
        localStorage.removeItem('copilot_embedded_session');
        
        const messagesContainer = this.container.querySelector('#copilot-messages');
        messagesContainer.innerHTML = `
          <div class="copilot-embedded-empty">
            <i class="fa fa-comments" style="font-size: 48px; opacity: 0.3;"></i>
            <p>Start a new conversation</p>
          </div>
        `;
        
        await this.createSession();
      }
    }

    clearChat() {
      if (confirm('Clear all messages? This cannot be undone.')) {
        this.messages = [];
        const messagesContainer = this.container.querySelector('#copilot-messages');
        messagesContainer.innerHTML = `
          <div class="copilot-embedded-empty">
            <i class="fa fa-comments" style="font-size: 48px; opacity: 0.3;"></i>
            <p>Start a conversation with Copilot</p>
          </div>
        `;
      }
    }

    showError(message) {
      frappe.show_alert({
        message: message,
        indicator: 'red'
      }, 5);
    }
  }

  // Expose to window
  window.attachCopilotChat = function(container) {
    if (!container) {
      console.error('Container element is required');
      return null;
    }
    
    try {
      const chatInstance = new CopilotChatEmbedded(container);
      console.log('Copilot Chat Embedded attached successfully');
      return chatInstance;
    } catch (error) {
      console.error('Error attaching Copilot Chat:', error);
      return null;
    }
  };

})();
