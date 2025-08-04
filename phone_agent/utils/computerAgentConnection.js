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
    this.activeTasks = new Map(); // Track active parallel tasks
    this.isConnected = false;
    this.connectionPromise = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 5000; // 5 seconds

    // Parallel processing settings
    this.enableParallelProcessing = true;
    this.maxConcurrentTasks = 3;
    this.taskCallbacks = new Map(); // Callbacks for task updates
    this.progressCallbacks = new Map(); // Progress update callbacks
    
    // Step update tracking
    this.stepUpdateCallbacks = []; // Callbacks for step updates from computer agent
    this.latestStepUpdate = null; // Store the latest step update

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

      // Handle parallel processing updates
      if (message.type === 'progress_update') {
        this.handleProgressUpdate(message.data);
        return;
      }

      if (message.type === 'status_update') {
        this.handleTaskStatusUpdate(message.data);
        return;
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
      case 'from_computer_agent':
        this.handleFromComputerAgentMessage(message.data);
        break;
      default:
        console.log('Unknown message type from Computer Agent:', message.type);
    }
  }

  /**
   * Handle from_computer_agent messages containing step updates
   */
  handleFromComputerAgentMessage(data) {
    if (data.type === 'step_update') {
      const { task_description, evaluation_previous_goal, next_goal, timestamp } = data;
      
      console.log('\n🤖 Computer Agent Step Update:');
      console.log(`📋 Task: ${task_description}`);
      console.log(`✅ Evaluation: ${evaluation_previous_goal}`);
      console.log(`🎯 Next Goal: ${next_goal}`);
      console.log(`⏰ Time: ${new Date(timestamp * 1000).toLocaleTimeString()}\n`);
      
      // Store the latest update
      this.latestStepUpdate = data;
      
      // Notify registered callbacks if any
      if (this.stepUpdateCallbacks.length > 0) {
        this.stepUpdateCallbacks.forEach(callback => {
          try {
            callback(data);
          } catch (error) {
            console.error('Error in step update callback:', error);
          }
        });
      }
    }
  }

  /**
   * Handle task progress updates
   */
  handleProgressUpdate(data) {
    const { task_id, progress, message, task_type } = data;

    console.log(`Task ${task_id} (${task_type}): ${progress}% - ${message}`);

    // Update active task info
    if (this.activeTasks.has(task_id)) {
      const taskInfo = this.activeTasks.get(task_id);
      taskInfo.progress = progress;
      taskInfo.lastUpdate = Date.now();
      taskInfo.lastMessage = message;
    }

    // Call progress callbacks
    if (this.progressCallbacks.has(task_id)) {
      const callback = this.progressCallbacks.get(task_id);
      try {
        callback(progress, message, task_type);
      } catch (error) {
        console.error('Error in progress callback:', error);
      }
    }
  }

  /**
   * Handle task status updates
   */
  handleTaskStatusUpdate(data) {
    const { task_id, status, event, task_type } = data;

    console.log(`Task ${task_id} (${task_type}): ${status} - ${event}`);

    // Update active task info
    if (this.activeTasks.has(task_id)) {
      const taskInfo = this.activeTasks.get(task_id);
      taskInfo.status = status;
      taskInfo.lastUpdate = Date.now();

      // Remove from active tasks if completed/failed/cancelled
      if (['completed', 'failed', 'cancelled'].includes(status)) {
        this.activeTasks.delete(task_id);
        this.progressCallbacks.delete(task_id);
      }
    }

    // Call task callbacks
    if (this.taskCallbacks.has(task_id)) {
      const callback = this.taskCallbacks.get(task_id);
      try {
        callback(status, event, task_type);
      } catch (error) {
        console.error('Error in task callback:', error);
      }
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
  async sendAction(action, actionData, options = {}) {
    const {
      blocking = true,
      priority = 'normal',
      onProgress = null,
      onStatusChange = null
    } = options;

    const data = {
      action: action,
      blocking: blocking,
      priority: priority,
      ...actionData
    };

    try {
      const response = await this.sendMessage('action', data, true);

      // For non-blocking tasks, setup progress and status callbacks
      if (!blocking && response.success && response.task_id) {
        const taskId = response.task_id;

        // Track the task
        this.activeTasks.set(taskId, {
          action: action,
          status: 'enqueued',
          progress: 0,
          startTime: Date.now(),
          lastUpdate: Date.now()
        });

        // Setup callbacks
        if (onProgress) {
          this.progressCallbacks.set(taskId, onProgress);
        }
        if (onStatusChange) {
          this.taskCallbacks.set(taskId, onStatusChange);
        }

        // Return task info instead of waiting
        return {
          success: true,
          task_id: taskId,
          status: 'enqueued',
          message: `Task ${taskId} enqueued with priority ${priority}`
        };
      }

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
   * Send parallel action (non-blocking)
   */
  async sendParallelAction(action, actionData, callbacks = {}) {
    return await this.sendAction(action, actionData, {
      blocking: false,
      priority: actionData.priority || 'normal',
      ...callbacks
    });
  }

  /**
   * Send urgent action (blocking, high priority)
   */
  async sendUrgentAction(action, actionData) {
    return await this.sendAction(action, actionData, {
      blocking: true,
      priority: 'urgent'
    });
  }

  /**
   * Get task status
   */
  async getTaskStatus(taskId) {
    try {
      const response = await this.sendMessage('get_task_status', { task_id: taskId }, true);
      return response;
    } catch (error) {
      console.error(`Error getting task status for ${taskId}:`, error);
      return { success: false, error: error.message };
    }
  }

  /**
   * Cancel task
   */
  async cancelTask(taskId) {
    try {
      const response = await this.sendMessage('cancel_task', { task_id: taskId }, true);

      // Clean up local tracking
      this.activeTasks.delete(taskId);
      this.progressCallbacks.delete(taskId);
      this.taskCallbacks.delete(taskId);

      return response;
    } catch (error) {
      console.error(`Error cancelling task ${taskId}:`, error);
      return { success: false, error: error.message };
    }
  }

  /**
   * Pause task
   */
  async pauseTask(taskId) {
    try {
      const response = await this.sendMessage('pause_task', { task_id: taskId }, true);
      return response;
    } catch (error) {
      console.error(`Error pausing task ${taskId}:`, error);
      return { success: false, error: error.message };
    }
  }

  /**
   * Resume task
   */
  async resumeTask(taskId) {
    try {
      const response = await this.sendMessage('resume_task', { task_id: taskId }, true);
      return response;
    } catch (error) {
      console.error(`Error resuming task ${taskId}:`, error);
      return { success: false, error: error.message };
    }
  }

  /**
   * Get queue statistics
   */
  async getQueueStats() {
    try {
      const response = await this.sendMessage('get_queue_stats', {}, true);
      return response;
    } catch (error) {
      console.error('Error getting queue stats:', error);
      return { success: false, error: error.message };
    }
  }

  /**
   * Get all active tasks
   */
  getActiveTasks() {
    const tasks = {};
    for (const [taskId, taskInfo] of this.activeTasks.entries()) {
      tasks[taskId] = { ...taskInfo };
    }
    return tasks;
  }

  /**
   * Wait for all active tasks to complete
   */
  async waitForAllTasks(timeout = 60000) {
    const startTime = Date.now();

    while (this.activeTasks.size > 0) {
      if (Date.now() - startTime > timeout) {
        throw new Error('Timeout waiting for tasks to complete');
      }

      await new Promise(resolve => setTimeout(resolve, 1000));
    }

    console.log('All tasks completed');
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
      reconnectAttempts: this.reconnectAttempts,
      activeTasks: this.activeTasks.size,
      parallelProcessingEnabled: this.enableParallelProcessing,
      maxConcurrentTasks: this.maxConcurrentTasks,
      latestStepUpdate: this.latestStepUpdate
    };
  }

  /**
   * Register a callback for step updates from computer agent
   */
  onStepUpdate(callback) {
    if (typeof callback === 'function') {
      this.stepUpdateCallbacks.push(callback);
      
      // If we have a latest update, immediately call the callback
      if (this.latestStepUpdate) {
        try {
          callback(this.latestStepUpdate);
        } catch (error) {
          console.error('Error calling step update callback:', error);
        }
      }
    }
  }

  /**
   * Remove a step update callback
   */
  offStepUpdate(callback) {
    const index = this.stepUpdateCallbacks.indexOf(callback);
    if (index > -1) {
      this.stepUpdateCallbacks.splice(index, 1);
    }
  }

  /**
   * Get the latest step update
   */
  getLatestStepUpdate() {
    return this.latestStepUpdate;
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

  // Enhanced convenience methods for common Computer Agent actions

  /**
   * Navigate to URL
   */
  async navigate(url, options = {}) {
    return await this.sendAction('navigate', { url }, options);
  }

  /**
   * Navigate to URL (parallel)
   */
  async navigateParallel(url, callbacks = {}) {
    return await this.sendParallelAction('navigate', { url }, callbacks);
  }

  /**
   * Fill form
   */
  async fillForm(formData, targetUrl = null, options = {}) {
    return await this.sendAction('advanced_fill_form', {
      form_data: formData,
      target_url: targetUrl
    }, options);
  }

  /**
   * Fill form (parallel)
   */
  async fillFormParallel(formData, targetUrl = null, callbacks = {}) {
    return await this.sendParallelAction('advanced_fill_form', {
      form_data: formData,
      target_url: targetUrl
    }, callbacks);
  }

  /**
   * Smart click element
   */
  async clickElement(elementDescription, clickType = 'single', options = {}) {
    return await this.sendAction('smart_click', {
      element_description: elementDescription,
      click_type: clickType
    }, options);
  }

  /**
   * Smart click element (parallel)
   */
  async clickElementParallel(elementDescription, clickType = 'single', callbacks = {}) {
    return await this.sendParallelAction('smart_click', {
      element_description: elementDescription,
      click_type: clickType
    }, callbacks);
  }

  /**
   * Extract page content
   */
  async extractPageContent(contentType = 'all', options = {}) {
    return await this.sendAction('extract_page_content', {
      content_type: contentType
    }, options);
  }

  /**
   * Extract page content (parallel)
   */
  async extractPageContentParallel(contentType = 'all', callbacks = {}) {
    return await this.sendParallelAction('extract_page_content', {
      content_type: contentType
    }, callbacks);
  }

  /**
   * Extract data (legacy method for backward compatibility)
   */
  async extractData(dataDescription, options = {}) {
    return await this.sendAction('extract_data', {
      data_description: dataDescription
    }, options);
  }

  /**
   * Check page status
   */
  async checkPageStatus(options = {}) {
    return await this.sendAction('check_page_status', {}, options);
  }

  /**
   * Wait for element
   */
  async waitForElement(elementDescription, timeout = 10000, options = {}) {
    return await this.sendAction('wait_for_element', {
      element_description: elementDescription,
      timeout: timeout
    }, options);
  }

  /**
   * Scroll page
   */
  async scrollPage(direction = 'down', amount = 'page', options = {}) {
    return await this.sendAction('scroll_page', {
      direction: direction,
      amount: amount
    }, options);
  }

  /**
   * Take screenshot
   */
  async takeScreenshot(options = {}) {
    return await this.sendAction('take_screenshot', {}, options);
  }

  /**
   * Take screenshot (parallel)
   */
  async takeScreenshotParallel(callbacks = {}) {
    return await this.sendParallelAction('take_screenshot', {}, callbacks);
  }

  /**
   * Execute general task
   */
  async executeTask(taskDescription, options = {}) {
    return await this.sendAction('general_task', {
      task: taskDescription
    }, options);
  }

  /**
   * Execute general task (parallel)
   */
  async executeTaskParallel(taskDescription, callbacks = {}) {
    return await this.sendParallelAction('general_task', {
      task: taskDescription
    }, callbacks);
  }

  /**
   * Handle alert dialog
   */
  async handleAlert(action = 'accept', textInput = null, options = {}) {
    return await this.sendAction('handle_alert', {
      action: action,
      text_input: textInput
    }, options);
  }

  /**
   * Verify form completion
   */
  async verifyForm(formData, options = {}) {
    return await this.sendAction('verify_form', {
      form_data: formData
    }, options);
  }

  // High-level workflow methods

  /**
   * Execute multiple tasks in parallel
   */
  async executeParallelTasks(tasks) {
    const taskPromises = tasks.map(task => {
      const { action, data, callbacks } = task;
      return this.sendParallelAction(action, data, callbacks);
    });

    try {
      const results = await Promise.all(taskPromises);
      return {
        success: true,
        results: results,
        total_tasks: tasks.length
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        total_tasks: tasks.length
      };
    }
  }

  /**
   * Execute a workflow with mixed blocking/non-blocking tasks
   */
  async executeWorkflow(workflow) {
    const results = [];

    for (const step of workflow) {
      const { action, data, blocking = true, wait_for_previous = false } = step;

      if (wait_for_previous && results.length > 0) {
        // Wait for all previous non-blocking tasks
        await this.waitForAllTasks();
      }

      try {
        const result = await this.sendAction(action, data, { blocking });
        results.push(result);
      } catch (error) {
        results.push({ success: false, error: error.message });
        if (step.stop_on_error) {
          break;
        }
      }
    }

    return {
      success: results.every(r => r.success),
      results: results,
      total_steps: workflow.length
    };
  }
}

module.exports = ComputerAgentConnection;