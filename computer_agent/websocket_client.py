"""
WebSocket Client for Computer Agent
Manages connection and communication with Phone Agent
"""
import asyncio
import json
import logging
import websockets
from typing import Optional, Callable, Dict, Any
from websockets.exceptions import ConnectionClosed, InvalidURI
from config import config
from message_handler import MessageHandler

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebSocketClient:
    """WebSocket client for connecting to Phone Agent"""
    
    def __init__(self, agent_callback: Optional[Callable] = None):
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.uri = config.PHONE_AGENT_WS_URL
        self.agent_callback = agent_callback
        self.message_handler = MessageHandler()
        self.is_connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = config.RETRY_ATTEMPTS
        self.reconnect_delay = config.RETRY_DELAY
        self._running = False
        
    async def connect(self) -> bool:
        """Connect to Phone Agent WebSocket server"""
        try:
            logger.info(f"Attempting to connect to Phone Agent at {self.uri}")
            
            # Add connection timeout
            self.websocket = await asyncio.wait_for(
                websockets.connect(
                    self.uri,
                    ping_interval=20,
                    ping_timeout=10,
                    close_timeout=10
                ),
                timeout=config.CONNECTION_TIMEOUT
            )
            
            self.is_connected = True
            self.reconnect_attempts = 0
            logger.info("Successfully connected to Phone Agent")
            
            # Send initial connection message
            await self.send_status_message("connected", "Computer Agent connected")
            
            return True
            
        except asyncio.TimeoutError:
            logger.error(f"Connection timeout after {config.CONNECTION_TIMEOUT} seconds")
            return False
        except InvalidURI:
            logger.error(f"Invalid WebSocket URI: {self.uri}")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to Phone Agent: {e}")
            return False
    
    async def disconnect(self):
        """Disconnect from Phone Agent"""
        self._running = False
        if self.websocket and not self.websocket.closed:
            await self.send_status_message("disconnected", "Computer Agent disconnecting")
            await self.websocket.close()
        self.is_connected = False
        logger.info("Disconnected from Phone Agent")
    
    async def send_message(self, message: str) -> bool:
        """Send message to Phone Agent"""
        if not self.is_connected or not self.websocket:
            logger.error("Cannot send message: not connected to Phone Agent")
            return False
        
        try:
            await self.websocket.send(message)
            logger.debug(f"Sent message: {message[:100]}...")
            return True
        except ConnectionClosed:
            logger.error("Connection closed while sending message")
            self.is_connected = False
            return False
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False
    
    async def send_result(self, 
                         request_id: str,
                         success: bool = True, 
                         data: Optional[Dict[str, Any]] = None,
                         error: Optional[str] = None) -> bool:
        """Send operation result to Phone Agent"""
        response = self.message_handler.create_response(
            request_id, "phone_agent", success, data, error
        )
        return await self.send_message(response)
    
    async def send_status_message(self, status: str, message: str) -> bool:
        """Send status message to Phone Agent"""
        status_msg = self.message_handler.create_message(
            "phone_agent", 
            "status", 
            {"status": status, "message": message}
        )
        return await self.send_message(status_msg)
    
    async def send_error(self, request_id: str, error_message: str) -> bool:
        """Send error message to Phone Agent"""
        error_msg = self.message_handler.create_response(
            request_id, "phone_agent", False, None, error_message
        )
        return await self.send_message(error_msg)
    
    async def send_raw_message(self, message: str) -> bool:
        """Send raw message string to Phone Agent"""
        return await self.send_message(message)
    
    async def listen(self):
        """Listen for messages from Phone Agent"""
        self._running = True
        
        while self._running:
            try:
                if not self.is_connected:
                    if not await self._attempt_reconnect():
                        await asyncio.sleep(self.reconnect_delay)
                        continue
                
                # Listen for messages
                message = await asyncio.wait_for(self.websocket.recv(), timeout=1.0)
                
                # Process message
                response = await self.message_handler.process_message(message)
                
                # If there's a response, send it back
                if response:
                    await self.send_message(json.dumps(response))
                
                # Notify agent callback if provided
                if self.agent_callback:
                    try:
                        await self.agent_callback(message)
                    except Exception as e:
                        logger.error(f"Error in agent callback: {e}")
                
            except asyncio.TimeoutError:
                # Timeout is expected, continue listening
                continue
            except ConnectionClosed:
                logger.warning("Connection closed by Phone Agent")
                self.is_connected = False
                if self._running:
                    await self._attempt_reconnect()
            except Exception as e:
                logger.error(f"Error listening for messages: {e}")
                self.is_connected = False
                if self._running:
                    await asyncio.sleep(1)
    
    async def _attempt_reconnect(self) -> bool:
        """Attempt to reconnect to Phone Agent"""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            logger.error(f"Max reconnection attempts ({self.max_reconnect_attempts}) reached")
            return False
        
        self.reconnect_attempts += 1
        logger.info(f"Attempting to reconnect... (attempt {self.reconnect_attempts}/{self.max_reconnect_attempts})")
        
        # Wait before reconnecting
        await asyncio.sleep(self.reconnect_delay)
        
        return await self.connect()
    
    def register_message_handler(self, message_type: str, handler: Callable):
        """Register a message handler"""
        self.message_handler.register_handler(message_type, handler)
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get current connection status"""
        return {
            "connected": self.is_connected,
            "uri": self.uri,
            "reconnect_attempts": self.reconnect_attempts,
            "running": self._running
        }
    
    async def ping_phone_agent(self) -> bool:
        """Send ping to Phone Agent to check connection"""
        try:
            ping_msg = self.message_handler.create_message(
                "phone_agent",
                "heartbeat",
                {"timestamp": asyncio.get_event_loop().time()}
            )
            return await self.send_message(ping_msg)
        except Exception as e:
            logger.error(f"Error sending ping: {e}")
            return False