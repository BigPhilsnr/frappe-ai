<template>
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
</template>

<script>
export default {
  name: 'AIAssistant',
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
</script>

<style scoped>
.ai-assistant-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 2rem;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

.ai-header {
  text-align: center;
  margin-bottom: 2rem;
  padding: 1.5rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 12px;
  box-shadow: 0 4px 15px rgba(0,0,0,0.1);
}

.ai-title {
  margin: 0 0 0.5rem 0;
  font-size: 2rem;
  font-weight: 600;
}

.ai-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 1.1rem;
}

.ai-chat-area {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 20px rgba(0,0,0,0.08);
  margin-bottom: 2rem;
  overflow: hidden;
}

.ai-messages {
  height: 400px;
  overflow-y: auto;
  padding: 1rem;
  background: #f8f9fa;
}

.ai-message {
  margin-bottom: 1rem;
  padding: 1rem;
  border-radius: 8px;
  animation: fadeIn 0.3s ease-in;
}

.ai-message.user {
  background: #e3f2fd;
  margin-left: 20%;
  border-left: 4px solid #2196f3;
}

.ai-message.assistant {
  background: #f3e5f5;
  margin-right: 20%;
  border-left: 4px solid #9c27b0;
}

.ai-message.system {
  background: #e8f5e8;
  border-left: 4px solid #4caf50;
}

.ai-message.error {
  background: #ffebee;
  border-left: 4px solid #f44336;
}

.message-content {
  display: flex;
  flex-direction: column;
}

.message-text {
  margin-bottom: 0.5rem;
  line-height: 1.5;
}

.message-time {
  font-size: 0.8rem;
  opacity: 0.6;
  align-self: flex-end;
}

.ai-input-area {
  padding: 1rem;
  background: white;
  border-top: 1px solid #e0e0e0;
}

.input-group {
  display: flex;
  gap: 1rem;
  align-items: flex-end;
}

.ai-input {
  flex: 1;
  padding: 0.75rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  resize: none;
  font-family: inherit;
  transition: border-color 0.2s;
}

.ai-input:focus {
  outline: none;
  border-color: #667eea;
}

.ai-send-btn {
  padding: 0.75rem 1.5rem;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 500;
  transition: background-color 0.2s;
}

.ai-send-btn:hover:not(:disabled) {
  background: #5a6fd8;
}

.ai-send-btn:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.ai-features {
  background: white;
  padding: 2rem;
  border-radius: 12px;
  box-shadow: 0 2px 20px rgba(0,0,0,0.08);
}

.feature-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1.5rem;
}

.feature-card {
  padding: 1.5rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  text-align: center;
}

.feature-card:hover {
  border-color: #667eea;
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(0,0,0,0.1);
}

.feature-card h4 {
  margin: 0 0 0.5rem 0;
  color: #333;
  font-size: 1.2rem;
}

.feature-card p {
  margin: 0;
  color: #666;
  font-size: 0.9rem;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

@media (max-width: 768px) {
  .ai-assistant-container {
    padding: 1rem;
  }
  
  .ai-title {
    font-size: 1.5rem;
  }
  
  .input-group {
    flex-direction: column;
  }
  
  .ai-send-btn {
    align-self: flex-end;
  }
}
</style>
