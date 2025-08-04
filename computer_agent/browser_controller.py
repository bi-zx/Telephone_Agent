"""
Browser Controller using browser-use framework
Handles all browser operations and interactions
"""
import asyncio
import logging
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
import base64

# Import browser-use components
try:
    from browser_use import Agent as BrowserAgent
    from browser_use.browser import BrowserSession
    from browser_use.controller.service import Controller
    from browser_use.llm.openai.chat import ChatOpenAI
    from browser_use.browser.types import async_playwright
except ImportError as e:
    logging.error(f"Failed to import browser-use: {e}")
    logging.error("Please install browser-use: pip install browser-use")
    raise

from config import config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BrowserController:
    """Controller for browser operations using browser-use framework"""
    
    def __init__(self):
        self.llm = None
        self.controller = None
        self.browser_session = None
        self.browser_agent = None
        self.current_task = None
        self.is_browser_started = False
        self.playwright = None
        self.browser = None
        self.context = None
        self.keep_alive = False
        self.websocket_client = None  # Reference to websocket client
        self._initialize_components()
        
    def _initialize_components(self):
        """Initialize browser-use components"""
        try:
            # Initialize LLM
            if not config.OPENAI_API_KEY:
                raise ValueError("OpenAI API key is required")
                
            self.llm = ChatOpenAI(
                model=config.OPENAI_MODEL,
                api_key=config.OPENAI_API_KEY,
                temperature=0.1
            )
            
            # Initialize controller
            self.controller = Controller()
            
            logger.info("Browser components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize browser components: {e}")
            raise
    
    def set_websocket_client(self, websocket_client):
        """Set the websocket client for sending messages to phone agent"""
        self.websocket_client = websocket_client
        logger.info("WebSocket client set in BrowserController")
    
    async def send_message_to_phone_agent(self, eval_goal: str, next_goal: str, task_description: str = "") -> bool:
        """Send current evaluation and next goal to phone agent"""
        try:
            if not self.websocket_client:
                logger.warning("WebSocket client not set, cannot send message to phone agent")
                return False
            
            from message_handler import MessageHandler
            message_handler = MessageHandler()
            
            # Create message with from_computer_agent data
            message = message_handler.create_message(
                "phone_agent",
                "from_computer_agent",
                {
                    "type": "step_update",
                    "task_description": task_description,
                    "evaluation_previous_goal": eval_goal,
                    "next_goal": next_goal,
                    "timestamp": datetime.now().timestamp()
                }
            )
            
            # Send message
            success = await self.websocket_client.send_raw_message(message)
            
            if success:
                logger.info(f"Sent step update to phone agent - Eval: {eval_goal[:50]}... Next: {next_goal[:50]}...")
            else:
                logger.warning("Failed to send step update to phone agent")
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending message to phone agent: {e}")
            return False
    
    async def start_browser(self, keep_alive: bool = True) -> bool:
        """Start the browser session"""
        try:
            if self.is_browser_started:
                logger.info("Browser session already started")
                return True
            
            self.keep_alive = keep_alive
            
            if keep_alive:
                return await self._start_persistent_browser()
            else:
                return await self._start_single_use_browser()
                
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            return False
    
    async def _start_persistent_browser(self) -> bool:
        """Start a persistent browser session for multiple tasks"""
        try:
            # Initialize playwright
            self.playwright = async_playwright()
            playwright_instance = await self.playwright.start()
            
            # Launch browser
            self.browser = await playwright_instance.chromium.launch(
                headless=config.BROWSER_HEADLESS,
            )
            
            # Create context
            self.context = await self.browser.new_context(
                viewport={
                    'width': config.BROWSER_VIEWPORT_WIDTH,
                    'height': config.BROWSER_VIEWPORT_HEIGHT
                },
                ignore_https_errors=True,
            )
            
            # Create browser session
            self.browser_session = BrowserSession(
                browser_context=self.context,
            )
            
            self.is_browser_started = True
            logger.info("Persistent browser session started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start persistent browser: {e}")
            return False
    
    async def _start_single_use_browser(self) -> bool:
        """Start a single-use browser session"""
        try:
            # Initialize browser session
            self.browser_session = BrowserSession(
                headless=config.BROWSER_HEADLESS,
                viewport={
                    'width': config.BROWSER_VIEWPORT_WIDTH,
                    'height': config.BROWSER_VIEWPORT_HEIGHT
                }
            )
            
            # Force browser session to start by creating a page
            await self._ensure_browser_started()
            self.is_browser_started = True
            logger.info("Browser session started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start single-use browser: {e}")
            return False
    
    async def _ensure_browser_started(self):
        """Ensure browser session is actually started"""
        try:
            # Create a simple navigation to initialize browser
            temp_agent = BrowserAgent(
                task="about:blank",
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
            )
            # Initialize browser session
            await temp_agent._setup_browser()
            logger.info("Browser session initialized")
        except Exception as e:
            logger.warning(f"Browser initialization method failed, will start on first use: {e}")
    
    async def stop_browser(self):
        """Stop the browser session"""
        try:
            if self.is_browser_started:
                if self.keep_alive and self.context:
                    # Close persistent browser components
                    await self.context.close()
                    if self.browser:
                        await self.browser.close()
                    if self.playwright:
                        await self.playwright.stop()
                    logger.info("Persistent browser session closed")
                elif self.browser_session:
                    # Close single-use browser session
                    await self.browser_session.close()
                    logger.info("Browser session closed")
                
                self.is_browser_started = False
                self.browser_session = None
                self.context = None
                self.browser = None
                self.playwright = None
                self.keep_alive = False
                
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
            
    async def restart_browser(self) -> bool:
        """Restart the browser session"""
        try:
            logger.info("Restarting browser session...")
            await self.stop_browser()
            return await self.start_browser()
        except Exception as e:
            logger.error(f"Failed to restart browser: {e}")
            return False
    
    async def navigate_to_url(self, url: str) -> Dict[str, Any]:
        """Navigate to a specific URL"""
        try:
            logger.info(f"Navigating to: {url}")
            
            # Ensure browser is started
            if not self.is_browser_started:
                if not await self.start_browser():
                    return {
                        "success": False,
                        "error": "Failed to start browser",
                        "message": "浏览器启动失败"
                    }
            
            # Check domain restrictions if configured
            if config.ALLOWED_DOMAINS and not self._is_domain_allowed(url):
                return {
                    "success": False,
                    "error": f"Domain not allowed: {url}",
                    "message": "访问的网站不在允许列表中"
                }
            
            # Create a simple navigation task
            task = f"Navigate to {url}"
            
            # Create step hook for navigation
            async def on_step_end(agent):
                """Hook to send step information to phone agent"""
                try:
                    if agent.state.last_model_output:
                        eval_goal = agent.state.last_model_output.evaluation_previous_goal or ""
                        next_goal = agent.state.last_model_output.next_goal or ""
                        
                        # Send to phone agent
                        await self.send_message_to_phone_agent(
                            eval_goal=eval_goal,
                            next_goal=next_goal,
                            task_description=task
                        )
                except Exception as e:
                    logger.error(f"Error in navigation step hook: {e}")
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute navigation with step hook
            result = await agent.run(max_steps=3, on_step_end=on_step_end)
            
            return {
                "success": True,
                "url": url,
                "message": f"已成功导航到 {url}",
                "result": str(result) if result else "Navigation completed"
            }
            
        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"导航失败: {str(e)}"
            }
    
    async def fill_form(self, form_data: Dict[str, Any], target_url: Optional[str] = None) -> Dict[str, Any]:
        """Fill a form with provided data (enhanced with support for different field types)"""
        try:
            logger.info(f"Filling form with data: {list(form_data.keys())}")
            
            # Ensure browser is started
            if not self.is_browser_started:
                if not await self.start_browser():
                    return {
                        "success": False,
                        "error": "Failed to start browser",
                        "message": "浏览器启动失败"
                    }
            
            # Navigate to target URL if provided
            if target_url:
                nav_result = await self.navigate_to_url(target_url)
                if not nav_result["success"]:
                    return nav_result
            
            # Wait for page to load completely
            page_status = await self.check_page_status()
            if not page_status["is_loaded"]:
                logger.warning("Page may not be fully loaded")
            
            # Process different types of form fields
            form_instructions = []
            field_types = {
                "text": [],
                "select": [],
                "radio": [],
                "checkbox": [],
                "file": []
            }
            
            for field_name, field_data in form_data.items():
                if isinstance(field_data, dict):
                    # Field with type specification
                    field_type = field_data.get("type", "text")
                    field_value = field_data.get("value", "")
                    
                    if field_type == "select":
                        instruction = f"Select '{field_value}' from the dropdown/select field '{field_name}'"
                        field_types["select"].append(field_name)
                    elif field_type == "radio":
                        instruction = f"Select the radio button option '{field_value}' for '{field_name}'"
                        field_types["radio"].append(field_name)
                    elif field_type == "checkbox":
                        if isinstance(field_value, list):
                            checked_options = ", ".join(field_value)
                            instruction = f"Check the following checkboxes for '{field_name}': {checked_options}"
                        else:
                            instruction = f"Check the checkbox '{field_name}' if value is '{field_value}'"
                        field_types["checkbox"].append(field_name)
                    elif field_type == "file":
                        instruction = f"Upload file '{field_value}' to the file input field '{field_name}'"
                        field_types["file"].append(field_name)
                    else:
                        # Default to text input
                        instruction = f"Fill the text field '{field_name}' with '{field_value}'"
                        field_types["text"].append(field_name)
                else:
                    # Simple text field
                    instruction = f"Fill the text field '{field_name}' with '{field_data}'"
                    field_types["text"].append(field_name)
                
                form_instructions.append(instruction)
            
            # Create comprehensive form filling task
            task = "Fill the form with the following information:\n" + "\n".join(form_instructions)
            task += "\n\nMake sure to handle different types of form elements appropriately (text inputs, dropdowns, radio buttons, checkboxes, etc.)"
            
            # Create step hook for form filling
            async def on_step_end(agent):
                """Hook to send step information to phone agent"""
                try:
                    if agent.state.last_model_output:
                        eval_goal = agent.state.last_model_output.evaluation_previous_goal or ""
                        next_goal = agent.state.last_model_output.next_goal or ""
                        
                        # Send to phone agent
                        await self.send_message_to_phone_agent(
                            eval_goal=eval_goal,
                            next_goal=next_goal,
                            task_description=f"Form filling: {', '.join(form_data.keys())}"
                        )
                except Exception as e:
                    logger.error(f"Error in form filling step hook: {e}")
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute form filling with more steps for complex forms
            result = await agent.run(max_steps=15, on_step_end=on_step_end)
            
            # Verify form completion
            verification_result = await self.verify_form_completion(form_data)
            
            return {
                "success": True,
                "filled_fields": list(form_data.keys()),
                "field_types": field_types,
                "verification": verification_result,
                "message": f"已成功填写表单字段: {', '.join(form_data.keys())}",
                "result": str(result) if result else "Form filling completed",
                "form_status": "completed" if verification_result.get("success", False) else "partially_completed"
            }
            
        except Exception as e:
            logger.error(f"Form filling failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"表单填写失败: {str(e)}"
            }
    
    async def click_element(self, element_description: str) -> Dict[str, Any]:
        """Click on a specific element"""
        try:
            logger.info(f"Clicking element: {element_description}")
            
            # Ensure browser is started
            if not self.is_browser_started:
                if not await self.start_browser():
                    return {
                        "success": False,
                        "error": "Failed to start browser",
                        "message": "浏览器启动失败"
                    }
            
            task = f"Click on the {element_description}"
            
            # Create step hook for clicking
            async def on_step_end(agent):
                """Hook to send step information to phone agent"""
                try:
                    if agent.state.last_model_output:
                        eval_goal = agent.state.last_model_output.evaluation_previous_goal or ""
                        next_goal = agent.state.last_model_output.next_goal or ""
                        
                        # Send to phone agent
                        await self.send_message_to_phone_agent(
                            eval_goal=eval_goal,
                            next_goal=next_goal,
                            task_description=task
                        )
                except Exception as e:
                    logger.error(f"Error in click step hook: {e}")
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute click with step hook
            result = await agent.run(max_steps=3, on_step_end=on_step_end)
            
            return {
                "success": True,
                "element": element_description,
                "message": f"已成功点击: {element_description}",
                "result": str(result) if result else "Click completed"
            }
            
        except Exception as e:
            logger.error(f"Click operation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"点击操作失败: {str(e)}"
            }
    
    async def extract_page_data(self, data_description: str) -> Dict[str, Any]:
        """Extract specific data from the current page"""
        try:
            logger.info(f"Extracting data: {data_description}")
            
            task = f"Extract {data_description} from the current page"
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute data extraction
            result = await agent.run(max_steps=5)
            
            return {
                "success": True,
                "data_type": data_description,
                "extracted_data": str(result) if result else "No data extracted",
                "message": f"已成功提取数据: {data_description}"
            }
            
        except Exception as e:
            logger.error(f"Data extraction failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"数据提取失败: {str(e)}"
            }
    
    async def take_screenshot(self) -> Dict[str, Any]:
        """Take a screenshot of the current page"""
        try:
            logger.info("Taking screenshot")
            
            if not self.browser_session or not self.browser_session.browser:
                return {
                    "success": False,
                    "error": "Browser not active",
                    "message": "浏览器未激活，无法截图"
                }
            
            # Get the current page
            page = await self.browser_session.get_current_page()
            if not page:
                return {
                    "success": False,
                    "error": "No active page",
                    "message": "没有活动页面"
                }
            
            # Take screenshot
            screenshot_bytes = await page.screenshot(full_page=True)
            
            # Convert to base64 for JSON transmission
            screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')
            
            # Save to file with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            
            # Create screenshots directory if it doesn't exist
            os.makedirs("screenshots", exist_ok=True)
            filepath = os.path.join("screenshots", filename)
            
            with open(filepath, "wb") as f:
                f.write(screenshot_bytes)
            
            return {
                "success": True,
                "filename": filename,
                "filepath": filepath,
                "screenshot_base64": screenshot_base64,
                "message": f"已成功截图: {filename}"
            }
            
        except Exception as e:
            logger.error(f"Screenshot failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"截图失败: {str(e)}"
            }
    
    async def execute_general_task(self, task_description: str) -> Dict[str, Any]:
        """Execute a general browser task"""
        try:
            logger.info(f"Executing general task: {task_description}")
            
            # Ensure browser is started
            if not self.is_browser_started:
                if not await self.start_browser():
                    return {
                        "success": False,
                        "error": "Failed to start browser",
                        "message": "浏览器启动失败"
                    }
            
            # Append additional operation guidelines to task description
            enhanced_task_description = f"""{task_description}

请注意以下浏览器操作提示：
1. 输入框中若存在内容，则覆盖后输入
2. 输入框中输入完成后点击Enter
3. 若弹出登录界面，提醒用户登录
4. 非登录弹窗一律关闭
"""
            
            # Create custom step hook to capture and send agent state
            async def on_step_end(agent):
                """Hook to send step information to phone agent"""
                try:
                    if agent.state.last_model_output:
                        eval_goal = agent.state.last_model_output.evaluation_previous_goal or ""
                        next_goal = agent.state.last_model_output.next_goal or ""
                        
                        # Send to phone agent
                        await self.send_message_to_phone_agent(
                            eval_goal=eval_goal,
                            next_goal=next_goal,
                            task_description=task_description
                        )
                except Exception as e:
                    logger.error(f"Error in step hook: {e}")
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=enhanced_task_description,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True,
                max_actions_per_step=1
            )
            
            # Execute the task with step hooks
            result = await agent.run(max_steps=15, on_step_end=on_step_end)
            
            return {
                "success": True,
                "task": task_description,
                "result": str(result) if result else "Task completed",
                "message": f"已完成任务: {task_description}",
                "is_successful": result.is_successful if result else True
            }
            
        except Exception as e:
            logger.error(f"General task execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"任务执行失败: {str(e)}",
                "is_successful": False
            }
    
    async def execute_continuous_task(self, task_description: str, agent: Optional[BrowserAgent] = None) -> Dict[str, Any]:
        """Execute a task using an existing agent for continuous workflow"""
        try:
            logger.info(f"Executing continuous task: {task_description}")
            
            # Ensure browser is started
            if not self.is_browser_started:
                if not await self.start_browser(keep_alive=True):
                    return {
                        "success": False,
                        "error": "Failed to start browser",
                        "message": "浏览器启动失败"
                    }
            
            # Append additional operation guidelines to task description
            enhanced_task_description = f"""{task_description}

请注意以下浏览器操作提示：
1. 输入框中若存在内容，则覆盖后输入
2. 输入框中输入完成后点击Enter
3. 若弹出登录界面，提醒用户登录
4. 非登录弹窗一律关闭
"""
            
            # Create new agent if not provided
            if agent is None:
                agent = BrowserAgent(
                    task=enhanced_task_description,
                    llm=self.llm,
                    controller=self.controller,
                    browser_session=self.browser_session,
                    use_vision=True,
                )
            else:
                # Add new task to existing agent
                agent.add_new_task(enhanced_task_description)
            
            # Execute the task
            result = await agent.run(max_steps=15)
            
            return {
                "success": True,
                "task": task_description,
                "result": str(result) if result else "Task completed",
                "message": f"已完成任务: {task_description}",
                "is_successful": result.is_successful if result else True,
                "agent": agent  # Return agent for reuse
            }
            
        except Exception as e:
            logger.error(f"Continuous task execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"任务执行失败: {str(e)}",
                "is_successful": False,
                "agent": agent
            }
    
    def _is_domain_allowed(self, url: str) -> bool:
        """Check if the domain is allowed"""
        if not config.ALLOWED_DOMAINS:
            return True  # If no restrictions, allow all
        
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.lower()
        
        for allowed in config.ALLOWED_DOMAINS:
            if allowed.lower() in domain:
                return True
        return False
    
    def get_status(self) -> Dict[str, Any]:
        """Get current browser status"""
        return {
            "browser_initialized": self.browser_session is not None,
            "browser_started": self.is_browser_started,
            "llm_initialized": self.llm is not None,
            "controller_initialized": self.controller is not None,
            "current_task": self.current_task
        }
        
    async def verify_form_completion(self, form_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verify that form fields have been filled correctly"""
        try:
            logger.info("Verifying form completion")
            
            # Create verification task
            field_names = list(form_data.keys())
            task = f"Check if the following form fields have been filled: {', '.join(field_names)}. Report which fields are filled and which are missing."
            
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            result = await agent.run(max_steps=3)
            
            return {
                "success": True,
                "verification_result": str(result) if result else "Verification completed",
                "message": "表单验证完成"
            }
            
        except Exception as e:
            logger.error(f"Form verification failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"表单验证失败: {str(e)}"
            }
    
    async def check_page_status(self) -> Dict[str, Any]:
        """Check the current page status (loading, error, etc.)"""
        try:
            if not self.is_browser_started:
                return {
                    "is_loaded": False,
                    "status": "browser_not_started",
                    "error": "Browser not started"
                }
            
            page = await self.browser_session.get_current_page()
            if not page:
                return {
                    "is_loaded": False,
                    "status": "no_active_page",
                    "error": "No active page"
                }
            
            # Check if page is loading
            try:
                # Wait for network idle (no network requests for 500ms)
                await page.wait_for_load_state('networkidle', timeout=5000)
                is_loaded = True
                status = "loaded"
            except Exception:
                # If timeout, check if page has basic content
                is_loaded = False
                status = "loading"
            
            # Get page URL and title
            url = page.url
            title = await page.title()
            
            # Check for error indicators
            is_error_page = False
            error_indicators = ["404", "error", "not found", "access denied", "forbidden"]
            
            try:
                page_content = await page.content()
                page_text = await page.inner_text('body') if await page.query_selector('body') else ""
                
                for indicator in error_indicators:
                    if indicator.lower() in title.lower() or indicator.lower() in page_text.lower():
                        is_error_page = True
                        status = "error_page"
                        break
            except Exception:
                pass
            
            return {
                "is_loaded": is_loaded,
                "status": status,
                "url": url,
                "title": title,
                "is_error_page": is_error_page,
                "timestamp": datetime.now().timestamp()
            }
            
        except Exception as e:
            logger.error(f"Page status check failed: {e}")
            return {
                "is_loaded": False,
                "status": "error",
                "error": str(e)
            }
    
    async def wait_for_element(self, element_description: str, timeout: int = 10000) -> Dict[str, Any]:
        """Wait for a specific element to appear on the page"""
        try:
            logger.info(f"Waiting for element: {element_description}")
            
            page = await self.browser_session.get_current_page()
            if not page:
                return {
                    "success": False,
                    "error": "No active page",
                    "message": "没有活动页面"
                }
            
            # Use browser-use agent to find and wait for element
            task = f"Wait for the element '{element_description}' to appear on the page"
            
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            result = await agent.run(max_steps=3)
            
            return {
                "success": True,
                "element": element_description,
                "result": str(result) if result else "Element found",
                "message": f"元素已找到: {element_description}"
            }
            
        except Exception as e:
            logger.error(f"Wait for element failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"等待元素失败: {str(e)}"
            }
    
    async def extract_page_content(self, content_type: str = "all") -> Dict[str, Any]:
        """Extract various types of content from the current page"""
        try:
            logger.info(f"Extracting page content: {content_type}")
            
            page = await self.browser_session.get_current_page()
            if not page:
                return {
                    "success": False,
                    "error": "No active page",
                    "message": "没有活动页面"
                }
            
            content_data = {}
            
            if content_type in ["all", "basic"]:
                # Basic page information
                content_data["url"] = page.url
                content_data["title"] = await page.title()
                
            if content_type in ["all", "text"]:
                # Page text content
                try:
                    body = await page.query_selector('body')
                    if body:
                        content_data["text"] = await body.inner_text()
                except Exception as e:
                    logger.warning(f"Failed to extract text: {e}")
                    content_data["text"] = ""
            
            if content_type in ["all", "html"]:
                # HTML content
                try:
                    content_data["html"] = await page.content()
                except Exception as e:
                    logger.warning(f"Failed to extract HTML: {e}")
                    content_data["html"] = ""
            
            if content_type in ["all", "forms"]:
                # Form information
                try:
                    forms = await page.query_selector_all('form')
                    form_info = []
                    
                    for i, form in enumerate(forms):
                        form_data = {
                            "index": i,
                            "action": await form.get_attribute('action') or "",
                            "method": await form.get_attribute('method') or "GET",
                            "inputs": []
                        }
                        
                        # Get form inputs
                        inputs = await form.query_selector_all('input, select, textarea')
                        for input_elem in inputs:
                            input_info = {
                                "type": await input_elem.get_attribute('type') or "text",
                                "name": await input_elem.get_attribute('name') or "",
                                "id": await input_elem.get_attribute('id') or "",
                                "placeholder": await input_elem.get_attribute('placeholder') or "",
                                "required": await input_elem.get_attribute('required') is not None
                            }
                            form_data["inputs"].append(input_info)
                        
                        form_info.append(form_data)
                    
                    content_data["forms"] = form_info
                except Exception as e:
                    logger.warning(f"Failed to extract forms: {e}")
                    content_data["forms"] = []
            
            if content_type in ["all", "links"]:
                # Links information
                try:
                    links = await page.query_selector_all('a[href]')
                    link_info = []
                    
                    for link in links:
                        link_data = {
                            "href": await link.get_attribute('href') or "",
                            "text": (await link.inner_text()).strip() or "",
                            "title": await link.get_attribute('title') or ""
                        }
                        link_info.append(link_data)
                    
                    content_data["links"] = link_info[:50]  # Limit to first 50 links
                except Exception as e:
                    logger.warning(f"Failed to extract links: {e}")
                    content_data["links"] = []
            
            return {
                "success": True,
                "content_type": content_type,
                "data": content_data,
                "message": f"已成功提取页面内容: {content_type}",
                "timestamp": datetime.now().timestamp()
            }
            
        except Exception as e:
            logger.error(f"Content extraction failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"内容提取失败: {str(e)}"
            }
    
    async def smart_click(self, element_description: str, click_type: str = "single") -> Dict[str, Any]:
        """Enhanced click function with different click types and element finding strategies"""
        try:
            logger.info(f"Smart clicking element: {element_description} (type: {click_type})")
            
            # Ensure browser is started
            if not self.is_browser_started:
                if not await self.start_browser():
                    return {
                        "success": False,
                        "error": "Failed to start browser",
                        "message": "浏览器启动失败"
                    }
            
            # Create enhanced click task
            if click_type == "double":
                task = f"Double-click on the {element_description}"
            elif click_type == "right":
                task = f"Right-click on the {element_description}"
            elif click_type == "hover":
                task = f"Hover over the {element_description}"
            else:
                task = f"Click on the {element_description}"
            
            # Add more context for better element finding
            task += f". If the element is not immediately visible, scroll to find it. Make sure the element is clickable before clicking."
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute click with retries
            result = await agent.run(max_steps=5)
            
            return {
                "success": True,
                "element": element_description,
                "click_type": click_type,
                "message": f"已成功{click_type}点击: {element_description}",
                "result": str(result) if result else "Click completed"
            }
            
        except Exception as e:
            logger.error(f"Smart click operation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"点击操作失败: {str(e)}"
            }
    
    async def scroll_page(self, direction: str = "down", amount: str = "page") -> Dict[str, Any]:
        """Scroll the page in specified direction"""
        try:
            logger.info(f"Scrolling page: {direction} by {amount}")
            
            page = await self.browser_session.get_current_page()
            if not page:
                return {
                    "success": False,
                    "error": "No active page",
                    "message": "没有活动页面"
                }
            
            # Create scroll task
            if amount == "page":
                task = f"Scroll {direction} by one page"
            elif amount == "element":
                task = f"Scroll {direction} until new content is visible"
            else:
                task = f"Scroll {direction} by {amount}"
            
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            result = await agent.run(max_steps=2)
            
            return {
                "success": True,
                "direction": direction,
                "amount": amount,
                "message": f"已成功滚动页面: {direction}",
                "result": str(result) if result else "Scroll completed"
            }
            
        except Exception as e:
            logger.error(f"Page scroll failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"页面滚动失败: {str(e)}"
            }
    
    async def handle_alert_dialog(self, action: str = "accept", text_input: str = None) -> Dict[str, Any]:
        """Handle JavaScript alert, confirm, or prompt dialogs"""
        try:
            logger.info(f"Handling alert dialog: {action}")
            
            page = await self.browser_session.get_current_page()
            if not page:
                return {
                    "success": False,
                    "error": "No active page",
                    "message": "没有活动页面"
                }
            
            # Set up dialog handler
            dialog_result = {"handled": False, "message": ""}
            
            async def dialog_handler(dialog):
                dialog_result["message"] = dialog.message
                if action == "accept":
                    await dialog.accept(text_input)
                elif action == "dismiss":
                    await dialog.dismiss()
                dialog_result["handled"] = True
            
            # Register dialog handler
            page.on("dialog", dialog_handler)
            
            # Wait a moment to see if there's an existing dialog
            await asyncio.sleep(1)
            
            return {
                "success": True,
                "action": action,
                "dialog_handled": dialog_result["handled"],
                "dialog_message": dialog_result["message"],
                "message": f"对话框处理完成: {action}"
            }
            
        except Exception as e:
            logger.error(f"Alert dialog handling failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"对话框处理失败: {str(e)}"
            }
    
    async def get_current_url(self) -> str:
        """Get current page URL"""
        try:
            if not self.is_browser_started:
                return "Browser not started"
            
            page = await self.browser_session.get_current_page()
            if page:
                return page.url
            return "No active page"
        except Exception as e:
            logger.error(f"Failed to get current URL: {e}")
            return "Error getting URL"