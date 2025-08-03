#!/usr/bin/env python3
"""
Test script for parallel processing capabilities
Tests the async queue manager and parallel task execution
"""

import asyncio
import logging
import json
import sys
import os
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from async_queue_manager import AsyncQueueManager, TaskPriority
from agent_core import ComputerAgent
from message_handler import Message, MessageTypes

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ParallelProcessingTester:
    """Test class for parallel processing features"""
    
    def __init__(self):
        self.agent = None
        self.queue_manager = None
    
    async def setup(self):
        """Setup the test environment"""
        logger.info("Setting up parallel processing tester...")
        
        # Test queue manager independently first
        self.queue_manager = AsyncQueueManager(max_concurrent_tasks=3)
        await self.queue_manager.start()
        
        # Register test handlers
        self.queue_manager.register_task_handler("test_quick", self._test_quick_task)
        self.queue_manager.register_task_handler("test_slow", self._test_slow_task)
        self.queue_manager.register_task_handler("test_error", self._test_error_task)
        
        # Setup agent
        self.agent = ComputerAgent()
        
        logger.info("Setup completed")
        return True
    
    async def cleanup(self):
        """Cleanup test environment"""
        if self.queue_manager:
            await self.queue_manager.stop()
        if self.agent:
            await self.agent.stop()
        logger.info("Cleanup completed")
    
    async def _test_quick_task(self, data, progress_updater):
        """Quick test task (1 second)"""
        task_name = data.get("name", "quick_task")
        await progress_updater(25, f"Starting {task_name}")
        await asyncio.sleep(0.3)
        await progress_updater(50, f"Processing {task_name}")
        await asyncio.sleep(0.4)
        await progress_updater(75, f"Finishing {task_name}")
        await asyncio.sleep(0.3)
        await progress_updater(100, f"Completed {task_name}")
        
        return {
            "success": True,
            "task_name": task_name,
            "duration": 1.0,
            "result": f"Quick task {task_name} completed"
        }
    
    async def _test_slow_task(self, data, progress_updater):
        """Slow test task (5 seconds)"""
        task_name = data.get("name", "slow_task")
        await progress_updater(10, f"Starting {task_name}")
        await asyncio.sleep(1)
        await progress_updater(30, f"Processing step 1 for {task_name}")
        await asyncio.sleep(1)
        await progress_updater(50, f"Processing step 2 for {task_name}")
        await asyncio.sleep(1)
        await progress_updater(70, f"Processing step 3 for {task_name}")
        await asyncio.sleep(1)
        await progress_updater(90, f"Finalizing {task_name}")
        await asyncio.sleep(1)
        await progress_updater(100, f"Completed {task_name}")
        
        return {
            "success": True,
            "task_name": task_name,
            "duration": 5.0,
            "result": f"Slow task {task_name} completed"
        }
    
    async def _test_error_task(self, data, progress_updater):
        """Error test task"""
        task_name = data.get("name", "error_task")
        await progress_updater(25, f"Starting {task_name}")
        await asyncio.sleep(0.5)
        await progress_updater(50, f"About to fail for {task_name}")
        await asyncio.sleep(0.5)
        raise Exception(f"Intentional error in {task_name}")
    
    async def test_basic_queue_operations(self):
        """Test basic queue operations"""
        logger.info("\n=== Testing Basic Queue Operations ===")
        
        # Test adding tasks
        task1_id = await self.queue_manager.enqueue_task(
            "test_quick", 
            {"name": "task1"}, 
            TaskPriority.NORMAL
        )
        
        task2_id = await self.queue_manager.enqueue_task(
            "test_quick", 
            {"name": "task2"}, 
            TaskPriority.HIGH
        )
        
        logger.info(f"Enqueued tasks: {task1_id}, {task2_id}")
        
        # Wait for tasks to complete
        await asyncio.sleep(3)
        
        # Check results
        task1_status = await self.queue_manager.get_task_status(task1_id)
        task2_status = await self.queue_manager.get_task_status(task2_id)
        
        logger.info(f"Task 1 status: {task1_status['status']}")
        logger.info(f"Task 2 status: {task2_status['status']}")
        
        return task1_status['status'] == 'completed' and task2_status['status'] == 'completed'
    
    async def test_parallel_execution(self):
        """Test parallel task execution"""
        logger.info("\n=== Testing Parallel Execution ===")
        
        start_time = datetime.now()
        
        # Enqueue multiple slow tasks that should run in parallel
        task_ids = []
        for i in range(3):
            task_id = await self.queue_manager.enqueue_task(
                "test_slow", 
                {"name": f"parallel_task_{i+1}"}, 
                TaskPriority.NORMAL
            )
            task_ids.append(task_id)
        
        logger.info(f"Enqueued {len(task_ids)} parallel tasks")
        
        # Wait for all tasks to complete
        while True:
            stats = self.queue_manager.get_queue_stats()
            if stats['active'] == 0 and stats['pending'] == 0:
                break
            await asyncio.sleep(0.5)
        
        end_time = datetime.now()
        total_time = (end_time - start_time).total_seconds()
        
        logger.info(f"All parallel tasks completed in {total_time:.2f} seconds")
        
        # Check that tasks ran in parallel (should take ~5 seconds, not 15)
        return total_time < 8  # Allow some overhead
    
    async def test_priority_handling(self):
        """Test task priority handling"""
        logger.info("\n=== Testing Priority Handling ===")
        
        # Enqueue tasks with different priorities
        low_task = await self.queue_manager.enqueue_task(
            "test_quick", 
            {"name": "low_priority"}, 
            TaskPriority.LOW
        )
        
        urgent_task = await self.queue_manager.enqueue_task(
            "test_quick", 
            {"name": "urgent_priority"}, 
            TaskPriority.URGENT
        )
        
        normal_task = await self.queue_manager.enqueue_task(
            "test_quick", 
            {"name": "normal_priority"}, 
            TaskPriority.NORMAL
        )
        
        high_task = await self.queue_manager.enqueue_task(
            "test_quick", 
            {"name": "high_priority"}, 
            TaskPriority.HIGH
        )
        
        # Wait for completion
        await asyncio.sleep(5)
        
        # Check execution order by looking at start times
        urgent_status = await self.queue_manager.get_task_status(urgent_task)
        high_status = await self.queue_manager.get_task_status(high_task)
        normal_status = await self.queue_manager.get_task_status(normal_task)
        low_status = await self.queue_manager.get_task_status(low_task)
        
        # Urgent should start before others
        urgent_start = urgent_status.get('started_at', 0)
        normal_start = normal_status.get('started_at', 0)
        
        logger.info("Priority test completed")
        return urgent_start < normal_start
    
    async def test_error_handling(self):
        """Test error handling and retry mechanism"""
        logger.info("\n=== Testing Error Handling ===")
        
        error_task = await self.queue_manager.enqueue_task(
            "test_error", 
            {"name": "error_test"}, 
            TaskPriority.NORMAL
        )
        
        # Wait for task to fail completely
        await asyncio.sleep(10)  # Allow time for retries
        
        error_status = await self.queue_manager.get_task_status(error_task)
        logger.info(f"Error task status: {error_status['status']}")
        logger.info(f"Error task retries: {error_status['retries']}")
        
        return error_status['status'] == 'failed' and error_status['retries'] > 0
    
    async def test_task_management(self):
        """Test task management operations"""
        logger.info("\n=== Testing Task Management ===")
        
        # Start a slow task
        slow_task = await self.queue_manager.enqueue_task(
            "test_slow", 
            {"name": "manageable_task"}, 
            TaskPriority.NORMAL
        )
        
        # Wait for it to start
        await asyncio.sleep(1)
        
        # Test pause
        paused = await self.queue_manager.pause_task(slow_task)
        logger.info(f"Task paused: {paused}")
        
        await asyncio.sleep(1)
        
        # Test resume
        resumed = await self.queue_manager.resume_task(slow_task)
        logger.info(f"Task resumed: {resumed}")
        
        # Let it complete
        await asyncio.sleep(6)
        
        task_status = await self.queue_manager.get_task_status(slow_task)
        logger.info(f"Final task status: {task_status['status']}")
        
        return task_status['status'] == 'completed'
    
    async def test_queue_stats(self):
        """Test queue statistics"""
        logger.info("\n=== Testing Queue Statistics ===")
        
        # Get initial stats
        initial_stats = self.queue_manager.get_queue_stats()
        logger.info(f"Initial stats: {json.dumps(initial_stats, indent=2)}")
        
        # Add some tasks
        task_ids = []
        for i in range(5):
            task_id = await self.queue_manager.enqueue_task(
                "test_quick", 
                {"name": f"stats_task_{i+1}"}, 
                TaskPriority.NORMAL
            )
            task_ids.append(task_id)
        
        # Check stats during execution
        await asyncio.sleep(0.5)
        active_stats = self.queue_manager.get_queue_stats()
        logger.info(f"Active stats: {json.dumps(active_stats, indent=2)}")
        
        # Wait for completion
        await asyncio.sleep(3)
        final_stats = self.queue_manager.get_queue_stats()
        logger.info(f"Final stats: {json.dumps(final_stats, indent=2)}")
        
        return final_stats['completed'] >= 5
    
    async def test_progress_callbacks(self):
        """Test progress callback system"""
        logger.info("\n=== Testing Progress Callbacks ===")
        
        progress_updates = []
        status_updates = []
        
        async def progress_callback(task_id, progress, message, task_info):
            progress_updates.append({
                "task_id": task_id,
                "progress": progress,
                "message": message,
                "timestamp": datetime.now().timestamp()
            })
            logger.info(f"Progress: {task_id} - {progress}% - {message}")
        
        async def status_callback(task_id, status, event, task_info):
            status_updates.append({
                "task_id": task_id,
                "status": status,
                "event": event,
                "timestamp": datetime.now().timestamp()
            })
            logger.info(f"Status: {task_id} - {status} - {event}")
        
        # Register callbacks
        self.queue_manager.add_progress_callback(progress_callback)
        self.queue_manager.add_status_callback(status_callback)
        
        # Run a task
        task_id = await self.queue_manager.enqueue_task(
            "test_slow", 
            {"name": "callback_test"}, 
            TaskPriority.NORMAL
        )
        
        # Wait for completion
        await asyncio.sleep(7)
        
        logger.info(f"Received {len(progress_updates)} progress updates")
        logger.info(f"Received {len(status_updates)} status updates")
        
        return len(progress_updates) > 0 and len(status_updates) > 0
    
    async def run_all_tests(self):
        """Run all parallel processing tests"""
        logger.info("Starting Parallel Processing Test Suite")
        
        test_results = {}
        
        try:
            # Setup
            if not await self.setup():
                logger.error("Failed to setup test environment")
                return False
            
            # Run tests
            test_results["basic_queue"] = await self.test_basic_queue_operations()
            await asyncio.sleep(1)
            
            test_results["parallel_execution"] = await self.test_parallel_execution()
            await asyncio.sleep(1)
            
            test_results["priority_handling"] = await self.test_priority_handling()
            await asyncio.sleep(1)
            
            test_results["error_handling"] = await self.test_error_handling()
            await asyncio.sleep(1)
            
            test_results["task_management"] = await self.test_task_management()
            await asyncio.sleep(1)
            
            test_results["queue_stats"] = await self.test_queue_stats()
            await asyncio.sleep(1)
            
            test_results["progress_callbacks"] = await self.test_progress_callbacks()
            
            # Print results summary
            logger.info("\n" + "="*60)
            logger.info("PARALLEL PROCESSING TEST RESULTS")
            logger.info("="*60)
            
            passed = 0
            total = len(test_results)
            
            for test_name, result in test_results.items():
                status = "PASS" if result else "FAIL"
                logger.info(f"{test_name:<25}: {status}")
                if result:
                    passed += 1
            
            logger.info("-"*60)
            logger.info(f"TOTAL: {passed}/{total} tests passed")
            logger.info("="*60)
            
            return passed == total
            
        except Exception as e:
            logger.error(f"Test suite failed: {e}")
            return False
        finally:
            await self.cleanup()

async def main():
    """Main test function"""
    tester = ParallelProcessingTester()
    success = await tester.run_all_tests()
    
    if success:
        logger.info("All parallel processing features are working correctly!")
        sys.exit(0)
    else:
        logger.error("Some parallel processing features failed!")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Test interrupted by user")
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        sys.exit(1)