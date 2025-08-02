"""
Message Handler for Computer Agent
Handles message parsing, validation and routing
"""
import json
import uuid
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional, Callable
from pydantic import BaseModel, Field
import logging
from enum import Enum

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageTypes(str, Enum):
    """Message type enumeration"""
    ACTION = "action"
    RESPONSE = "response"
    STATUS = "status"
    HEARTBEAT = "heartbeat"
    ERROR = "error"
    RETRY = "retry"
    ACK = "ack"
    NACK = "nack"

class MessageStatus(str, Enum):
    """Message status enumeration"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"

class MessagePriority(int, Enum):
    """Message priority levels"""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3

class ErrorCategory(str, Enum):
    """Error category enumeration"""
    NETWORK = "network"
    BROWSER = "browser"
    ELEMENT_NOT_FOUND = "element_not_found"
    TIMEOUT = "timeout"
    VALIDATION = "validation"
    SYSTEM = "system"
    USER_INPUT = "user_input"

class Message(BaseModel):
    """Enhanced message model for communication between agents"""
    # Core fields
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str = Field(..., description="Message type")
    timestamp: float = Field(default_factory=lambda: datetime.now().timestamp())
    version: str = Field(default="2.0", description="Protocol version")
    
    # Agent identification
    from_agent: str = Field(..., description="Source agent name")
    to_agent: str = Field(..., description="Target agent name")
    
    # Message content
    data: Dict[str, Any] = Field(default_factory=dict)
    
    # Tracking and correlation
    correlation_id: Optional[str] = Field(None, description="Correlation ID for request/response matching")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for related messages")
    
    # Message properties
    priority: int = Field(MessagePriority.NORMAL, description="Message priority")
    status: str = Field(MessageStatus.PENDING, description="Message status")
    retry_count: int = Field(0, description="Number of retry attempts")
    max_retries: int = Field(3, description="Maximum retry attempts")
    timeout: int = Field(30000, description="Message timeout in milliseconds")
    
    # Metadata
    tags: list = Field(default_factory=list, description="Message tags")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())

    def update_status(self, status: str, details: Optional[Dict] = None):
        """Update message status with timestamp"""
        self.status = status
        self.updated_at = datetime.now().isoformat()
        if details:
            self.metadata.update(details)

    def increment_retry(self) -> bool:
        """Increment retry count and return if retries are available"""
        self.retry_count += 1
        self.updated_at = datetime.now().isoformat()
        return self.retry_count <= self.max_retries

    def is_expired(self) -> bool:
        """Check if message has expired"""
        return (datetime.now().timestamp() * 1000 - self.timestamp * 1000) > self.timeout

class MessageHandler:
    """Enhanced message processing and routing with v2.0 protocol support"""
    
    def __init__(self):
        self.message_handlers: Dict[str, Callable] = {}
        self.message_history: list = []
        self.pending_responses: Dict[str, asyncio.Future] = {}
        self.retry_queue: Dict[str, Message] = {}
        
        # Performance tracking
        self.metrics = {
            'messages_processed': 0,
            'messages_sent': 0,
            'errors': 0,
            'retries': 0,
            'avg_processing_time': 0.0
        }
        
        # Conversation tracking
        self.conversations: Dict[str, list] = {}
        
    def register_handler(self, message_type: str, handler: Callable):
        """Register a handler for a specific message type"""
        self.message_handlers[message_type] = handler
        logger.info(f"Registered handler for message type: {message_type}")
        
    async def process_message(self, raw_message: str) -> Optional[Dict[str, Any]]:
        """Process incoming message with enhanced protocol support"""
        start_time = datetime.now()
        
        try:
            # Parse message
            message_data = json.loads(raw_message)
            message = Message(**message_data)
            
            # Validate message
            validation_result = self.validate_message(message)
            if not validation_result['valid']:
                logger.error(f"Invalid message: {validation_result['errors']}")
                return self.create_error_response(
                    message.id, 
                    f"Invalid message format: {', '.join(validation_result['errors'])}"
                )
            
            # Update metrics
            self.metrics['messages_processed'] += 1
            
            # Store in history and conversation
            self.message_history.append(message)
            if message.conversation_id:
                if message.conversation_id not in self.conversations:
                    self.conversations[message.conversation_id] = []
                self.conversations[message.conversation_id].append(message)
            
            logger.info(f"Processing message: {message.type} ({message.id}) from {message.from_agent}")
            
            # Handle acknowledgment requests
            if message.priority >= MessagePriority.HIGH:
                await self.send_acknowledgment(message)
            
            # Check if this is a response to a pending request
            if message.type == MessageTypes.RESPONSE and message.correlation_id:
                if message.correlation_id in self.pending_responses:
                    future = self.pending_responses.pop(message.correlation_id)
                    future.set_result(message.data)
                    return None
            
            # Handle retry messages
            if message.type == MessageTypes.RETRY:
                return await self.handle_retry_message(message)
            
            # Route to appropriate handler
            handler = self.message_handlers.get(message.type)
            if handler:
                try:
                    message.update_status(MessageStatus.PROCESSING)
                    result = await handler(message)
                    
                    # Update processing time metrics
                    processing_time = (datetime.now() - start_time).total_seconds()
                    self.update_processing_metrics(processing_time)
                    
                    return result
                except Exception as handler_error:
                    logger.error(f"Handler error for {message.type}: {handler_error}")
                    message.update_status(MessageStatus.FAILED)
                    
                    return self.create_error_response(
                        message.id,
                        f"Handler error: {str(handler_error)}",
                        {
                            'error_code': 'HANDLER_ERROR',
                            'error_category': ErrorCategory.SYSTEM,
                            'retryable': True
                        }
                    )
            else:
                logger.warning(f"No handler found for message type: {message.type}")
                return self.create_nack_response(
                    message.id, 
                    f"No handler for message type: {message.type}"
                )
                
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse message JSON: {e}")
            self.metrics['errors'] += 1
            return self.create_error_response(None, "Invalid JSON format")
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            self.metrics['errors'] += 1
            return self.create_error_response(None, str(e))
    
    def create_message(self, 
                      to_agent: str, 
                      message_type: str, 
                      data: Dict[str, Any],
                      request_id: Optional[str] = None) -> str:
        """Create a new message"""
        message_data = {
            "from_agent": "computer_agent",
            "to_agent": to_agent,
            "type": message_type,
            "data": data
        }
        
        if request_id:
            message_data["data"]["request_id"] = request_id
            
        message = Message(**message_data)
        return json.dumps(message.dict())
    
    def create_response(self, 
                       original_message_id: str,
                       to_agent: str,
                       success: bool = True, 
                       data: Optional[Dict[str, Any]] = None,
                       error: Optional[str] = None) -> str:
        """Create a response message"""
        response_data = {
            "request_id": original_message_id,
            "success": success
        }
        
        if data:
            response_data.update(data)
        if error:
            response_data["error"] = error
            
        return self.create_message(to_agent, "response", response_data)
    
    def create_error_response(self, 
                            original_message_id: Optional[str],
                            error_message: str) -> Dict[str, Any]:
        """Create an error response"""
        return {
            "type": "error",
            "data": {
                "request_id": original_message_id,
                "error": error_message,
                "timestamp": datetime.now().timestamp()
            }
        }
    
    async def wait_for_response(self, request_id: str, timeout: float = 30.0) -> Dict[str, Any]:
        """Wait for a response to a specific request"""
        future = asyncio.Future()
        self.pending_responses[request_id] = future
        
        try:
            result = await asyncio.wait_for(future, timeout)
            return result
        except asyncio.TimeoutError:
            if request_id in self.pending_responses:
                del self.pending_responses[request_id]
            raise asyncio.TimeoutError(f"No response received for request {request_id}")
    
    def get_message_history(self, limit: int = 50) -> list:
        """Get recent message history"""
        return self.message_history[-limit:] if self.message_history else []
    
    def clear_history(self):
        """Clear message history"""
        self.message_history.clear()
        self.conversations.clear()
        logger.info("Message history cleared")

    def validate_message(self, message: Message) -> Dict[str, Any]:
        """Validate message structure and content"""
        errors = []
        
        # Required fields validation
        if not message.id:
            errors.append("Missing message ID")
        if not message.type:
            errors.append("Missing message type")
        if not message.from_agent:
            errors.append("Missing from_agent")
        if not message.to_agent:
            errors.append("Missing to_agent")
        
        # Version validation
        if message.version != "2.0":
            errors.append(f"Unsupported protocol version: {message.version}")
        
        # Type-specific validation
        if message.type == MessageTypes.ACTION:
            if not message.data.get('action'):
                errors.append("Action message missing action type")
        
        if message.type == MessageTypes.RESPONSE:
            if not message.correlation_id:
                errors.append("Response message missing correlation_id")
        
        # Timeout validation
        if message.timeout <= 0:
            errors.append("Invalid timeout value")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }

    async def send_acknowledgment(self, message: Message):
        """Send acknowledgment for high-priority messages"""
        ack_response = self.create_ack_response(message.id)
        # Note: Actual sending would be handled by the calling component
        logger.debug(f"Acknowledging message {message.id}")
        return ack_response

    async def handle_retry_message(self, message: Message) -> Dict[str, Any]:
        """Handle retry requests"""
        original_id = message.data.get('original_message_id')
        if original_id in self.retry_queue:
            original_message = self.retry_queue[original_id]
            logger.info(f"Retrying message {original_id}")
            
            # Re-process the original message
            return await self.process_message(original_message.json())
        else:
            return self.create_error_response(
                message.id,
                f"Original message {original_id} not found in retry queue"
            )

    def update_processing_metrics(self, processing_time: float):
        """Update processing time metrics"""
        if self.metrics['messages_processed'] == 1:
            self.metrics['avg_processing_time'] = processing_time
        else:
            # Calculate running average
            total_messages = self.metrics['messages_processed']
            current_avg = self.metrics['avg_processing_time']
            self.metrics['avg_processing_time'] = (
                (current_avg * (total_messages - 1) + processing_time) / total_messages
            )

    def create_response_message(self, 
                              request_id: str,
                              success: bool,
                              data: Optional[Dict] = None,
                              error_details: Optional[Dict] = None) -> str:
        """Create a standardized response message"""
        response_data = {
            'requestId': request_id,
            'success': success,
            'timestamp': datetime.now().timestamp()
        }
        
        if success and data:
            response_data.update(data)
        elif not success and error_details:
            response_data.update(error_details)
        
        response_message = Message(
            type=MessageTypes.RESPONSE,
            from_agent="computer_agent",
            to_agent="phone_agent",
            correlation_id=request_id,
            data=response_data,
            priority=MessagePriority.NORMAL
        )
        
        return response_message.json()

    def create_ack_response(self, request_id: str) -> str:
        """Create acknowledgment response"""
        ack_message = Message(
            type=MessageTypes.ACK,
            from_agent="computer_agent", 
            to_agent="phone_agent",
            correlation_id=request_id,
            data={'requestId': request_id},
            priority=MessagePriority.HIGH,
            timeout=5000
        )
        
        return ack_message.json()

    def create_nack_response(self, request_id: str, reason: str) -> str:
        """Create negative acknowledgment response"""
        nack_message = Message(
            type=MessageTypes.NACK,
            from_agent="computer_agent",
            to_agent="phone_agent", 
            correlation_id=request_id,
            data={
                'requestId': request_id,
                'reason': reason
            },
            priority=MessagePriority.HIGH,
            timeout=5000
        )
        
        return nack_message.json()

    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        return {
            **self.metrics,
            'message_history_size': len(self.message_history),
            'active_conversations': len(self.conversations),
            'pending_responses': len(self.pending_responses),
            'retry_queue_size': len(self.retry_queue)
        }

    def get_conversation_history(self, conversation_id: str) -> list:
        """Get messages for a specific conversation"""
        return self.conversations.get(conversation_id, [])

# Action type constants for browser operations
class ActionTypes:
    """Constants for action types"""
    NAVIGATE = "navigate"
    FILL_FORM = "fill_form"
    CLICK_ELEMENT = "click_element"
    EXTRACT_DATA = "extract_data"
    TAKE_SCREENSHOT = "take_screenshot"
    GENERAL_TASK = "general_task"
    WAIT_FOR_ELEMENT = "wait_for_element"
    SCROLL = "scroll"
    HOVER = "hover"
    KEYBOARD_INPUT = "keyboard_input"
    UPLOAD_FILE = "upload_file"