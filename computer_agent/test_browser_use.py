#!/usr/bin/env python3
"""
Test script for browser-use functionality
Tests basic navigation, clicking, and form filling
"""
import asyncio
import logging
import sys
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from browser_controller import BrowserController
from config import config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_navigation():
    """Test basic navigation functionality"""
    print("🧪 Testing Navigation...")
    
    controller = BrowserController()
    
    try:
        # Start browser session
        await controller.start_browser()
        
        # Test navigation to Google
        result = await controller.navigate_to_url("https://www.google.com")
        if result["success"]:
            print("✅ Navigation test passed")
            return True, controller
        else:
            print(f"❌ Navigation test failed: {result.get('error')}")
            return False, controller
    except Exception as e:
        print(f"❌ Navigation test exception: {e}")
        return False, controller

async def test_form_filling():
    """Test form filling functionality"""
    print("🧪 Testing Form Filling...")
    
    controller = BrowserController()
    
    try:
        # Navigate to a simple form page
        nav_result = await controller.navigate_to_url("https://httpbin.org/forms/post")
        if not nav_result["success"]:
            print(f"❌ Could not navigate to test form: {nav_result.get('error')}")
            return False
        
        # Test form filling
        form_data = {
            "custname": "Test User",
            "custtel": "123-456-7890", 
            "custemail": "test@example.com"
        }
        
        result = await controller.fill_form(form_data)
        if result["success"]:
            print("✅ Form filling test passed")
            return True
        else:
            print(f"❌ Form filling test failed: {result.get('error')}")
            return False
    except Exception as e:
        print(f"❌ Form filling test exception: {e}")
        return False
    finally:
        await controller.stop_browser()

async def test_clicking():
    """Test element clicking functionality"""
    print("🧪 Testing Element Clicking...")
    
    controller = BrowserController()
    
    try:
        # Navigate to Google
        nav_result = await controller.navigate_to_url("https://www.google.com")
        if not nav_result["success"]:
            print(f"❌ Could not navigate to Google: {nav_result.get('error')}")
            return False
        
        # Test clicking on the search box
        result = await controller.click_element("search box")
        if result["success"]:
            print("✅ Clicking test passed")
            return True
        else:
            print(f"❌ Clicking test failed: {result.get('error')}")
            return False
    except Exception as e:
        print(f"❌ Clicking test exception: {e}")
        return False
    finally:
        await controller.stop_browser()

async def test_screenshot():
    """Test screenshot functionality"""
    print("🧪 Testing Screenshot...")
    
    controller = BrowserController()
    
    try:
        # Navigate to a page first
        nav_result = await controller.navigate_to_url("https://www.google.com")
        if not nav_result["success"]:
            print(f"❌ Could not navigate for screenshot: {nav_result.get('error')}")
            return False
        
        # Take screenshot
        result = await controller.take_screenshot()
        if result["success"]:
            print(f"✅ Screenshot test passed - saved to {result.get('filename')}")
            return True
        else:
            print(f"❌ Screenshot test failed: {result.get('error')}")
            return False
    except Exception as e:
        print(f"❌ Screenshot test exception: {e}")
        return False
    finally:
        await controller.stop_browser()

async def test_general_task():
    """Test general task execution"""
    print("🧪 Testing General Task Execution...")
    
    controller = BrowserController()
    
    try:
        # Test a simple search task
        task = "Go to Google and search for 'browser automation'"
        result = await controller.execute_general_task(task)
        
        if result["success"]:
            print("✅ General task test passed")
            return True
        else:
            print(f"❌ General task test failed: {result.get('error')}")
            return False
    except Exception as e:
        print(f"❌ General task test exception: {e}")
        return False
    finally:
        await controller.stop_browser()

async def run_all_tests():
    """Run all browser-use tests"""
    print("🚀 Starting browser-use functionality tests...")
    print("=" * 60)
    
    # Check configuration
    try:
        config.validate()
        print(f"✅ Configuration valid - using model: {config.OPENAI_MODEL}")
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return
    
    # Use a single browser session for all tests
    controller = BrowserController()
    await controller.start_browser()
    
    tests = [
        ("Navigation", lambda: test_single_browser_navigation(controller)),
        ("Screenshot", lambda: test_single_browser_screenshot(controller)),
        ("Element Clicking", lambda: test_single_browser_clicking(controller)),
        ("Form Filling", lambda: test_single_browser_form_filling(controller)),
        ("General Task", lambda: test_single_browser_general_task(controller))
    ]
    
    passed = 0
    failed = 0
    
    try:
        for test_name, test_func in tests:
            print(f"\n🔍 Running {test_name} test...")
            try:
                success = await test_func()
                if success:
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"❌ {test_name} test crashed: {e}")
                failed += 1
            
            # Wait a bit between tests
            await asyncio.sleep(2)
    
    finally:
        # Close browser session after all tests
        print("\n🔄 Closing browser session...")
        await controller.stop_browser()
    
    print("\n" + "=" * 60)
    print("📊 Test Results:")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"📈 Success Rate: {passed/(passed+failed)*100:.1f}%")
    print("=" * 60)
    
    if failed == 0:
        print("🎉 All tests passed! browser-use is working correctly.")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")

# New single-browser-session test functions
async def test_single_browser_navigation(controller):
    """Test navigation with existing browser session"""
    result = await controller.navigate_to_url("https://www.google.com")
    if result["success"]:
        print("✅ Navigation test passed")
        return True
    else:
        print(f"❌ Navigation test failed: {result.get('error')}")
        return False

async def test_single_browser_screenshot(controller):
    """Test screenshot with existing browser session"""
    result = await controller.take_screenshot()
    if result["success"]:
        print(f"✅ Screenshot test passed - saved to {result.get('filename')}")
        return True
    else:
        print(f"❌ Screenshot test failed: {result.get('error')}")
        return False

async def test_single_browser_clicking(controller):
    """Test clicking with existing browser session"""
    result = await controller.click_element("search box")
    if result["success"]:
        print("✅ Clicking test passed")
        return True
    else:
        print(f"❌ Clicking test failed: {result.get('error')}")
        return False

async def test_single_browser_form_filling(controller):
    """Test form filling with existing browser session"""
    # Navigate to form page first
    nav_result = await controller.navigate_to_url("https://httpbin.org/forms/post")
    if not nav_result["success"]:
        print(f"❌ Could not navigate to test form: {nav_result.get('error')}")
        return False
    
    form_data = {
        "custname": "Test User",
        "custtel": "123-456-7890", 
        "custemail": "test@example.com"
    }
    
    result = await controller.fill_form(form_data)
    if result["success"]:
        print("✅ Form filling test passed")
        return True
    else:
        print(f"❌ Form filling test failed: {result.get('error')}")
        return False

async def test_single_browser_general_task(controller):
    """Test general task with existing browser session"""
    task = "Go to Google and search for 'browser automation'"
    result = await controller.execute_general_task(task)
    
    if result["success"]:
        print("✅ General task test passed")
        return True
    else:
        print(f"❌ General task test failed: {result.get('error')}")
        return False

async def interactive_test():
    """Interactive test mode"""
    print("🎮 Interactive Test Mode")
    print("Browser session will persist throughout your session.")
    print("Available commands: navigate <url>, task <description>, url, quit")
    print("=" * 60)
    
    controller = BrowserController()
    
    try:
        # Start browser session
        print("🚀 Starting browser session...")
        await controller.start_browser()
        print("✅ Browser session started")
        
        while True:
            user_input = input("\n🤖 Enter command > ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            
            if not user_input:
                continue
            
            # Parse command
            parts = user_input.split(' ', 1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""
            
            if command == 'navigate':
                if not args:
                    print("❌ Please provide a URL")
                    continue
                url = args if args.startswith('http') else f'https://{args}'
                print(f"🌐 Navigating to: {url}")
                result = await controller.navigate_to_url(url)
            elif command == 'task':
                if not args:
                    print("❌ Please provide a task description")
                    continue
                print(f"🎯 Executing: {args}")
                result = await controller.execute_general_task(args)
            elif command == 'url':
                current_url = await controller.get_current_url()
                print(f"🌐 Current URL: {current_url}")
                continue
            elif command == 'screenshot':
                print("📸 Taking screenshot...")
                result = await controller.take_screenshot()
            else:
                print(f"❌ Unknown command: {command}")
                print("Available: navigate <url>, task <description>, url, screenshot, quit")
                continue
            
            # Display result
            if result["success"]:
                print(f"✅ Success: {result.get('message', 'Operation completed')}")
                if result.get('result') and command != 'screenshot':
                    print(f"📋 Result: {result['result']}")
            else:
                print(f"❌ Failed: {result.get('error', 'Unknown error')}")
    
    except KeyboardInterrupt:
        print("\n👋 Exiting interactive mode...")
    finally:
        print("🔄 Closing browser session...")
        await controller.stop_browser()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        asyncio.run(interactive_test())
    else:
        asyncio.run(run_all_tests())