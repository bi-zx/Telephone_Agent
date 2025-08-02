/**
 * Computer Agent Connection Manager
 * Manages WebSocket connection and communication with Computer Agent
 */

const WebSocket = require('ws');
const { v4: uuidv4 } = require('uuid');

class ComputerAgentConnection {
  constructor(port = 3002) {
    this.port = port;
    this.wss = null; // WebSocket server for accepting connections
    this.computerAgentWs = null; // Active connection to computer agent
    this.messageQueue = [];
    this.pendingRequests = new Map(); // Track pending requests by ID
    this.isConnected = false;
    this.connectionPromise = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 5000; // 5 seconds
    
    this.setupWebSocketServer();
  }

  /**
   * Setup WebSocket server to accept Computer Agent connections
   */
  setupWebSocketServer() {
    try {
      this.wss = new WebSocket.Server({ 
        port: this.port,
        path: '/computer-agent'
      });

      this.wss.on('connection', (ws, req) => {
        console.log('Computer Agent connected from:', req.socket.remoteAddress);
        
        // Store the connection
        this.computerAgentWs = ws;
        this.isConnected = true;
        this.reconnectAttempts = 0;

        // Setup message handlers
        ws.on('message', (message) => {
          this.handleComputerAgentMessage(message);
        });

        ws.on('close', () => {
          console.log('Computer Agent disconnected');
          this.isConnected = false;
          this.computerAgentWs = null;
          this.scheduleReconnect();
        });

        ws.on('error', (error) => {
          console.error('Computer Agent WebSocket error:', error);
          this.isConnected = false;
          this.computerAgentWs = null;
        });

        // Send any queued messages
        this.processMessageQueue();
      });

      this.wss.on('error', (error) => {
        console.error('Computer Agent WebSocket Server error:', error);
      });

      console.log(`Computer Agent WebSocket server listening on port ${this.port}`);
    } catch (error) {
      console.error('Failed to setup Computer Agent WebSocket server:', error);
    }
  }

  /**
   * Handle messages from Computer Agent
   */
  handleComputerAgentMessage(rawMessage) {
    try {
      const message = JSON.parse(rawMessage.toString());
      console.log('Received message from Computer Agent:', message.type);

      // Handle responses to pending requests
      if (message.type === 'response' && message.data.request_id) {
        const requestId = message.data.request_id;
        if (this.pendingRequests.has(requestId)) {
          const { resolve } = this.pendingRequests.get(requestId);
          this.pendingRequests.delete(requestId);
          resolve(message.data);
          return;
        }
      }

      // Handle status updates, errors, etc.
      this.handleComputerAgentUpdate(message);

    } catch (error) {
      console.error('Error parsing Computer Agent message:', error);
    }
  }

  /**
   * Handle updates from Computer Agent (status, errors, etc.)
   */
  handleComputerAgentUpdate(message) {
    switch (message.type) {
      case 'status':
        console.log(`Computer Agent status: ${message.data.status} - ${message.data.message}`);
        break;
      case 'error':
        console.error(`Computer Agent error: ${message.data.error}`);
        break;
      case 'result':
        console.log(`Computer Agent result: ${message.data.message}`);
        break;
      default:
        console.log('Unknown message type from Computer Agent:', message.type);
    }
  }

  /**
   * Send message to Computer Agent
   */
  async sendMessage(messageType, data, waitForResponse = false) {
    const message = {
      id: uuidv4(),
      timestamp: Date.now(),
      from_agent: 'phone_agent',
      to_agent: 'computer_agent',
      type: messageType,
      data: data || {}
    };

    if (!this.isConnected) {
      console.log('Computer Agent not connected, queuing message...');
      this.messageQueue.push({ message, waitForResponse });
      return null;
    }

    try {
      // Send the message
      this.computerAgentWs.send(JSON.stringify(message));
      console.log(`Sent message to Computer Agent: ${messageType}`);

      // If waiting for response, setup promise
      if (waitForResponse) {
        return new Promise((resolve, reject) => {
          const timeout = setTimeout(() => {
            this.pendingRequests.delete(message.id);
            reject(new Error('Computer Agent response timeout'));
          }, 30000); // 30 second timeout

          this.pendingRequests.set(message.id, {
            resolve: (data) => {
              clearTimeout(timeout);
              resolve(data);
            },
            reject
          });
        });
      }

      return message.id;
    } catch (error) {
      console.error('Error sending message to Computer Agent:', error);
      throw error;
    }
  }

  /**
   * Send action to Computer Agent and wait for result
   */
  async sendAction(action, actionData) {
    const data = {
      action: action,
      ...actionData
    };

    try {
      const response = await this.sendMessage('action', data, true);
      return response;
    } catch (error) {
      console.error(`Error sending action ${action} to Computer Agent:`, error);
      return {
        success: false,
        error: error.message
      };
    }
  }

  /**
   * Process queued messages when connection is restored
   */
  processMessageQueue() {
    if (this.messageQueue.length === 0) return;

    console.log(`Processing ${this.messageQueue.length} queued messages...`);
    
    const queue = [...this.messageQueue];
    this.messageQueue = [];

    queue.forEach(async ({ message, waitForResponse }) => {
      try {
        if (waitForResponse) {
          // Re-setup the promise for queued messages
          await this.sendMessage(message.type, message.data, true);
        } else {
          this.computerAgentWs.send(JSON.stringify(message));
        }
      } catch (error) {
        console.error('Error processing queued message:', error);
      }
    });
  }

  /**
   * Schedule reconnection attempt
   */
  scheduleReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error('Max reconnection attempts reached for Computer Agent');
      return;
    }

    this.reconnectAttempts++;
    console.log(`Scheduling Computer Agent reconnection attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts} in ${this.reconnectDelay}ms`);

    setTimeout(() => {
      // For server mode, we just wait for the client to reconnect
      console.log('Waiting for Computer Agent to reconnect...');
    }, this.reconnectDelay);
  }

  /**
   * Get connection status
   */
  getStatus() {
    return {
      connected: this.isConnected,
      port: this.port,
      queuedMessages: this.messageQueue.length,
      pendingRequests: this.pendingRequests.size,
      reconnectAttempts: this.reconnectAttempts
    };
  }

  /**
   * Close the connection
   */
  close() {
    if (this.computerAgentWs) {
      this.computerAgentWs.close();
    }
    if (this.wss) {
      this.wss.close();
    }
    this.pendingRequests.clear();
    this.messageQueue = [];
  }

  // Convenience methods for common Computer Agent actions

  /**
   * Navigate to URL
   */
  async navigate(url) {
    return await this.sendAction('navigate', { url });
  }

  /**
   * Fill form
   */
  async fillForm(formData, targetUrl = null) {
    return await this.sendAction('fill_form', { 
      form_data: formData, 
      target_url: targetUrl 
    });
  }

  /**
   * Click element
   */
  async clickElement(elementDescription) {
    return await this.sendAction('click_element', { 
      element_description: elementDescription 
    });
  }

  /**
   * Extract data
   */
  async extractData(dataDescription) {
    return await this.sendAction('extract_data', { 
      data_description: dataDescription 
    });
  }

  /**
   * Take screenshot
   */
  async takeScreenshot() {
    return await this.sendAction('take_screenshot', {});
  }

  /**
   * Execute general task
   */
  async executeTask(taskDescription) {
    return await this.sendAction('general_task', { 
      task: taskDescription 
    });
  }
}

module.exports = ComputerAgentConnection;