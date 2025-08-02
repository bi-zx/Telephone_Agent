"""
Command Line Interface for Computer Agent
Allows independent operation without Phone Agent connection
"""
import asyncio
import logging
import sys
from typing import Dict, Any
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CLIInterface:
    """Command line interface for Computer Agent"""
    
    def __init__(self, agent):
        self.agent = agent
        self.commands = {
            'help': self._show_help,
            'status': self._show_status,
            'navigate': self._navigate,
            'fill': self._fill_form,
            'click': self._click_element,
            'extract': self._extract_data,
            'screenshot': self._take_screenshot,
            'task': self._execute_task,
            'interactive': self._interactive_tasks,
            'continuous': self._interactive_tasks,  # Alias for interactive
            'history': self._show_history,
            'clear': self._clear_screen,
            'restart': self._restart_browser,
            'url': self._get_current_url,
            'quit': self._quit,
            'exit': self._quit
        }
        self._running = False
        
    async def run(self):
        """Start the CLI interface"""
        self._running = True
        
        # Show welcome message
        self._show_welcome()
        
        # Initialize browser session
        print("🚀 Initializing browser session...")
        if await self.agent.browser_controller.start_browser():
            print("✅ Browser session started successfully")
        else:
            print("⚠️  Browser will start on first use")
        
        while self._running:
            try:
                # Get user input
                user_input = await self._get_user_input()
                
                if not user_input.strip():
                    continue
                
                # Parse command
                parts = user_input.strip().split(' ', 1)
                command = parts[0].lower()
                args = parts[1] if len(parts) > 1 else ""
                
                # Execute command
                if command in self.commands:
                    await self.commands[command](args)
                else:
                    print(f"❌ Unknown command: {command}")
                    print("Type 'help' for available commands.")
                    
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                logger.error(f"CLI error: {e}")
        
        # Cleanup
        print("🔄 Shutting down browser session...")
        await self.agent.browser_controller.stop_browser()
    
    async def _get_user_input(self) -> str:
        """Get user input asynchronously"""
        # Use asyncio to make input non-blocking
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, input, "\n🤖 Computer Agent > ")
    
    def _show_welcome(self):
        """Show welcome message"""
        print("=" * 60)
        print("🤖 Computer Agent - CLI Mode")
        print("=" * 60)
        print("Welcome! I can help you automate browser tasks.")
        print("Type 'help' to see available commands.")
        print("Type 'quit' or 'exit' to stop.")
        print("=" * 60)
    
    async def _show_help(self, args: str):
        """Show help information"""
        help_text = """
📋 Available Commands:

🔍 Basic Commands:
  help                    - Show this help message
  status                  - Show agent and browser status
  quit/exit              - Exit the application
  clear                  - Clear screen
  history                - Show command history

🌐 Browser Operations:
  navigate <url>         - Navigate to a URL
                          Example: navigate https://google.com
  
  fill <field>=<value>   - Fill form fields (use & to separate multiple fields)
                          Example: fill name=John&email=john@example.com
  
  click <description>    - Click on an element
                          Example: click "Submit button"
  
  extract <data>         - Extract data from page
                          Example: extract "page title"
  
  screenshot             - Take a screenshot of current page
  
  task <description>     - Execute a general browser task
                          Example: task "Search for Python tutorials on Google"
  
  interactive            - Start interactive/continuous task mode
  continuous             - (Same as interactive) Keep browser alive for multiple tasks
                          Example: interactive

🔧 Browser Management:
  url                    - Show current page URL
  restart                - Restart browser session

💡 Tips:
  - Browser session persists throughout your conversation
  - Use quotes for descriptions with spaces
  - Commands are case-insensitive
  - Press Ctrl+C to interrupt current operation
        """
        print(help_text)
    
    async def _show_status(self, args: str):
        """Show agent status"""
        try:
            status = self.agent.get_status()
            current_url = await self.agent.browser_controller.get_current_url()
            
            print("\n📊 Agent Status:")
            print("-" * 50)
            print(f"Agent Status: {status['agent_status']}")
            print(f"Running: {status['is_running']}")
            print(f"Browser Initialized: {status['browser']['browser_initialized']}")
            print(f"Browser Started: {status['browser']['browser_started']}")
            print(f"Current URL: {current_url}")
            print(f"LLM Initialized: {status['browser']['llm_initialized']}")
            print(f"Message History: {status['message_history_count']} messages")
            print(f"Last Update: {datetime.fromtimestamp(status['timestamp']).strftime('%Y-%m-%d %H:%M:%S')}")
            print("-" * 50)
        except Exception as e:
            print(f"❌ Failed to get status: {e}")
    
    async def _navigate(self, args: str):
        """Navigate to URL"""
        if not args.strip():
            print("❌ Please provide a URL")
            print("Example: navigate https://google.com")
            return
        
        url = args.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            
        print(f"🌐 Navigating to: {url}")
        
        try:
            result = await self.agent.browser_controller.navigate_to_url(url)
            if result['success']:
                print(f"✅ {result['message']}")
            else:
                print(f"❌ Navigation failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"❌ Navigation error: {e}")
    
    async def _fill_form(self, args: str):
        """Fill form fields"""
        if not args.strip():
            print("❌ Please provide form data")
            print("Example: fill name=John&email=john@example.com")
            return
        
        try:
            # Parse form data (field=value&field2=value2)
            form_data = {}
            pairs = args.split('&')
            for pair in pairs:
                if '=' in pair:
                    key, value = pair.split('=', 1)
                    form_data[key.strip()] = value.strip()
            
            if not form_data:
                print("❌ No valid form data provided")
                return
            
            print(f"📝 Filling form with: {list(form_data.keys())}")
            
            result = await self.agent.browser_controller.fill_form(form_data)
            if result['success']:
                print(f"✅ {result['message']}")
            else:
                print(f"❌ Form filling failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"❌ Form filling error: {e}")
    
    async def _click_element(self, args: str):
        """Click on an element"""
        if not args.strip():
            print("❌ Please provide element description")
            print('Example: click "Submit button"')
            return
        
        element_description = args.strip().strip('"\'')
        print(f"👆 Clicking: {element_description}")
        
        try:
            result = await self.agent.browser_controller.click_element(element_description)
            if result['success']:
                print(f"✅ {result['message']}")
            else:
                print(f"❌ Click failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"❌ Click error: {e}")
    
    async def _extract_data(self, args: str):
        """Extract data from page"""
        if not args.strip():
            print("❌ Please provide data description")
            print('Example: extract "page title"')
            return
        
        data_description = args.strip().strip('"\'')
        print(f"📊 Extracting: {data_description}")
        
        try:
            result = await self.agent.browser_controller.extract_page_data(data_description)
            if result['success']:
                print(f"✅ {result['message']}")
                print(f"📋 Extracted data: {result.get('extracted_data', 'No data')}")
            else:
                print(f"❌ Data extraction failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"❌ Data extraction error: {e}")
    
    async def _take_screenshot(self, args: str):
        """Take a screenshot"""
        print("📸 Taking screenshot...")
        
        try:
            result = await self.agent.browser_controller.take_screenshot()
            if result['success']:
                print(f"✅ {result['message']}")
                print(f"💾 Saved to: {result.get('filepath', 'Unknown path')}")
            else:
                print(f"❌ Screenshot failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"❌ Screenshot error: {e}")
    
    async def _execute_task(self, args: str):
        """Execute a general task"""
        if not args.strip():
            print("❌ Please provide task description")
            print('Example: task "Search for Python tutorials on Google"')
            return
        
        task_description = args.strip().strip('"\'')
        print(f"🎯 Executing task: {task_description}")
        print("⏳ This may take a while...")
        
        try:
            result = await self.agent.execute_task(task_description)
            if result['success']:
                print(f"✅ Task completed!")
                print(f"📋 Result: {result.get('result', 'No details')}")
                print(f"💬 Message: {result.get('message', '')}")
            else:
                print(f"❌ Task failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"❌ Task execution error: {e}")
    
    async def _interactive_tasks(self, args: str):
        """Start interactive/continuous task mode"""
        print("🚀 Starting Interactive Task Mode")
        print("=" * 60)
        print("🔄 Browser will stay alive for multiple tasks")
        print("💡 Type tasks continuously, or 'back' to return to main menu")
        print("=" * 60)
        
        # Start browser with keep_alive=True
        print("🌐 Starting persistent browser session...")
        if not await self.agent.browser_controller.start_browser(keep_alive=True):
            print("❌ Failed to start persistent browser session")
            return
        
        print("✅ Persistent browser session started")
        
        # Initialize with first task if provided
        current_agent = None
        if args.strip():
            first_task = args.strip().strip('"\'')
            print(f"\n🎯 Executing initial task: {first_task}")
            print("⏳ This may take a while...")
            
            try:
                result = await self.agent.browser_controller.execute_continuous_task(first_task)
                current_agent = result.get('agent')
                
                if result['success']:
                    success_indicator = "✅" if result.get('is_successful', True) else "⚠️"
                    print(f"{success_indicator} Initial task completed!")
                    print(f"💬 Message: {result.get('message', '')}")
                else:
                    print(f"❌ Initial task failed: {result.get('error', 'Unknown error')}")
            except Exception as e:
                print(f"❌ Initial task error: {e}")
        
        # Interactive loop
        task_count = 1 if args.strip() else 0
        
        while True:
            try:
                # Get next task
                next_task = await self._get_user_input_interactive(f"Task #{task_count + 1}")
                
                if not next_task.strip():
                    continue
                
                # Check for exit commands
                if next_task.lower() in ['back', 'exit', 'quit', 'stop']:
                    print("🔙 Returning to main menu...")
                    break
                
                task_count += 1
                print(f"\n🎯 Executing task #{task_count}: {next_task}")
                print("⏳ This may take a while...")
                
                try:
                    result = await self.agent.browser_controller.execute_continuous_task(
                        next_task, current_agent
                    )
                    current_agent = result.get('agent')
                    
                    if result['success']:
                        success_indicator = "✅" if result.get('is_successful', True) else "⚠️"
                        print(f"{success_indicator} Task #{task_count} completed!")
                        print(f"💬 Message: {result.get('message', '')}")
                        
                        if not result.get('is_successful', True):
                            print("💡 Task may not have completed successfully. You can try again or continue with next task.")
                    else:
                        print(f"❌ Task #{task_count} failed: {result.get('error', 'Unknown error')}")
                        print("💡 You can try again or continue with next task.")
                        
                except Exception as e:
                    print(f"❌ Task #{task_count} error: {e}")
                    logger.error(f"Interactive task error: {e}")
                
            except KeyboardInterrupt:
                print("\n🛑 Interactive mode interrupted")
                break
            except Exception as e:
                print(f"❌ Interactive mode error: {e}")
                logger.error(f"Interactive mode error: {e}")
        
        print("\n📊 Interactive Session Summary:")
        print(f"   Total tasks executed: {task_count}")
        print("   Browser session remains active for other commands")
        print("   Use 'restart' to close and restart browser if needed")
    
    async def _get_user_input_interactive(self, prompt: str) -> str:
        """Get user input for interactive mode"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, input, f"\n🤖 {prompt} (or 'back' to exit) > ")
    
    async def _show_history(self, args: str):
        """Show message history"""
        try:
            history = self.agent.message_handler.get_message_history(10)
            if not history:
                print("📭 No message history available")
                return
            
            print("\n📜 Recent Message History:")
            print("-" * 50)
            for i, msg in enumerate(history[-10:], 1):
                timestamp = datetime.fromtimestamp(msg.timestamp).strftime('%H:%M:%S')
                print(f"{i:2d}. [{timestamp}] {msg.type} - {msg.from_agent} → {msg.to_agent}")
            print("-" * 50)
        except Exception as e:
            print(f"❌ Failed to show history: {e}")
    
    async def _clear_screen(self, args: str):
        """Clear the screen"""
        import os
        os.system('cls' if os.name == 'nt' else 'clear')
        self._show_welcome()
    
    async def _restart_browser(self, args: str):
        """Restart browser session"""
        try:
            print("🔄 Restarting browser session...")
            if await self.agent.browser_controller.restart_browser():
                print("✅ Browser session restarted successfully")
            else:
                print("❌ Failed to restart browser session")
        except Exception as e:
            print(f"❌ Error restarting browser: {e}")
    
    async def _get_current_url(self, args: str):
        """Get current page URL"""
        try:
            url = await self.agent.browser_controller.get_current_url()
            print(f"🌐 Current URL: {url}")
        except Exception as e:
            print(f"❌ Error getting URL: {e}")
    
    async def _quit(self, args: str):
        """Quit the application"""
        print("👋 Shutting down Computer Agent...")
        self._running = False
        await self.agent.stop()
        sys.exit(0)