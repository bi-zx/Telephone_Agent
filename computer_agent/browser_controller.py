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
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute navigation
            result = await agent.run(max_steps=3)
            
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
    
    async def fill_form(self, form_data: Dict[str, str], target_url: Optional[str] = None) -> Dict[str, Any]:
        """Fill a form with provided data"""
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
            
            # Create form filling task
            form_fields = []
            for field, value in form_data.items():
                form_fields.append(f"Fill '{field}' with '{value}'")
            
            task = "Fill the form with the following information: " + "; ".join(form_fields)
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute form filling
            result = await agent.run(max_steps=10)
            
            return {
                "success": True,
                "filled_fields": list(form_data.keys()),
                "message": f"已成功填写表单字段: {', '.join(form_data.keys())}",
                "result": str(result) if result else "Form filling completed"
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
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True
            )
            
            # Execute click
            result = await agent.run(max_steps=3)
            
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
            
            # Create browser agent for this task
            agent = BrowserAgent(
                task=task_description,
                llm=self.llm,
                controller=self.controller,
                browser_session=self.browser_session,
                use_vision=True,
                max_actions_per_step=1
            )
            
            # Execute the task
            result = await agent.run(max_steps=15)
            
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
            
            # Create new agent if not provided
            if agent is None:
                agent = BrowserAgent(
                    task=task_description,
                    llm=self.llm,
                    controller=self.controller,
                    browser_session=self.browser_session,
                    use_vision=True,
                )
            else:
                # Add new task to existing agent
                agent.add_new_task(task_description)
            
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