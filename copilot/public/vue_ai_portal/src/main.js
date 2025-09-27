// CRITICAL: Browser compatibility polyfills MUST be first
// Define process before any other imports to prevent "process is not defined" errors
if (typeof window !== 'undefined' && typeof window.process === 'undefined') {
  window.process = {
    env: { NODE_ENV: 'production' },
    platform: 'browser',
    version: 'browser',
    versions: {},
    browser: true
  };
}
if (typeof global === 'undefined') {
  window.global = window;
}

import { createApp } from 'vue'
import './style.css'

// Additional runtime check
if (typeof process === 'undefined') {
  window.process = {
    env: { NODE_ENV: 'production' },
    platform: 'browser',
    version: 'browser'
  };
}

// Enhanced AI Assistant Vue Component
const AIAssistant = {
  template: `
    <div class="ai-assistant-container">
      <div class="ai-header">
        <h2 class="ai-title">{{ title }}</h2>
        <p class="ai-subtitle">Welcome, {{ user }}</p>
      </div>
      
      <div class="ai-chat-area">
        <div class="ai-messages" ref="messagesContainer">
          <div 
            v-for="(message, index) in messages" 
            :key="index" 
            :class="['ai-message', message.type]"
          >
            <div class="message-content">
              <div class="message-text" v-html="message.text"></div>
              <div class="message-time">{{ formatTime(message.timestamp) }}</div>
            </div>
          </div>
        </div>
        
        <div class="ai-input-area">
          <div class="input-group">
            <textarea 
              v-model="currentMessage" 
              @keydown.enter.prevent="sendMessage"
              placeholder="Ask me anything about your Frappe instance..."
              class="ai-input"
              rows="3"
            ></textarea>
            <button @click="sendMessage" :disabled="!currentMessage.trim()" class="ai-send-btn">
              <span v-if="!isLoading">Send</span>
              <span v-else>...</span>
            </button>
          </div>
        </div>
      </div>
      
      <div class="ai-features">
        <div class="feature-grid">
          <div class="feature-card" @click="loadDatabaseInfo">
            <h4>Database Info</h4>
            <p>Get database statistics and table information</p>
          </div>
          <div class="feature-card" @click="loadSystemInfo">
            <h4>System Info</h4>
            <p>View system status and performance metrics</p>
          </div>
          <div class="feature-card" @click="loadRecentActivity">
            <h4>Recent Activity</h4>
            <p>See recent user activities and changes</p>
          </div>
        </div>
      </div>
    </div>
  `,
  props: {
    title: { type: String, default: 'AI Assistant' },
    user: { type: String, default: 'Guest' }
  },
  data() {
    return {
      messages: [
        {
          type: 'system',
          text: 'Hello! I\'m your AI assistant. I can help you with database queries, system information, and much more.',
          timestamp: new Date()
        }
      ],
      currentMessage: '',
      isLoading: false
    }
  },
  methods: {
    async sendMessage() {
      if (!this.currentMessage.trim() || this.isLoading) return;
      
      const userMessage = {
        type: 'user',
        text: this.currentMessage,
        timestamp: new Date()
      };
      
      this.messages.push(userMessage);
      this.isLoading = true;
      
      try {
        const response = await this.callAIAPI(this.currentMessage);
        this.messages.push({
          type: 'assistant',
          text: response,
          timestamp: new Date()
        });
      } catch (error) {
        this.messages.push({
          type: 'error',
          text: 'Sorry, there was an error processing your request.',
          timestamp: new Date()
        });
      }
      
      this.currentMessage = '';
      this.isLoading = false;
      this.scrollToBottom();
    },
    
    async callAIAPI(message) {
      // Call the Frappe API
      return new Promise((resolve) => {
        if (typeof frappe === 'undefined') {
          resolve('Error: Frappe not available');
          return;
        }
        
        frappe.call({
          method: 'copilot.api.chat.chat',
          args: {
            message: message,
            session_id: 'vue-session-' + Date.now()
          },
          callback: (response) => {
            if (response.message && response.message.success) {
              resolve(response.message.data.response || 'No response received');
            } else {
              resolve('Error: ' + (response.message?.message || 'Unknown error'));
            }
          },
          error: (error) => {
            resolve('Error: Failed to connect to AI service');
          }
        });
      });
    },
    
    async loadDatabaseInfo() {
      this.isLoading = true;
      try {
        const response = await this.callFrappeMethod('copilot.api.chat.get_database_statistics');
        this.messages.push({
          type: 'system',
          text: this.formatDatabaseInfo(response),
          timestamp: new Date()
        });
      } catch (error) {
        this.messages.push({
          type: 'error',
          text: 'Failed to load database information',
          timestamp: new Date()
        });
      }
      this.isLoading = false;
      this.scrollToBottom();
    },
    
    async loadSystemInfo() {
      this.isLoading = true;
      this.messages.push({
        type: 'system',
        text: 'Loading system information...',
        timestamp: new Date()
      });
      this.isLoading = false;
      this.scrollToBottom();
    },
    
    async loadRecentActivity() {
      this.isLoading = true;
      this.messages.push({
        type: 'system',
        text: 'Loading recent activity...',
        timestamp: new Date()
      });
      this.isLoading = false;
      this.scrollToBottom();
    },
    
    callFrappeMethod(method, args = {}) {
      return new Promise((resolve, reject) => {
        if (typeof frappe === 'undefined') {
          reject('Frappe not available');
          return;
        }
        
        frappe.call({
          method: method,
          args: args,
          callback: (response) => {
            if (response.message && response.message.success) {
              resolve(response.message.data);
            } else {
              reject(response.message?.message || 'Unknown error');
            }
          },
          error: reject
        });
      });
    },
    
    formatDatabaseInfo(data) {
      if (!data) return 'No database information available';
      return `
        <strong>Database Statistics:</strong><br>
        Tables: ${data.total_tables || 'N/A'}<br>
        Total Records: ${data.total_records || 'N/A'}<br>
        Database Size: ${data.database_size || 'N/A'}
      `;
    },
    
    formatTime(timestamp) {
      return new Date(timestamp).toLocaleTimeString();
    },
    
    scrollToBottom() {
      this.$nextTick(() => {
        const container = this.$refs.messagesContainer;
        if (container) {
          container.scrollTop = container.scrollHeight;
        }
      });
    }
  },
  
  mounted() {
    this.scrollToBottom();
  }
}

function mountAIAssistant(el, props = {}) {
  const app = createApp(AIAssistant, props)
  const vm = app.mount(el)
  return { app, vm }
}

// IMPORTANT: attach to global for Frappe page JS to call
// Export both the mounting function and the component itself for different patterns
window.CopilotVue = { 
  mountAIAssistant,
  AIAssistant
}
