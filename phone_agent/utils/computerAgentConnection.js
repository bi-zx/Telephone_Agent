/**
 * Computer Agent Connection Manager
 * Manages WebSocket connection and communication with Computer Agent
 */

const WebSocket = require('ws');
const { v4: uuidv4 } = require('uuid');
const { 
  MessageFactory, 
  MessageUtils, 
  MessageTypes, 
  ActionTypes, 
  MessageStatus,
  ErrorCategories 
} = require('./messageProtocol');

class ComputerAgentConnection {
  constructor(port = 3002) {
    this.port = port;
    this.wss = null; // WebSocket server for accepting connections
    this.computerAgentWs = null; // Active connection to computer agent
    this.messageQueue = [];
    this.pendingRequests = new Map(); // Track pending requests by ID
    this.messageHistory = new Map(); // Store message history for retry
    this.isConnected = false;
    this.connectionPromise = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 5000; // 5 seconds
    this.conversationId = MessageUtils.createConversationId();
    
    // Performance metrics
    this.metrics = {
      messagesSent: 0,
      messagesReceived: 0,
      errors: 0,
      retries: 0,
      avgResponseTime: 0
    };
    
    // Heartbeat mechanism
    this.heartbeatInterval = null;
    this.lastHeartbeat = null;
    this.heartbeatTimeout = 30000; // 30 seconds
    
    this.setupWebSocketServer();
    this.startHeartbeat();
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
   * Handle messages from Computer Agent with enhanced protocol
   */
  handleComputerAgentMessage(rawMessage) {
    try {
      const message = MessageFactory.parseMessage(rawMessage.toString());
      console.log(`Received message from Computer Agent: ${message.type} (${message.id})`);
      
      // Validate message
      const validation = MessageFactory.validateMessage(message);
      if (!validation.valid) {
        console.error('Invalid message received:', validation.errors);
        return;
      }
      
      // Update metrics
      this.metrics.messagesReceived++;
      this.lastHeartbeat = Date.now();

      // Handle different message types
      switch (message.type) {
        case MessageTypes.RESPONSE:
          this.handleResponseMessage(message);
          break;
          
        case MessageTypes.ERROR:
          this.handleErrorMessage(message);
          break;
          
        case MessageTypes.STATUS:
          this.handleStatusMessage(message);
          break;
          
        case MessageTypes.HEARTBEAT:
          this.handleHeartbeatMessage(message);
          break;
          
        case MessageTypes.ACK:
          this.handleAckMessage(message);
          break;
          
        case MessageTypes.NACK:
          this.handleNackMessage(message);
          break;
          
        default:
          console.warn(`Unknown message type: ${message.type}`);
          this.handleComputerAgentUpdate(message);
      }

    } catch (error) {
      console.error('Error parsing Computer Agent message:', error);
      this.handleError(error, { rawMessage: rawMessage.toString() });
    }
  }

  /**
   * Handle response messages
   */
  handleResponseMessage(message) {
    const requestId = message.data.requestId;
    
    if (this.pendingRequests.has(requestId)) {
      const request = this.pendingRequests.get(requestId);
      this.pendingRequests.delete(requestId);
      
      // Update message status in history
      const originalMessage = this.messageHistory.get(requestId);
      if (originalMessage) {
        originalMessage.updateStatus(
          message.data.success ? MessageStatus.COMPLETED : MessageStatus.FAILED
        );
      }
      
      request.resolve(message.data);
    } else {
      console.warn(`Received response for unknown request: ${requestId}`);
    }
  }

  /**
   * Handle error messages
   */  
  handleErrorMessage(message) {
    const requestId = message.data.requestId;
    console.error(`Computer Agent error for ${requestId}:`, message.data);
    
    if (this.pendingRequests.has(requestId)) {
      const request = this.pendingRequests.get(requestId);
      this.pendingRequests.delete(requestId);
      
      // Check if error is retryable
      if (message.data.retryable) {
        const originalMessage = this.messageHistory.get(requestId);
        if (originalMessage && originalMessage.incrementRetry()) {
          console.log(`Retrying failed message ${requestId}`);
          setTimeout(() => {
            this.sendMessageInternal(originalMessage, true, true);
          }, 2000);
          return;
        }
      }
      
      const error = new Error(message.data.errorMessage);
      error.code = message.data.errorCode;
      error.category = message.data.errorCategory;
      
      request.reject(error);
    }
    
    this.metrics.errors++;
  }

  /**
   * Handle status messages
   */
  handleStatusMessage(message) {
    console.log(`Computer Agent status: ${message.data.statusType}`, message.data.status);
    this.handleComputerAgentUpdate(message);
  }

  /**
   * Handle heartbeat messages
   */
  handleHeartbeatMessage(message) {
    this.lastHeartbeat = Date.now();
    console.debug(`Heartbeat from Computer Agent: ${message.data.agentId}`);
  }

  /**
   * Handle acknowledgment messages
   */
  handleAckMessage(message) {
    const requestId = message.data.requestId;
    const originalMessage = this.messageHistory.get(requestId);
    
    if (originalMessage) {
      originalMessage.updateStatus(MessageStatus.DELIVERED);
      console.debug(`Message ${requestId} acknowledged by Computer Agent`);
    }
  }

  /**
   * Handle negative acknowledgment messages
   */
  handleNackMessage(message) {
    const requestId = message.data.requestId;
    const reason = message.data.reason;
    
    console.warn(`Message ${requestId} rejected by Computer Agent: ${reason}`);
    
    if (this.pendingRequests.has(requestId)) {
      const request = this.pendingRequests.get(requestId);
      this.pendingRequests.delete(requestId);
      
      const error = new Error(`Message rejected: ${reason}`);
      error.code = 'MESSAGE_REJECTED';
      request.reject(error);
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
   * Send message to Computer Agent with enhanced protocol
   */
  async sendMessage(messageType, data, options = {}) {
    const waitForResponse = options.waitForResponse || false;
    const priority = options.priority;
    const timeout = options.timeout || 30000;
    const maxRetries = options.maxRetries || 3;
    
    let message;
    
    // Create message using the new protocol
    if (messageType === MessageTypes.ACTION) {
      message = MessageFactory.createAction(data.action, data.actionData, {
        conversationId: this.conversationId,
        priority: priority,
        timeout: timeout,
        maxRetries: maxRetries,
        ...options
      });
    } else {
      message = MessageFactory.createStatus(messageType, data, {
        fromAgent: 'phone_agent',
        toAgent: 'computer_agent',
        conversationId: this.conversationId,
        priority: priority,
        timeout: timeout,
        ...options
      });
    }

    // Store message in history for potential retry
    this.messageHistory.set(message.id, message);

    return await this.sendMessageInternal(message, waitForResponse);
  }

  /**
   * Internal message sending with retry logic
   */
  async sendMessageInternal(message, waitForResponse = false, isRetry = false) {
    if (!this.isConnected) {
      console.log('Computer Agent not connected, queuing message...');
      message.updateStatus(MessageStatus.PENDING);
      this.messageQueue.push({ message, waitForResponse });
      return null;
    }

    try {
      // Update message status
      message.updateStatus(MessageStatus.SENT);
      
      // Send the message
      this.computerAgentWs.send(message.serialize());
      console.log(`Sent message to Computer Agent: ${message.type} (${message.id})`);
      
      // Update metrics
      this.metrics.messagesSent++;
      if (isRetry) {
        this.metrics.retries++;
      }

      // If waiting for response, setup promise with timeout
      if (waitForResponse) {
        const startTime = Date.now();
        
        return new Promise((resolve, reject) => {
          const timeoutHandle = setTimeout(() => {
            this.pendingRequests.delete(message.id);
            message.updateStatus(MessageStatus.TIMEOUT);
            
            const timeoutError = MessageUtils.createTimeoutError(
              `${message.type}:${message.data.action}`, 
              message.timeout
            );
            
            this.handleMessageTimeout(message, timeoutError);
            reject(new Error(`Computer Agent response timeout for ${message.id}`));
          }, message.timeout);

          this.pendingRequests.set(message.id, {
            message: message,
            startTime: startTime,
            resolve: (data) => {
              clearTimeout(timeoutHandle);
              
              // Update metrics
              const responseTime = Date.now() - startTime;
              this.updateResponseTimeMetrics(responseTime);
              
              message.updateStatus(MessageStatus.COMPLETED);
              resolve(data);
            },
            reject: (error) => {
              clearTimeout(timeoutHandle);
              message.updateStatus(MessageStatus.FAILED);
              reject(error);
            }
          });
        });
      }

      return message.id;
    } catch (error) {
      console.error('Error sending message to Computer Agent:', error);
      message.updateStatus(MessageStatus.FAILED);
      this.metrics.errors++;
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
   * Handle message timeout with retry logic
   */
  async handleMessageTimeout(message, timeoutError) {
    console.warn(`Message timeout: ${message.id} (${message.type})`);
    
    if (message.incrementRetry()) {
      console.log(`Retrying message ${message.id} (attempt ${message.retryCount}/${message.maxRetries})`);
      
      // Exponential backoff for retry
      const delay = Math.min(1000 * Math.pow(2, message.retryCount - 1), 10000);
      
      setTimeout(async () => {
        try {
          await this.sendMessageInternal(message, true, true);
        } catch (retryError) {
          console.error(`Retry failed for message ${message.id}:`, retryError);
        }
      }, delay);
    } else {
      console.error(`Message ${message.id} failed after ${message.maxRetries} retries`);
      this.messageHistory.delete(message.id);
    }
  }

  /**
   * Request acknowledgment for high-priority messages
   */
  requestAcknowledgment(messageId) {
    const ackRequest = MessageFactory.createAck(messageId, {
      fromAgent: 'phone_agent',
      toAgent: 'computer_agent'
    });
    
    if (this.computerAgentWs && this.isConnected) {
      this.computerAgentWs.send(ackRequest.serialize());
    }
  }

  /**
   * Update response time metrics
   */
  updateResponseTimeMetrics(responseTime) {
    if (this.metrics.messagesReceived === 0) {
      this.metrics.avgResponseTime = responseTime;
    } else {
      this.metrics.avgResponseTime = 
        (this.metrics.avgResponseTime * this.metrics.messagesReceived + responseTime) / 
        (this.metrics.messagesReceived + 1);
    }
  }

  /**
   * Start heartbeat mechanism
   */
  startHeartbeat() {
    this.heartbeatInterval = setInterval(() => {
      if (this.isConnected) {
        const heartbeat = MessageFactory.createHeartbeat('phone_agent', {
          activeConnections: 1,
          queueSize: this.messageQueue.length
        });
        
        if (this.computerAgentWs) {
          this.computerAgentWs.send(heartbeat.serialize());
        }
      }
      
      // Check for heartbeat timeout
      if (this.lastHeartbeat && 
          Date.now() - this.lastHeartbeat > this.heartbeatTimeout) {
        console.warn('Computer Agent heartbeat timeout, attempting reconnection...');
        this.handleConnectionLoss();
      }
    }, 10000); // Send heartbeat every 10 seconds
  }

  /**
   * Handle connection loss
   */
  handleConnectionLoss() {
    this.isConnected = false;
    this.computerAgentWs = null;
    
    // Move pending requests back to queue for retry
    for (const [messageId, request] of this.pendingRequests) {
      const message = this.messageHistory.get(messageId);
      if (message && message.incrementRetry()) {
        this.messageQueue.push({ 
          message: message, 
          waitForResponse: true 
        });
      }
    }
    
    this.pendingRequests.clear();
    this.scheduleReconnect();
  }

  /**
   * Enhanced error handling
   */
  handleError(error, context = {}) {
    console.error('Computer Agent Connection Error:', error);
    
    const errorMessage = MessageFactory.createError(
      context.messageId || null,
      MessageUtils.extractError(error, ErrorCategories.NETWORK),
      {
        fromAgent: 'phone_agent',
        toAgent: 'computer_agent',
        metadata: { context }
      }
    );
    
    this.metrics.errors++;
    
    // Emit error event for external handling
    if (this.errorHandler) {
      this.errorHandler(errorMessage);
    }
  }

  /**
   * Set error handler
   */
  setErrorHandler(handler) {
    this.errorHandler = handler;
  }

  /**
   * Get comprehensive status
   */
  getStatus() {
    return {
      connected: this.isConnected,
      port: this.port,
      queuedMessages: this.messageQueue.length,
      pendingRequests: this.pendingRequests.size,
      reconnectAttempts: this.reconnectAttempts,
      conversationId: this.conversationId,
      lastHeartbeat: this.lastHeartbeat,
      metrics: { ...this.metrics },
      messageHistory: this.messageHistory.size
    };
  }

  /**
   * Clean up message history
   */
  cleanupMessageHistory() {
    const cutoff = Date.now() - (24 * 60 * 60 * 1000); // 24 hours
    
    for (const [messageId, message] of this.messageHistory) {
      if (message.timestamp < cutoff) {
        this.messageHistory.delete(messageId);
      }
    }
  }

  /**
   * Close the connection
   */
  close() {
    // Clear heartbeat
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval);
    }
    
    if (this.computerAgentWs) {
      this.computerAgentWs.close();
    }
    if (this.wss) {
      this.wss.close();
    }
    
    this.pendingRequests.clear();
    this.messageQueue = [];
    this.messageHistory.clear();
  }

  // Convenience methods for common Computer Agent actions

  /**
   * Navigate to URL
   */
  async navigate(url, options = {}) {
    return await this.sendAction(ActionTypes.NAVIGATE, { url }, {
      expectedDuration: 5000,
      ...options
    });
  }

  /**
   * Fill form
   */
  async fillForm(formData, targetUrl = null, options = {}) {
    return await this.sendAction(ActionTypes.FILL_FORM, { 
      form_data: formData, 
      target_url: targetUrl 
    }, {
      expectedDuration: 10000,
      validationRules: options.validationRules,
      ...options
    });
  }

  /**
   * Click element
   */
  async clickElement(elementDescription, options = {}) {
    return await this.sendAction(ActionTypes.CLICK_ELEMENT, { 
      element_description: elementDescription 
    }, {
      expectedDuration: 3000,
      ...options
    });
  }

  /**
   * Extract data
   */
  async extractData(dataDescription, options = {}) {
    return await this.sendAction(ActionTypes.EXTRACT_DATA, { 
      data_description: dataDescription 
    }, {
      expectedDuration: 8000,
      ...options
    });
  }

  /**
   * Take screenshot
   */
  async takeScreenshot(options = {}) {
    return await this.sendAction(ActionTypes.TAKE_SCREENSHOT, {}, {
      expectedDuration: 2000,
      ...options
    });
  }

  /**
   * Execute general task
   */
  async executeTask(taskDescription, options = {}) {
    return await this.sendAction(ActionTypes.GENERAL_TASK, { 
      task: taskDescription 
    }, {
      expectedDuration: 15000,
      ...options
    });
  }

  /**
   * Wait for element
   */
  async waitForElement(elementDescription, timeout = 10000, options = {}) {
    return await this.sendAction(ActionTypes.WAIT_FOR_ELEMENT, {
      element_description: elementDescription,
      timeout: timeout
    }, {
      expectedDuration: timeout,
      ...options
    });
  }

  /**
   * Scroll page
   */
  async scroll(direction = 'down', amount = 3, options = {}) {
    return await this.sendAction(ActionTypes.SCROLL, {
      direction: direction,
      amount: amount
    }, {
      expectedDuration: 1000,
      ...options
    });
  }

  /**
   * Hover over element
   */
  async hover(elementDescription, options = {}) {
    return await this.sendAction(ActionTypes.HOVER, {
      element_description: elementDescription
    }, {
      expectedDuration: 2000,
      ...options
    });
  }
}

module.exports = ComputerAgentConnection;