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
from async_queue_manager import AsyncQueueManager, TaskPriority, TaskStatus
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
        self.queue_manager = AsyncQueueManager(max_concurrent_tasks=3)
        self.is_running = False
        self.status = "initialized"
        self.session_state = {
            "active_sessions": {},
            "conversation_history": [],
            "current_page_context": None,
            "user_preferences": {}
        }
        
        # Register message handlers
        self._register_message_handlers()
        
        # Register task handlers with queue manager
        self._register_task_handlers()
        
        # Setup progress and status callbacks
        self._setup_callbacks()
        
    def _register_message_handlers(self):
        """Register handlers for different message types"""
        self.message_handler.register_handler(MessageTypes.ACTION, self._handle_action_message)
        self.message_handler.register_handler(MessageTypes.HEARTBEAT, self._handle_heartbeat)
        self.message_handler.register_handler(MessageTypes.STATUS, self._handle_status_request)
        self.message_handler.register_handler("get_task_status", self._handle_get_task_status)
        self.message_handler.register_handler("cancel_task", self._handle_cancel_task)
        self.message_handler.register_handler("pause_task", self._handle_pause_task)
        self.message_handler.register_handler("resume_task", self._handle_resume_task)
        self.message_handler.register_handler("get_queue_stats", self._handle_get_queue_stats)
    
    def _register_task_handlers(self):
        """Register task handlers with the queue manager"""
        self.queue_manager.register_task_handler(MessageTypes.NAVIGATE, self._execute_navigate_task)
        self.queue_manager.register_task_handler(MessageTypes.FILL_FORM, self._execute_fill_form_task)
        self.queue_manager.register_task_handler(MessageTypes.ADVANCED_FILL_FORM, self._execute_fill_form_task)
        self.queue_manager.register_task_handler(MessageTypes.CLICK_ELEMENT, self._execute_click_task)
        self.queue_manager.register_task_handler(MessageTypes.SMART_CLICK, self._execute_smart_click_task)
        self.queue_manager.register_task_handler(MessageTypes.EXTRACT_DATA, self._execute_extract_data_task)
        self.queue_manager.register_task_handler(MessageTypes.EXTRACT_PAGE_CONTENT, self._execute_extract_content_task)
        self.queue_manager.register_task_handler(MessageTypes.TAKE_SCREENSHOT, self._execute_screenshot_task)
        self.queue_manager.register_task_handler(MessageTypes.CHECK_PAGE_STATUS, self._execute_page_status_task)
        self.queue_manager.register_task_handler(MessageTypes.WAIT_FOR_ELEMENT, self._execute_wait_element_task)
        self.queue_manager.register_task_handler(MessageTypes.SCROLL_PAGE, self._execute_scroll_task)
        self.queue_manager.register_task_handler(MessageTypes.HANDLE_ALERT, self._execute_alert_task)
        self.queue_manager.register_task_handler(MessageTypes.VERIFY_FORM, self._execute_verify_form_task)
        self.queue_manager.register_task_handler(MessageTypes.GENERAL_TASK, self._execute_general_task)
    
    def _setup_callbacks(self):
        """Setup progress and status callbacks"""
        self.queue_manager.add_progress_callback(self._on_task_progress)
        self.queue_manager.add_status_callback(self._on_task_status_change)
    
    async def start(self, mode: str = "websocket", phone_agent_url: Optional[str] = None):
        """Start the agent in specified mode"""
        try:
            logger.info(f"Starting Computer Agent in {mode} mode")
            self.status = "starting"
            
            # Start browser
            browser_started = await self.browser_controller.start_browser()
            if not browser_started:
                raise Exception("Failed to start browser")
            
            # Start queue manager
            await self.queue_manager.start()
            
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
            
            # Set websocket client in browser controller
            self.browser_controller.set_websocket_client(self.websocket_client)
            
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
            
            # Stop queue manager
            await self.queue_manager.stop()
            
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
        """Handle action messages from Phone Agent with parallel processing"""
        try:
            action_type = message.data.get("action")
            priority_str = message.data.get("priority", "normal")
            is_blocking = message.data.get("blocking", False)
            
            # Parse priority
            priority_map = {
                "low": TaskPriority.LOW,
                "normal": TaskPriority.NORMAL, 
                "high": TaskPriority.HIGH,
                "urgent": TaskPriority.URGENT
            }
            priority = priority_map.get(priority_str.lower(), TaskPriority.NORMAL)
            
            logger.info(f"Handling action: {action_type} (priority: {priority.name}, blocking: {is_blocking})")
            
            if is_blocking:
                # Execute immediately for blocking actions
                result = await self._execute_action_directly(action_type, message.data)
                
                # Send result back to Phone Agent
                if self.websocket_client:
                    await self.websocket_client.send_result(
                        message.id,
                        result.get("success", False),
                        result,
                        result.get("error")
                    )
            else:
                # Enqueue for parallel processing
                task_id = await self.queue_manager.enqueue_task(
                    task_type=action_type,
                    task_data={
                        **message.data,
                        "original_message_id": message.id,
                        "from_agent": message.from_agent
                    },
                    priority=priority,
                    callback=self._task_completion_callback
                )
                
                # Send immediate acknowledgment with task ID
                if self.websocket_client:
                    await self.websocket_client.send_result(
                        message.id,
                        True,
                        {
                            "task_id": task_id,
                            "status": "enqueued",
                            "message": f"任务已入队，ID: {task_id}",
                            "priority": priority.name
                        }
                    )
            
            return None  # Response already sent
            
        except Exception as e:
            error_msg = f"Error handling action: {e}"
            logger.error(error_msg)
            
            if self.websocket_client:
                await self.websocket_client.send_error(message.id, error_msg)
            
            return None
    
    async def _execute_action_directly(self, action_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute action directly without queueing"""
        if action_type == MessageTypes.NAVIGATE:
            return await self.browser_controller.navigate_to_url(data.get("url"))
        elif action_type in [MessageTypes.FILL_FORM, MessageTypes.ADVANCED_FILL_FORM]:
            return await self.browser_controller.fill_form(data.get("form_data", {}), data.get("target_url"))
        elif action_type == MessageTypes.CLICK_ELEMENT:
            return await self.browser_controller.click_element(data.get("element_description"))
        elif action_type == MessageTypes.SMART_CLICK:
            return await self.browser_controller.smart_click(data.get("element_description"), data.get("click_type", "single"))
        elif action_type == MessageTypes.EXTRACT_DATA:
            return await self.browser_controller.extract_page_data(data.get("data_description"))
        elif action_type == MessageTypes.EXTRACT_PAGE_CONTENT:
            return await self.browser_controller.extract_page_content(data.get("content_type", "all"))
        elif action_type == MessageTypes.TAKE_SCREENSHOT:
            return await self.browser_controller.take_screenshot()
        elif action_type == MessageTypes.CHECK_PAGE_STATUS:
            return await self.browser_controller.check_page_status()
        elif action_type == MessageTypes.WAIT_FOR_ELEMENT:
            return await self.browser_controller.wait_for_element(data.get("element_description"), data.get("timeout", 10000))
        elif action_type == MessageTypes.SCROLL_PAGE:
            return await self.browser_controller.scroll_page(data.get("direction", "down"), data.get("amount", "page"))
        elif action_type == MessageTypes.HANDLE_ALERT:
            return await self.browser_controller.handle_alert_dialog(data.get("action", "accept"), data.get("text_input"))
        elif action_type == MessageTypes.VERIFY_FORM:
            return await self.browser_controller.verify_form_completion(data.get("form_data", {}))
        elif action_type == MessageTypes.GENERAL_TASK:
            return await self.browser_controller.execute_general_task(data.get("task"))
        else:
            return {
                "success": False,
                "error": f"Unknown action type: {action_type}",
                "message": f"不支持的操作类型: {action_type}"
            }
    
    async def _task_completion_callback(self, task_id: str, result: Optional[Dict[str, Any]], error: Optional[str]):
        """Callback when a queued task completes"""
        try:
            # Get task info to find original message ID
            task_status = await self.queue_manager.get_task_status(task_id)
            if not task_status:
                logger.error(f"Could not find task status for {task_id}")
                return
            
            original_message_id = task_status["data"].get("original_message_id")
            if not original_message_id:
                logger.error(f"No original message ID found for task {task_id}")
                return
            
            # Send result back to Phone Agent
            if self.websocket_client:
                if error:
                    await self.websocket_client.send_error(original_message_id, error)
                else:
                    # Add task info to result
                    enhanced_result = result or {}
                    enhanced_result.update({
                        "task_id": task_id,
                        "task_status": "completed",
                        "execution_time": task_status.get("completed_at", 0) - task_status.get("started_at", 0)
                    })
                    
                    await self.websocket_client.send_result(
                        original_message_id,
                        enhanced_result.get("success", True),
                        enhanced_result,
                        enhanced_result.get("error")
                    )
        
        except Exception as e:
            logger.error(f"Error in task completion callback: {e}")
    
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
    
    # New handlers for parallel processing management
    async def _handle_get_task_status(self, message: Message) -> Optional[str]:
        """Handle get task status request"""
        task_id = message.data.get("task_id")
        if not task_id:
            return self.message_handler.create_response(
                message.id, message.from_agent, False, 
                error="Task ID is required"
            )
        
        task_status = await self.queue_manager.get_task_status(task_id)
        return self.message_handler.create_response(
            message.id, message.from_agent, True, task_status
        )
    
    async def _handle_cancel_task(self, message: Message) -> Optional[str]:
        """Handle cancel task request"""
        task_id = message.data.get("task_id")
        if not task_id:
            return self.message_handler.create_response(
                message.id, message.from_agent, False,
                error="Task ID is required"
            )
        
        cancelled = await self.queue_manager.cancel_task(task_id)
        return self.message_handler.create_response(
            message.id, message.from_agent, cancelled,
            {"cancelled": cancelled, "task_id": task_id}
        )
    
    async def _handle_pause_task(self, message: Message) -> Optional[str]:
        """Handle pause task request"""
        task_id = message.data.get("task_id")
        if not task_id:
            return self.message_handler.create_response(
                message.id, message.from_agent, False,
                error="Task ID is required"
            )
        
        paused = await self.queue_manager.pause_task(task_id)
        return self.message_handler.create_response(
            message.id, message.from_agent, paused,
            {"paused": paused, "task_id": task_id}
        )
    
    async def _handle_resume_task(self, message: Message) -> Optional[str]:
        """Handle resume task request"""
        task_id = message.data.get("task_id")
        if not task_id:
            return self.message_handler.create_response(
                message.id, message.from_agent, False,
                error="Task ID is required"
            )
        
        resumed = await self.queue_manager.resume_task(task_id)
        return self.message_handler.create_response(
            message.id, message.from_agent, resumed,
            {"resumed": resumed, "task_id": task_id}
        )
    
    async def _handle_get_queue_stats(self, message: Message) -> Optional[str]:
        """Handle get queue stats request"""
        stats = self.queue_manager.get_queue_stats()
        active_tasks = await self.queue_manager.get_active_tasks()
        pending_tasks = await self.queue_manager.get_pending_tasks()
        
        enhanced_stats = {
            **stats,
            "active_tasks": active_tasks,
            "pending_tasks": pending_tasks
        }
        
        return self.message_handler.create_response(
            message.id, message.from_agent, True, enhanced_stats
        )
    
    # Task execution methods for queue processing
    async def _execute_navigate_task(self, data: Dict[str, Any], progress_updater):
        """Execute navigation task"""
        await progress_updater(10, "开始导航...")
        url = data.get("url")
        if not url:
            raise ValueError("URL is required")
        
        await progress_updater(50, f"导航到 {url}...")
        result = await self.browser_controller.navigate_to_url(url)
        await progress_updater(100, "导航完成")
        return result
    
    async def _execute_fill_form_task(self, data: Dict[str, Any], progress_updater):
        """Execute form filling task"""
        await progress_updater(10, "开始填写表单...")
        form_data = data.get("form_data", {})
        target_url = data.get("target_url")
        
        if not form_data:
            raise ValueError("Form data is required")
        
        await progress_updater(30, "分析表单字段...")
        if target_url:
            await progress_updater(50, f"导航到 {target_url}...")
        
        await progress_updater(70, "填写表单字段...")
        result = await self.browser_controller.fill_form(form_data, target_url)
        await progress_updater(100, "表单填写完成")
        return result
    
    async def _execute_click_task(self, data: Dict[str, Any], progress_updater):
        """Execute click task"""
        await progress_updater(20, "查找元素...")
        element_description = data.get("element_description")
        if not element_description:
            raise ValueError("Element description is required")
        
        await progress_updater(60, f"点击 {element_description}...")
        result = await self.browser_controller.click_element(element_description)
        await progress_updater(100, "点击完成")
        return result
    
    async def _execute_smart_click_task(self, data: Dict[str, Any], progress_updater):
        """Execute smart click task"""
        await progress_updater(20, "智能查找元素...")
        element_description = data.get("element_description")
        click_type = data.get("click_type", "single")
        
        if not element_description:
            raise ValueError("Element description is required")
        
        await progress_updater(60, f"执行{click_type}点击...")
        result = await self.browser_controller.smart_click(element_description, click_type)
        await progress_updater(100, "智能点击完成")
        return result
    
    async def _execute_extract_data_task(self, data: Dict[str, Any], progress_updater):
        """Execute data extraction task"""
        await progress_updater(20, "开始数据提取...")
        data_description = data.get("data_description")
        if not data_description:
            raise ValueError("Data description is required")
        
        await progress_updater(70, f"提取 {data_description}...")
        result = await self.browser_controller.extract_page_data(data_description)
        await progress_updater(100, "数据提取完成")
        return result
    
    async def _execute_extract_content_task(self, data: Dict[str, Any], progress_updater):
        """Execute content extraction task"""
        await progress_updater(30, "分析页面内容...")
        content_type = data.get("content_type", "all")
        
        await progress_updater(70, f"提取{content_type}内容...")
        result = await self.browser_controller.extract_page_content(content_type)
        await progress_updater(100, "内容提取完成")
        return result
    
    async def _execute_screenshot_task(self, data: Dict[str, Any], progress_updater):
        """Execute screenshot task"""
        await progress_updater(50, "准备截图...")
        result = await self.browser_controller.take_screenshot()
        await progress_updater(100, "截图完成")
        return result
    
    async def _execute_page_status_task(self, data: Dict[str, Any], progress_updater):
        """Execute page status check task"""
        await progress_updater(50, "检查页面状态...")
        result = await self.browser_controller.check_page_status()
        await progress_updater(100, "状态检查完成")
        return result
    
    async def _execute_wait_element_task(self, data: Dict[str, Any], progress_updater):
        """Execute wait for element task"""
        element_description = data.get("element_description")
        timeout = data.get("timeout", 10000)
        
        if not element_description:
            raise ValueError("Element description is required")
        
        await progress_updater(20, f"等待元素 {element_description}...")
        result = await self.browser_controller.wait_for_element(element_description, timeout)
        await progress_updater(100, "元素等待完成")
        return result
    
    async def _execute_scroll_task(self, data: Dict[str, Any], progress_updater):
        """Execute scroll task"""
        direction = data.get("direction", "down")
        amount = data.get("amount", "page")
        
        await progress_updater(50, f"滚动页面 {direction}...")
        result = await self.browser_controller.scroll_page(direction, amount)
        await progress_updater(100, "页面滚动完成")
        return result
    
    async def _execute_alert_task(self, data: Dict[str, Any], progress_updater):
        """Execute alert handling task"""
        action = data.get("action", "accept")
        text_input = data.get("text_input")
        
        await progress_updater(50, f"处理对话框: {action}...")
        result = await self.browser_controller.handle_alert_dialog(action, text_input)
        await progress_updater(100, "对话框处理完成")
        return result
    
    async def _execute_verify_form_task(self, data: Dict[str, Any], progress_updater):
        """Execute form verification task"""
        form_data = data.get("form_data", {})
        if not form_data:
            raise ValueError("Form data is required")
        
        await progress_updater(30, "开始表单验证...")
        await progress_updater(70, "检查表单字段...")
        result = await self.browser_controller.verify_form_completion(form_data)
        await progress_updater(100, "表单验证完成")
        return result
    
    async def _execute_general_task(self, data: Dict[str, Any], progress_updater):
        """Execute general task"""
        task_description = data.get("task")
        if not task_description:
            raise ValueError("Task description is required")
        
        await progress_updater(10, f"开始执行任务: {task_description}")
        await progress_updater(30, "分析任务要求...")
        result = await self.browser_controller.execute_general_task(task_description)
        await progress_updater(100, "任务执行完成")
        return result
    
    # Progress and status callbacks
    async def _on_task_progress(self, task_id: str, progress: float, message: str, task_info: Dict[str, Any]):
        """Handle task progress updates"""
        if self.websocket_client:
            try:
                progress_message = self.message_handler.create_message(
                    "phone_agent",
                    "progress_update",
                    {
                        "task_id": task_id,
                        "progress": progress,
                        "message": message,
                        "task_type": task_info.get("type", "unknown"),
                        "timestamp": datetime.now().timestamp()
                    }
                )
                await self.websocket_client.send_raw_message(progress_message)
            except Exception as e:
                logger.error(f"Failed to send progress update: {e}")
    
    async def _on_task_status_change(self, task_id: str, status: str, event: str, task_info: Dict[str, Any]):
        """Handle task status changes"""
        if self.websocket_client:
            try:
                status_message = self.message_handler.create_message(
                    "phone_agent",
                    "status_update",
                    {
                        "task_id": task_id,
                        "status": status,
                        "event": event,
                        "task_type": task_info.get("type", "unknown"),
                        "timestamp": datetime.now().timestamp()
                    }
                )
                await self.websocket_client.send_raw_message(status_message)
            except Exception as e:
                logger.error(f"Failed to send status update: {e}")
    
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
        """Get current agent status with parallel processing info"""
        browser_status = self.browser_controller.get_status()
        websocket_status = self.websocket_client.get_connection_status() if self.websocket_client else {"connected": False}
        queue_stats = self.queue_manager.get_queue_stats()
        
        return {
            "agent_status": self.status,
            "is_running": self.is_running,
            "browser": browser_status,
            "websocket": websocket_status,
            "queue": queue_stats,
            "session_state": {
                "active_sessions_count": len(self.session_state["active_sessions"]),
                "conversation_history_count": len(self.session_state["conversation_history"]),
                "has_page_context": self.session_state["current_page_context"] is not None
            },
            "message_history_count": len(self.message_handler.get_message_history()),
            "timestamp": datetime.now().timestamp()
        }
    
    async def save_session_state(self, session_id: str = "default") -> Dict[str, Any]:
        """Save current session state"""
        try:
            # Get current page context
            current_url = await self.browser_controller.get_current_url()
            page_status = await self.browser_controller.check_page_status()
            
            session_data = {
                "session_id": session_id,
                "timestamp": datetime.now().timestamp(),
                "page_context": {
                    "url": current_url,
                    "status": page_status
                },
                "conversation_history": self.session_state["conversation_history"][-50:],  # Keep last 50 messages
                "queue_stats": self.queue_manager.get_queue_stats()
            }
            
            self.session_state["active_sessions"][session_id] = session_data
            logger.info(f"Saved session state for session {session_id}")
            
            return {
                "success": True,
                "session_id": session_id,
                "message": f"会话状态已保存: {session_id}"
            }
            
        except Exception as e:
            logger.error(f"Failed to save session state: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"保存会话状态失败: {str(e)}"
            }
    
    async def restore_session_state(self, session_id: str = "default") -> Dict[str, Any]:
        """Restore session state"""
        try:
            if session_id not in self.session_state["active_sessions"]:
                return {
                    "success": False,
                    "error": "Session not found",
                    "message": f"未找到会话: {session_id}"
                }
            
            session_data = self.session_state["active_sessions"][session_id]
            
            # Restore conversation history
            self.session_state["conversation_history"] = session_data["conversation_history"]
            
            # Try to restore page context
            page_context = session_data["page_context"]
            if page_context["url"] and page_context["url"] != "Browser not started":
                nav_result = await self.browser_controller.navigate_to_url(page_context["url"])
                if not nav_result["success"]:
                    logger.warning(f"Failed to restore page: {page_context['url']}")
            
            self.session_state["current_page_context"] = page_context
            
            logger.info(f"Restored session state for session {session_id}")
            
            return {
                "success": True,
                "session_id": session_id,
                "restored_url": page_context["url"],
                "conversation_count": len(session_data["conversation_history"]),
                "message": f"会话状态已恢复: {session_id}"
            }
            
        except Exception as e:
            logger.error(f"Failed to restore session state: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"恢复会话状态失败: {str(e)}"
            }
    
    async def update_conversation_history(self, message: Dict[str, Any]):
        """Update conversation history"""
        self.session_state["conversation_history"].append({
            "timestamp": datetime.now().timestamp(),
            "message": message
        })
        
        # Keep only last 100 messages
        if len(self.session_state["conversation_history"]) > 100:
            self.session_state["conversation_history"] = self.session_state["conversation_history"][-100:]
    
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