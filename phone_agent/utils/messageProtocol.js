/**
 * Agent Communication Protocol v2.0
 * Standardized message format for Phone Agent ↔ Computer Agent communication
 */

const { v4: uuidv4 } = require('uuid');

/**
 * Message Types Enumeration
 */
const MessageTypes = {
  // Action messages (Phone Agent → Computer Agent)
  ACTION: 'action',
  
  // Response messages (Computer Agent → Phone Agent)
  RESPONSE: 'response',
  
  // Status messages (bidirectional)
  STATUS: 'status',
  HEARTBEAT: 'heartbeat',
  
  // Error handling
  ERROR: 'error',
  RETRY: 'retry',
  
  // Acknowledgments
  ACK: 'ack',
  NACK: 'nack'
};

/**
 * Action Types for Computer Agent operations
 */
const ActionTypes = {
  NAVIGATE: 'navigate',
  FILL_FORM: 'fill_form',
  CLICK_ELEMENT: 'click_element',
  EXTRACT_DATA: 'extract_data',
  TAKE_SCREENSHOT: 'take_screenshot',
  GENERAL_TASK: 'general_task',
  
  // Advanced actions
  WAIT_FOR_ELEMENT: 'wait_for_element',
  SCROLL: 'scroll',
  HOVER: 'hover',
  KEYBOARD_INPUT: 'keyboard_input',
  UPLOAD_FILE: 'upload_file'
};

/**
 * Message Priority Levels
 */
const MessagePriority = {
  LOW: 0,
  NORMAL: 1,
  HIGH: 2,
  URGENT: 3
};

/**
 * Message Status Enumeration
 */
const MessageStatus = {
  PENDING: 'pending',
  SENT: 'sent',
  DELIVERED: 'delivered',
  PROCESSING: 'processing',
  COMPLETED: 'completed',
  FAILED: 'failed',
  TIMEOUT: 'timeout',
  CANCELLED: 'cancelled'
};

/**
 * Error Categories
 */
const ErrorCategories = {
  NETWORK: 'network',
  BROWSER: 'browser',
  ELEMENT_NOT_FOUND: 'element_not_found',
  TIMEOUT: 'timeout',
  VALIDATION: 'validation',
  SYSTEM: 'system',
  USER_INPUT: 'user_input'
};

/**
 * Base Message Structure
 */
class BaseMessage {
  constructor(type, data = {}, options = {}) {
    this.id = options.id || uuidv4();
    this.type = type;
    this.timestamp = options.timestamp || Date.now();
    this.version = '2.0';
    this.priority = options.priority || MessagePriority.NORMAL;
    this.data = data;
    
    // Tracking fields
    this.correlationId = options.correlationId || null;
    this.conversationId = options.conversationId || null;
    this.retryCount = options.retryCount || 0;
    this.maxRetries = options.maxRetries || 3;
    
    // Agent identification
    this.fromAgent = options.fromAgent || 'unknown';
    this.toAgent = options.toAgent || 'unknown';
    
    // Message lifecycle
    this.status = MessageStatus.PENDING;
    this.createdAt = new Date().toISOString();
    this.updatedAt = new Date().toISOString();
    
    // Optional fields
    this.timeout = options.timeout || 30000; // 30 seconds default
    this.tags = options.tags || [];
    this.metadata = options.metadata || {};
  }

  /**
   * Update message status
   */
  updateStatus(status, details = null) {
    this.status = status;
    this.updatedAt = new Date().toISOString();
    if (details) {
      this.metadata.statusDetails = details;
    }
  }

  /**
   * Increment retry count
   */
  incrementRetry() {
    this.retryCount++;
    this.updatedAt = new Date().toISOString();
    return this.retryCount <= this.maxRetries;
  }

  /**
   * Check if message has expired
   */
  isExpired() {
    return Date.now() - this.timestamp > this.timeout;
  }

  /**
   * Serialize message for transmission
   */
  serialize() {
    return JSON.stringify(this, null, 0);
  }

  /**
   * Create a copy of the message
   */
  clone() {
    return new BaseMessage(this.type, this.data, {
      id: this.id,
      timestamp: this.timestamp,
      priority: this.priority,
      correlationId: this.correlationId,
      conversationId: this.conversationId,
      retryCount: this.retryCount,
      maxRetries: this.maxRetries,
      fromAgent: this.fromAgent,
      toAgent: this.toAgent,
      timeout: this.timeout,
      tags: [...this.tags],
      metadata: { ...this.metadata }
    });
  }
}

/**
 * Action Message (Phone Agent → Computer Agent)
 */
class ActionMessage extends BaseMessage {
  constructor(action, actionData, options = {}) {
    const data = {
      action: action,
      actionData: actionData,
      expectedDuration: options.expectedDuration || null,
      validationRules: options.validationRules || null
    };
    
    super(MessageTypes.ACTION, data, {
      ...options,
      fromAgent: 'phone_agent',
      toAgent: 'computer_agent'
    });
    
    this.tags.push('action', action);
  }
}

/**
 * Response Message (Computer Agent → Phone Agent)
 */
class ResponseMessage extends BaseMessage {
  constructor(requestId, success, responseData, options = {}) {
    const data = {
      requestId: requestId,
      success: success,
      result: responseData,
      duration: options.duration || null,
      screenshot: options.screenshot || null,
      logs: options.logs || []
    };
    
    super(MessageTypes.RESPONSE, data, {
      ...options,
      correlationId: requestId,
      fromAgent: 'computer_agent',
      toAgent: 'phone_agent'
    });
    
    this.tags.push('response', success ? 'success' : 'failure');
  }
}

/**
 * Error Message
 */
class ErrorMessage extends BaseMessage {
  constructor(requestId, error, options = {}) {
    const data = {
      requestId: requestId,
      errorCode: error.code || 'UNKNOWN_ERROR',
      errorMessage: error.message,
      errorCategory: error.category || ErrorCategories.SYSTEM,
      stackTrace: error.stack || null,
      context: error.context || {},
      suggestions: error.suggestions || [],
      retryable: error.retryable !== false
    };
    
    super(MessageTypes.ERROR, data, {
      ...options,
      correlationId: requestId,
      priority: MessagePriority.HIGH
    });
    
    this.tags.push('error', data.errorCategory);
  }
}

/**
 * Status Message
 */
class StatusMessage extends BaseMessage {
  constructor(statusType, statusData, options = {}) {
    const data = {
      statusType: statusType,
      status: statusData,
      agentInfo: options.agentInfo || {},
      metrics: options.metrics || {}
    };
    
    super(MessageTypes.STATUS, data, {
      ...options,
      priority: MessagePriority.LOW
    });
    
    this.tags.push('status', statusType);
  }
}

/**
 * Heartbeat Message
 */
class HeartbeatMessage extends BaseMessage {
  constructor(agentId, options = {}) {
    const data = {
      agentId: agentId,
      uptime: process.uptime(),
      memoryUsage: process.memoryUsage(),
      cpuUsage: process.cpuUsage(),
      activeConnections: options.activeConnections || 0,
      queueSize: options.queueSize || 0
    };
    
    super(MessageTypes.HEARTBEAT, data, {
      ...options,
      priority: MessagePriority.LOW,
      timeout: 5000 // Shorter timeout for heartbeats
    });
    
    this.tags.push('heartbeat', agentId);
  }
}

/**
 * Message Factory
 */
class MessageFactory {
  /**
   * Create an action message
   */
  static createAction(action, actionData, options = {}) {
    return new ActionMessage(action, actionData, options);
  }

  /**
   * Create a response message
   */
  static createResponse(requestId, success, responseData, options = {}) {
    return new ResponseMessage(requestId, success, responseData, options);
  }

  /**
   * Create an error message
   */
  static createError(requestId, error, options = {}) {
    return new ErrorMessage(requestId, error, options);
  }

  /**
   * Create a status message
   */
  static createStatus(statusType, statusData, options = {}) {
    return new StatusMessage(statusType, statusData, options);
  }

  /**
   * Create a heartbeat message
   */
  static createHeartbeat(agentId, options = {}) {
    return new HeartbeatMessage(agentId, options);
  }

  /**
   * Create an acknowledgment message
   */
  static createAck(requestId, options = {}) {
    return new BaseMessage(MessageTypes.ACK, { requestId }, {
      ...options,
      correlationId: requestId,
      priority: MessagePriority.HIGH,
      timeout: 5000
    });
  }

  /**
   * Create a negative acknowledgment message
   */
  static createNack(requestId, reason, options = {}) {
    return new BaseMessage(MessageTypes.NACK, { 
      requestId, 
      reason 
    }, {
      ...options,
      correlationId: requestId,
      priority: MessagePriority.HIGH,
      timeout: 5000
    });
  }

  /**
   * Parse received message
   */
  static parseMessage(rawMessage) {
    try {
      const messageData = JSON.parse(rawMessage);
      
      // Validate message structure
      if (!messageData.id || !messageData.type || !messageData.version) {
        throw new Error('Invalid message format: missing required fields');
      }
      
      // Check version compatibility
      if (messageData.version !== '2.0') {
        console.warn(`Message version mismatch: expected 2.0, got ${messageData.version}`);
      }
      
      // Create appropriate message object
      const message = new BaseMessage(messageData.type, messageData.data, {
        id: messageData.id,
        timestamp: messageData.timestamp,
        priority: messageData.priority,
        correlationId: messageData.correlationId,
        conversationId: messageData.conversationId,
        retryCount: messageData.retryCount,
        maxRetries: messageData.maxRetries,
        fromAgent: messageData.fromAgent,
        toAgent: messageData.toAgent,
        timeout: messageData.timeout,
        tags: messageData.tags,
        metadata: messageData.metadata
      });
      
      // Restore message state
      message.status = messageData.status;
      message.createdAt = messageData.createdAt;
      message.updatedAt = messageData.updatedAt;
      
      return message;
    } catch (error) {
      throw new Error(`Failed to parse message: ${error.message}`);
    }
  }

  /**
   * Validate message structure
   */
  static validateMessage(message) {
    const errors = [];
    
    if (!message.id) errors.push('Missing message ID');
    if (!message.type) errors.push('Missing message type');
    if (!message.timestamp) errors.push('Missing timestamp');
    if (!message.fromAgent) errors.push('Missing fromAgent');
    if (!message.toAgent) errors.push('Missing toAgent');
    
    // Type-specific validation
    if (message.type === MessageTypes.ACTION) {
      if (!message.data.action) errors.push('Action message missing action type');
    }
    
    if (message.type === MessageTypes.RESPONSE) {
      if (!message.data.requestId) errors.push('Response message missing requestId');
      if (message.data.success === undefined) errors.push('Response message missing success status');
    }
    
    if (message.type === MessageTypes.ERROR) {
      if (!message.data.requestId) errors.push('Error message missing requestId');
      if (!message.data.errorMessage) errors.push('Error message missing errorMessage');
    }
    
    return {
      valid: errors.length === 0,
      errors: errors
    };
  }
}

/**
 * Message Utilities
 */
class MessageUtils {
  /**
   * Create conversation ID for related messages
   */
  static createConversationId() {
    return `conv_${uuidv4()}`;
  }

  /**
   * Extract error from exception
   */
  static extractError(exception, category = ErrorCategories.SYSTEM) {
    return {
      code: exception.code || 'UNKNOWN_ERROR',
      message: exception.message || 'An unknown error occurred',
      category: category,
      stack: exception.stack,
      retryable: exception.retryable !== false
    };
  }

  /**
   * Create timeout error
   */
  static createTimeoutError(operation, timeout) {
    return {
      code: 'TIMEOUT_ERROR',
      message: `Operation '${operation}' timed out after ${timeout}ms`,
      category: ErrorCategories.TIMEOUT,
      retryable: true,
      context: { operation, timeout }
    };
  }

  /**
   * Create validation error
   */
  static createValidationError(field, reason) {
    return {
      code: 'VALIDATION_ERROR',
      message: `Validation failed for field '${field}': ${reason}`,
      category: ErrorCategories.VALIDATION,
      retryable: false,
      context: { field, reason }
    };
  }

  /**
   * Format message for logging
   */
  static formatForLog(message) {
    return {
      id: message.id,
      type: message.type,
      fromAgent: message.fromAgent,
      toAgent: message.toAgent,
      status: message.status,
      timestamp: new Date(message.timestamp).toISOString(),
      retryCount: message.retryCount,
      tags: message.tags
    };
  }
}

module.exports = {
  MessageTypes,
  ActionTypes,
  MessagePriority,
  MessageStatus,
  ErrorCategories,
  BaseMessage,
  ActionMessage,
  ResponseMessage,
  ErrorMessage,
  StatusMessage,
  HeartbeatMessage,
  MessageFactory,
  MessageUtils
};