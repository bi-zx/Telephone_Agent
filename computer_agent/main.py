#!/usr/bin/env python3
"""
Computer Agent Main Entry Point
Supports both WebSocket and CLI modes
"""
import asyncio
import argparse
import logging
import sys
import os
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from agent_core import ComputerAgent
from config import config
from cli_interface import CLIInterface

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(config.LOG_FILE) if config.LOG_FILE else logging.NullHandler()
    ]
)
logger = logging.getLogger(__name__)

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Computer Agent - Browser automation agent',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start in WebSocket mode (default)
  python main.py

  # Start in CLI mode
  python main.py --mode cli

  # Connect to custom Phone Agent URL
  python main.py --phone-agent-url ws://localhost:8848/computer-agent

  # Enable headless browser
  python main.py --headless

  # Set custom OpenAI model
  python main.py --model gpt-4o-mini
        """
    )
    
    parser.add_argument(
        '--mode',
        choices=['websocket', 'cli'],
        default='websocket',
        help='Agent operation mode (default: websocket)'
    )
    
    parser.add_argument(
        '--phone-agent-url',
        default=config.PHONE_AGENT_WS_URL,
        help=f'Phone Agent WebSocket URL (default: {config.PHONE_AGENT_WS_URL})'
    )
    
    parser.add_argument(
        '--headless',
        action='store_true',
        help='Run browser in headless mode'
    )
    
    parser.add_argument(
        '--model',
        default=config.OPENAI_MODEL,
        help=f'OpenAI model to use (default: {config.OPENAI_MODEL})'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default=config.LOG_LEVEL,
        help=f'Logging level (default: {config.LOG_LEVEL})'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='Computer Agent 1.0.0'
    )
    
    return parser.parse_args()

def validate_environment():
    """Validate environment and dependencies"""
    try:
        # Check if required packages are installed
        import browser_use
        import websockets
        import openai
        
        # Validate configuration
        config.validate()
        
        logger.info("Environment validation passed")
        return True
        
    except ImportError as e:
        logger.error(f"Missing required package: {e}")
        logger.error("Please install requirements: pip install -r requirements.txt")
        return False
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        logger.error("Please check your environment variables or .env file")
        return False
    except Exception as e:
        logger.error(f"Environment validation failed: {e}")
        return False

async def main():
    """Main entry point"""
    try:
        # Parse arguments
        args = parse_arguments()
        
        # Update configuration based on arguments
        if args.headless:
            config.BROWSER_HEADLESS = True
        if args.model:
            config.OPENAI_MODEL = args.model
        if args.log_level:
            logging.getLogger().setLevel(getattr(logging, args.log_level.upper()))
        
        # Show startup information
        logger.info("=" * 60)
        logger.info("🤖 Starting Computer Agent")
        logger.info("=" * 60)
        logger.info(f"Mode: {args.mode}")
        logger.info(f"OpenAI Model: {config.OPENAI_MODEL}")
        logger.info(f"Browser Headless: {config.BROWSER_HEADLESS}")
        if args.mode == 'websocket':
            logger.info(f"Phone Agent URL: {args.phone_agent_url}")
        logger.info("=" * 60)
        
        # Validate environment
        if not validate_environment():
            logger.error("❌ Environment validation failed")
            sys.exit(1)
        
        # Create and start agent
        agent = ComputerAgent()
        
        try:
            if args.mode == 'cli':
                logger.info("🖥️  Starting CLI mode...")
                await agent.start(mode='cli')
            else:
                logger.info("🌐 Starting WebSocket mode...")
                await agent.start(mode='websocket', phone_agent_url=args.phone_agent_url)
                
        except KeyboardInterrupt:
            logger.info("⚠️  Interrupted by user")
        except Exception as e:
            logger.error(f"❌ Agent failed: {e}")
            raise
        finally:
            logger.info("🔄 Shutting down agent...")
            await agent.stop()
            
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)

def install_playwright():
    """Install Playwright browsers if needed"""
    try:
        import subprocess
        logger.info("Installing Playwright browsers...")
        result = subprocess.run(
            [sys.executable, '-m', 'playwright', 'install', 'chromium'],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            logger.info("✅ Playwright browsers installed successfully")
        else:
            logger.warning(f"⚠️  Playwright installation warning: {result.stderr}")
    except Exception as e:
        logger.warning(f"⚠️  Could not install Playwright browsers: {e}")

if __name__ == "__main__":
    try:
        # Check if this is the first run
        if not os.path.exists('.agent_initialized'):
            print("🚀 First-time setup...")
            install_playwright()
            
            # Create initialization marker
            with open('.agent_initialized', 'w') as f:
                f.write("Computer Agent initialized\n")
        
        # Run the main application
        asyncio.run(main())
        
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Application failed: {e}")
        sys.exit(1)