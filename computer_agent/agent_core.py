"""
Core Computer Agent Logic
Main agent class that coordinates all components
"""
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from browser_controller import BrowserController
from websocket_client import WebSocketClient
from message_handler import MessageHandler, MessageTypes, Message
from config import config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComputerAgent:
    """Main Computer Agent class"""
    
    def __init__(self):
        self.browser_controller = BrowserController()
        self.websocket_client = None
        self.message_handler = MessageHandler()
        self.is_running = False
        self.status = "initialized"
        
        # Register message handlers
        self._register_message_handlers()
        
    def _register_message_handlers(self):
        """Register handlers for different message types"""
        self.message_handler.register_handler(MessageTypes.ACTION, self._handle_action_message)
        self.message_handler.register_handler(MessageTypes.HEARTBEAT, self._handle_heartbeat)
        self.message_handler.register_handler(MessageTypes.STATUS, self._handle_status_request)
    
    async def start(self, mode: str = "websocket", phone_agent_url: Optional[str] = None):
        """Start the agent in specified mode"""
        try:
            logger.info(f"Starting Computer Agent in {mode} mode")
            self.status = "starting"
            
            # Start browser
            browser_started = await self.browser_controller.start_browser()
            if not browser_started:
                raise Exception("Failed to start browser")
            
            if mode == "websocket":
                await self._start_websocket_mode(phone_agent_url)
            elif mode == "cli":
                await self._start_cli_mode()
            else:
                raise ValueError(f"Unknown mode: {mode}")
                
        except Exception as e:
            logger.error(f"Failed to start agent: {e}")
            self.status = "error"
            raise
    
    async def _start_websocket_mode(self, phone_agent_url: Optional[str] = None):
        """Start in WebSocket mode (connected to Phone Agent)"""
        try:
            # Initialize WebSocket client
            self.websocket_client = WebSocketClient(self._on_message_received)
            
            # Use provided URL or config default
            if phone_agent_url:
                self.websocket_client.uri = phone_agent_url
            
            # Register message handlers with WebSocket client
            for msg_type, handler in self.message_handler.message_handlers.items():
                self.websocket_client.register_message_handler(msg_type, handler)
            
            # Connect to Phone Agent
            connected = await self.websocket_client.connect()
            if not connected:
                raise Exception("Failed to connect to Phone Agent")
            
            self.status = "connected"
            self.is_running = True
            
            logger.info("Computer Agent started in WebSocket mode")
            
            # Start listening for messages
            await self.websocket_client.listen()
            
        except Exception as e:
            logger.error(f"WebSocket mode failed: {e}")
            self.status = "error"
            raise
    
    async def _start_cli_mode(self):
        """Start in CLI mode (independent operation)"""
        from cli_interface import CLIInterface
        
        self.status = "running_cli"
        self.is_running = True
        
        logger.info("Computer Agent started in CLI mode")
        
        # Create and run CLI interface
        cli = CLIInterface(self)
        await cli.run()
    
    async def stop(self):
        """Stop the agent"""
        try:
            logger.info("Stopping Computer Agent")
            self.is_running = False
            self.status = "stopping"
            
            # Disconnect WebSocket if connected
            if self.websocket_client:
                await self.websocket_client.disconnect()
            
            # Stop browser
            await self.browser_controller.stop_browser()
            
            self.status = "stopped"
            logger.info("Computer Agent stopped")
            
        except Exception as e:
            logger.error(f"Error stopping agent: {e}")
    
    async def _on_message_received(self, raw_message: str):
        """Callback for when a message is received from Phone Agent"""
        try:
            logger.info(f"Received message from Phone Agent: {raw_message[:100]}...")
            # Message processing is handled by the WebSocket client and message handler
        except Exception as e:
            logger.error(f"Error processing received message: {e}")
    
    async def _handle_action_message(self, message: Message) -> Optional[str]:
        """Handle action messages from Phone Agent"""
        try:
            action_type = message.data.get("action")
            logger.info(f"Handling action: {action_type}")
            
            # Route to appropriate action handler
            if action_type == MessageTypes.NAVIGATE:
                result = await self._handle_navigate_action(message)
            elif action_type == MessageTypes.FILL_FORM or action_type == MessageTypes.ADVANCED_FILL_FORM:
                result = await self._handle_fill_form_action(message)
            elif action_type == MessageTypes.CLICK_ELEMENT:
                result = await self._handle_click_action(message)
            elif action_type == MessageTypes.SMART_CLICK:
                result = await self._handle_smart_click_action(message)
            elif action_type == MessageTypes.EXTRACT_DATA:
                result = await self._handle_extract_data_action(message)
            elif action_type == MessageTypes.EXTRACT_PAGE_CONTENT:
                result = await self._handle_extract_page_content_action(message)
            elif action_type == MessageTypes.TAKE_SCREENSHOT:
                result = await self._handle_screenshot_action(message)
            elif action_type == MessageTypes.CHECK_PAGE_STATUS:
                result = await self._handle_check_page_status_action(message)
            elif action_type == MessageTypes.WAIT_FOR_ELEMENT:
                result = await self._handle_wait_for_element_action(message)
            elif action_type == MessageTypes.SCROLL_PAGE:
                result = await self._handle_scroll_page_action(message)
            elif action_type == MessageTypes.HANDLE_ALERT:
                result = await self._handle_alert_action(message)
            elif action_type == MessageTypes.VERIFY_FORM:
                result = await self._handle_verify_form_action(message)
            elif action_type == MessageTypes.GENERAL_TASK:
                result = await self._handle_general_task_action(message)
            else:
                result = {
                    "success": False,
                    "error": f"Unknown action type: {action_type}",
                    "message": f"不支持的操作类型: {action_type}"
                }
            
            # Send result back to Phone Agent
            if self.websocket_client:
                await self.websocket_client.send_result(
                    message.id,
                    result.get("success", False),
                    result,
                    result.get("error")
                )
            
            return None  # Response already sent
            
        except Exception as e:
            error_msg = f"Error handling action: {e}"
            logger.error(error_msg)
            
            if self.websocket_client:
                await self.websocket_client.send_error(message.id, error_msg)
            
            return None
    
    async def _handle_navigate_action(self, message: Message) -> Dict[str, Any]:
        """Handle navigation action"""
        url = message.data.get("url")
        if not url:
            return {"success": False, "error": "URL is required", "message": "缺少URL参数"}
        
        return await self.browser_controller.navigate_to_url(url)
    
    async def _handle_fill_form_action(self, message: Message) -> Dict[str, Any]:
        """Handle form filling action"""
        form_data = message.data.get("form_data", {})
        target_url = message.data.get("target_url")
        
        if not form_data:
            return {"success": False, "error": "Form data is required", "message": "缺少表单数据"}
        
        return await self.browser_controller.fill_form(form_data, target_url)
    
    async def _handle_click_action(self, message: Message) -> Dict[str, Any]:
        """Handle click action"""
        element_description = message.data.get("element_description")
        if not element_description:
            return {"success": False, "error": "Element description is required", "message": "缺少元素描述"}
        
        return await self.browser_controller.click_element(element_description)
    
    async def _handle_extract_data_action(self, message: Message) -> Dict[str, Any]:
        """Handle data extraction action"""
        data_description = message.data.get("data_description")
        if not data_description:
            return {"success": False, "error": "Data description is required", "message": "缺少数据描述"}
        
        return await self.browser_controller.extract_page_data(data_description)
    
    async def _handle_screenshot_action(self, message: Message) -> Dict[str, Any]:
        """Handle screenshot action"""
        return await self.browser_controller.take_screenshot()
    
    async def _handle_general_task_action(self, message: Message) -> Dict[str, Any]:
        """Handle general task action"""
        task_description = message.data.get("task")
        if not task_description:
            return {"success": False, "error": "Task description is required", "message": "缺少任务描述"}
        
        return await self.browser_controller.execute_general_task(task_description)
    
    async def _handle_smart_click_action(self, message: Message) -> Dict[str, Any]:
        """Handle smart click action"""
        element_description = message.data.get("element_description")
        click_type = message.data.get("click_type", "single")
        
        if not element_description:
            return {"success": False, "error": "Element description is required", "message": "缺少元素描述"}
        
        return await self.browser_controller.smart_click(element_description, click_type)
    
    async def _handle_extract_page_content_action(self, message: Message) -> Dict[str, Any]:
        """Handle page content extraction action"""
        content_type = message.data.get("content_type", "all")
        return await self.browser_controller.extract_page_content(content_type)
    
    async def _handle_check_page_status_action(self, message: Message) -> Dict[str, Any]:
        """Handle page status check action"""
        return await self.browser_controller.check_page_status()
    
    async def _handle_wait_for_element_action(self, message: Message) -> Dict[str, Any]:
        """Handle wait for element action"""
        element_description = message.data.get("element_description")
        timeout = message.data.get("timeout", 10000)
        
        if not element_description:
            return {"success": False, "error": "Element description is required", "message": "缺少元素描述"}
        
        return await self.browser_controller.wait_for_element(element_description, timeout)
    
    async def _handle_scroll_page_action(self, message: Message) -> Dict[str, Any]:
        """Handle page scroll action"""
        direction = message.data.get("direction", "down")
        amount = message.data.get("amount", "page")
        return await self.browser_controller.scroll_page(direction, amount)
    
    async def _handle_alert_action(self, message: Message) -> Dict[str, Any]:
        """Handle alert dialog action"""
        action = message.data.get("action", "accept")
        text_input = message.data.get("text_input")
        return await self.browser_controller.handle_alert_dialog(action, text_input)
    
    async def _handle_verify_form_action(self, message: Message) -> Dict[str, Any]:
        """Handle form verification action"""
        form_data = message.data.get("form_data", {})
        if not form_data:
            return {"success": False, "error": "Form data is required", "message": "缺少表单数据"}
        
        return await self.browser_controller.verify_form_completion(form_data)
    
    async def _handle_heartbeat(self, message: Message) -> Optional[str]:
        """Handle heartbeat message"""
        response_data = {
            "timestamp": datetime.now().timestamp(),
            "status": self.status,
            "agent_info": self.get_status()
        }
        
        return self.message_handler.create_response(
            message.id,
            "phone_agent",
            True,
            response_data
        )
    
    async def _handle_status_request(self, message: Message) -> Optional[str]:
        """Handle status request"""
        status_data = self.get_status()
        
        return self.message_handler.create_response(
            message.id,
            "phone_agent",
            True,
            status_data
        )
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        browser_status = self.browser_controller.get_status()
        websocket_status = self.websocket_client.get_connection_status() if self.websocket_client else {"connected": False}
        
        return {
            "agent_status": self.status,
            "is_running": self.is_running,
            "browser": browser_status,
            "websocket": websocket_status,
            "message_history_count": len(self.message_handler.get_message_history()),
            "timestamp": datetime.now().timestamp()
        }
    
    async def execute_task(self, task_description: str) -> Dict[str, Any]:
        """Execute a task directly (for CLI mode)"""
        try:
            logger.info(f"Executing task: {task_description}")
            
            # Use general task execution
            result = await self.browser_controller.execute_general_task(task_description)
            
            return result
            
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"任务执行失败: {str(e)}"
            }