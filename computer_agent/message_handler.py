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

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Message(BaseModel):
    """Message model for communication between agents"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=lambda: datetime.now().timestamp())
    from_agent: str = Field(..., description="Source agent name")
    to_agent: str = Field(..., description="Target agent name")
    type: str = Field(..., description="Message type")
    data: Dict[str, Any] = Field(default_factory=dict)

class MessageHandler:
    """Handles message processing and routing"""
    
    def __init__(self):
        self.message_handlers: Dict[str, Callable] = {}
        self.message_history: list = []
        self.pending_responses: Dict[str, asyncio.Future] = {}
        
    def register_handler(self, message_type: str, handler: Callable):
        """Register a handler for a specific message type"""
        self.message_handlers[message_type] = handler
        logger.info(f"Registered handler for message type: {message_type}")
        
    async def process_message(self, raw_message: str) -> Optional[Dict[str, Any]]:
        """Process incoming message"""
        try:
            # Parse message
            message_data = json.loads(raw_message)
            message = Message(**message_data)
            
            # Store in history
            self.message_history.append(message)
            logger.info(f"Received message: {message.type} from {message.from_agent}")
            
            # Check if this is a response to a pending request
            if message.type == 'response' and message.data.get('request_id'):
                request_id = message.data['request_id']
                if request_id in self.pending_responses:
                    future = self.pending_responses.pop(request_id)
                    future.set_result(message.data)
                    return None
            
            # Route to appropriate handler
            handler = self.message_handlers.get(message.type)
            if handler:
                result = await handler(message)
                return result
            else:
                logger.warning(f"No handler found for message type: {message.type}")
                return self.create_error_response(
                    message.id, 
                    f"Unknown message type: {message.type}"
                )
                
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse message JSON: {e}")
            return self.create_error_response(None, "Invalid JSON format")
        except Exception as e:
            logger.error(f"Error processing message: {e}")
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
        logger.info("Message history cleared")

# Message type constants
class MessageTypes:
    """Constants for message types"""
    ACTION = "action"
    RESULT = "result"
    ERROR = "error"
    STATUS = "status"
    RESPONSE = "response"
    HEARTBEAT = "heartbeat"
    
    # Specific action types
    FILL_FORM = "fill_form"
    NAVIGATE = "navigate"
    CLICK_ELEMENT = "click_element"
    EXTRACT_DATA = "extract_data"
    TAKE_SCREENSHOT = "take_screenshot"
    GENERAL_TASK = "general_task"
    
    # Enhanced action types for Phase 2
    CHECK_PAGE_STATUS = "check_page_status"
    WAIT_FOR_ELEMENT = "wait_for_element"
    EXTRACT_PAGE_CONTENT = "extract_page_content"
    SMART_CLICK = "smart_click"
    SCROLL_PAGE = "scroll_page"
    HANDLE_ALERT = "handle_alert"
    VERIFY_FORM = "verify_form"
    ADVANCED_FILL_FORM = "advanced_fill_form"