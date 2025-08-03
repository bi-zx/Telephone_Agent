"""
Async Queue Manager for Computer Agent
Handles parallel message processing and task management
"""

import asyncio
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Callable
from enum import Enum
from dataclasses import dataclass, field
import json

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TaskStatus(Enum):
    """Task status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"

class TaskPriority(Enum):
    """Task priority enumeration"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

@dataclass
class QueuedTask:
    """Represents a queued task"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: float = 0.0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    callback: Optional[Callable] = None
    timeout: float = 300.0  # 5 minutes default timeout
    retries: int = 0
    max_retries: int = 3
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert task to dictionary for serialization"""
        return {
            "id": self.id,
            "type": self.type,
            "data": self.data,
            "priority": self.priority.value,
            "status": self.status.value,
            "created_at": self.created_at.timestamp(),
            "started_at": self.started_at.timestamp() if self.started_at else None,
            "completed_at": self.completed_at.timestamp() if self.completed_at else None,
            "progress": self.progress,
            "result": self.result,
            "error": self.error,
            "timeout": self.timeout,
            "retries": self.retries,
            "max_retries": self.max_retries
        }

class AsyncQueueManager:
    """Manages async task queues with parallel processing"""
    
    def __init__(self, max_concurrent_tasks: int = 3):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.pending_queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self.active_tasks: Dict[str, QueuedTask] = {}
        self.completed_tasks: Dict[str, QueuedTask] = {}
        self.failed_tasks: Dict[str, QueuedTask] = {}
        self.task_handlers: Dict[str, Callable] = {}
        self.progress_callbacks: List[Callable] = []
        self.status_callbacks: List[Callable] = []
        self.is_running = False
        self.worker_tasks: List[asyncio.Task] = []
        self._lock = asyncio.Lock()
        
    async def start(self):
        """Start the queue manager and worker tasks"""
        if self.is_running:
            logger.warning("Queue manager is already running")
            return
        
        self.is_running = True
        logger.info(f"Starting queue manager with {self.max_concurrent_tasks} concurrent workers")
        
        # Start worker tasks
        for i in range(self.max_concurrent_tasks):
            worker_task = asyncio.create_task(self._worker(f"worker-{i}"))
            self.worker_tasks.append(worker_task)
        
        # Start monitoring task
        monitor_task = asyncio.create_task(self._monitor_tasks())
        self.worker_tasks.append(monitor_task)
        
        logger.info("Queue manager started successfully")
    
    async def stop(self):
        """Stop the queue manager and all worker tasks"""
        if not self.is_running:
            return
        
        logger.info("Stopping queue manager...")
        self.is_running = False
        
        # Cancel all worker tasks
        for task in self.worker_tasks:
            task.cancel()
        
        # Wait for tasks to finish
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        self.worker_tasks.clear()
        
        # Cancel all active tasks
        for task_id in list(self.active_tasks.keys()):
            await self.cancel_task(task_id)
        
        logger.info("Queue manager stopped")
    
    def register_task_handler(self, task_type: str, handler: Callable):
        """Register a handler for a specific task type"""
        self.task_handlers[task_type] = handler
        logger.info(f"Registered handler for task type: {task_type}")
    
    def add_progress_callback(self, callback: Callable):
        """Add a progress update callback"""
        self.progress_callbacks.append(callback)
    
    def add_status_callback(self, callback: Callable):
        """Add a status change callback"""
        self.status_callbacks.append(callback)
    
    async def enqueue_task(self, 
                          task_type: str, 
                          task_data: Dict[str, Any],
                          priority: TaskPriority = TaskPriority.NORMAL,
                          timeout: float = 300.0,
                          callback: Optional[Callable] = None) -> str:
        """Enqueue a new task"""
        
        task = QueuedTask(
            type=task_type,
            data=task_data,
            priority=priority,
            timeout=timeout,
            callback=callback
        )
        
        # Add to priority queue (lower priority number = higher priority)
        priority_value = -priority.value  # Negative for reverse order
        await self.pending_queue.put((priority_value, task.created_at.timestamp(), task))
        
        logger.info(f"Enqueued task {task.id} (type: {task_type}, priority: {priority.name})")
        
        # Notify status callbacks
        await self._notify_status_callbacks(task, "enqueued")
        
        return task.id
    
    async def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific task"""
        async with self._lock:
            # Check active tasks
            if task_id in self.active_tasks:
                return self.active_tasks[task_id].to_dict()
            
            # Check completed tasks
            if task_id in self.completed_tasks:
                return self.completed_tasks[task_id].to_dict()
            
            # Check failed tasks
            if task_id in self.failed_tasks:
                return self.failed_tasks[task_id].to_dict()
            
            # Check pending queue
            temp_queue = []
            found = False
            
            while not self.pending_queue.empty():
                item = await self.pending_queue.get()
                temp_queue.append(item)
                if item[2].id == task_id:
                    found = True
                    task_info = item[2].to_dict()
            
            # Put items back
            for item in temp_queue:
                await self.pending_queue.put(item)
            
            if found:
                return task_info
            
            return None
    
    async def update_task_progress(self, task_id: str, progress: float, message: str = ""):
        """Update task progress"""
        async with self._lock:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                task.progress = max(0.0, min(100.0, progress))
                
                # Notify progress callbacks
                await self._notify_progress_callbacks(task, message)
                
                logger.debug(f"Task {task_id} progress: {progress}% - {message}")
    
    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a specific task"""
        async with self._lock:
            # Cancel active task
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                task.status = TaskStatus.CANCELLED
                task.completed_at = datetime.now()
                
                # Move to failed tasks
                self.failed_tasks[task_id] = task
                del self.active_tasks[task_id]
                
                await self._notify_status_callbacks(task, "cancelled")
                logger.info(f"Cancelled active task {task_id}")
                return True
            
            # Cancel pending task (more complex - need to rebuild queue)
            temp_queue = []
            cancelled = False
            
            while not self.pending_queue.empty():
                item = await self.pending_queue.get()
                if item[2].id == task_id:
                    task = item[2]
                    task.status = TaskStatus.CANCELLED
                    task.completed_at = datetime.now()
                    self.failed_tasks[task_id] = task
                    cancelled = True
                    await self._notify_status_callbacks(task, "cancelled")
                    logger.info(f"Cancelled pending task {task_id}")
                else:
                    temp_queue.append(item)
            
            # Put remaining items back
            for item in temp_queue:
                await self.pending_queue.put(item)
            
            return cancelled
    
    async def pause_task(self, task_id: str) -> bool:
        """Pause a specific task"""
        async with self._lock:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                task.status = TaskStatus.PAUSED
                await self._notify_status_callbacks(task, "paused")
                logger.info(f"Paused task {task_id}")
                return True
            return False
    
    async def resume_task(self, task_id: str) -> bool:
        """Resume a paused task"""
        async with self._lock:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                if task.status == TaskStatus.PAUSED:
                    task.status = TaskStatus.RUNNING
                    await self._notify_status_callbacks(task, "resumed")
                    logger.info(f"Resumed task {task_id}")
                    return True
            return False
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        pending_count = self.pending_queue.qsize()
        active_count = len(self.active_tasks)
        completed_count = len(self.completed_tasks)
        failed_count = len(self.failed_tasks)
        
        return {
            "pending": pending_count,
            "active": active_count,
            "completed": completed_count,
            "failed": failed_count,
            "total_processed": completed_count + failed_count,
            "is_running": self.is_running,
            "max_concurrent": self.max_concurrent_tasks
        }
    
    async def get_active_tasks(self) -> List[Dict[str, Any]]:
        """Get list of currently active tasks"""
        async with self._lock:
            return [task.to_dict() for task in self.active_tasks.values()]
    
    async def get_pending_tasks(self) -> List[Dict[str, Any]]:
        """Get list of pending tasks"""
        temp_queue = []
        pending_tasks = []
        
        while not self.pending_queue.empty():
            item = await self.pending_queue.get()
            temp_queue.append(item)
            pending_tasks.append(item[2].to_dict())
        
        # Put items back
        for item in temp_queue:
            await self.pending_queue.put(item)
        
        return pending_tasks
    
    async def clear_completed_tasks(self):
        """Clear completed and failed tasks history"""
        async with self._lock:
            self.completed_tasks.clear()
            self.failed_tasks.clear()
            logger.info("Cleared completed and failed tasks history")
    
    async def _worker(self, worker_name: str):
        """Worker task that processes queued tasks"""
        logger.info(f"Worker {worker_name} started")
        
        while self.is_running:
            try:
                # Get task from queue with timeout
                try:
                    priority, timestamp, task = await asyncio.wait_for(
                        self.pending_queue.get(), timeout=1.0
                    )
                except asyncio.TimeoutError:
                    continue
                
                # Move task to active tasks
                async with self._lock:
                    self.active_tasks[task.id] = task
                    task.status = TaskStatus.RUNNING
                    task.started_at = datetime.now()
                
                await self._notify_status_callbacks(task, "started")
                logger.info(f"Worker {worker_name} started processing task {task.id}")
                
                # Process the task
                await self._process_task(task, worker_name)
                
            except asyncio.CancelledError:
                logger.info(f"Worker {worker_name} cancelled")
                break
            except Exception as e:
                logger.error(f"Worker {worker_name} error: {e}")
                await asyncio.sleep(1)
        
        logger.info(f"Worker {worker_name} stopped")
    
    async def _process_task(self, task: QueuedTask, worker_name: str):
        """Process a single task"""
        try:
            # Check if task handler exists
            handler = self.task_handlers.get(task.type)
            if not handler:
                raise ValueError(f"No handler registered for task type: {task.type}")
            
            # Set timeout for task execution
            result = await asyncio.wait_for(
                handler(task.data, self._create_progress_updater(task.id)),
                timeout=task.timeout
            )
            
            # Task completed successfully
            async with self._lock:
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.now()
                task.progress = 100.0
                task.result = result
                
                # Move to completed tasks
                self.completed_tasks[task.id] = task
                if task.id in self.active_tasks:
                    del self.active_tasks[task.id]
            
            # Call callback if provided
            if task.callback:
                try:
                    await task.callback(task.id, result, None)
                except Exception as e:
                    logger.error(f"Task callback error: {e}")
            
            await self._notify_status_callbacks(task, "completed")
            logger.info(f"Worker {worker_name} completed task {task.id}")
            
        except asyncio.TimeoutError:
            await self._handle_task_failure(task, f"Task timeout after {task.timeout}s", worker_name)
        except Exception as e:
            await self._handle_task_failure(task, str(e), worker_name)
    
    async def _handle_task_failure(self, task: QueuedTask, error: str, worker_name: str):
        """Handle task failure with retry logic"""
        task.error = error
        task.retries += 1
        
        if task.retries <= task.max_retries:
            # Retry the task
            logger.warning(f"Task {task.id} failed (attempt {task.retries}/{task.max_retries}): {error}. Retrying...")
            task.status = TaskStatus.PENDING
            
            # Re-enqueue with delay
            await asyncio.sleep(min(2 ** task.retries, 30))  # Exponential backoff
            priority_value = -task.priority.value
            await self.pending_queue.put((priority_value, datetime.now().timestamp(), task))
            
            # Remove from active tasks
            async with self._lock:
                if task.id in self.active_tasks:
                    del self.active_tasks[task.id]
        else:
            # Task failed permanently
            async with self._lock:
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                
                # Move to failed tasks
                self.failed_tasks[task.id] = task
                if task.id in self.active_tasks:
                    del self.active_tasks[task.id]
            
            # Call callback with error
            if task.callback:
                try:
                    await task.callback(task.id, None, error)
                except Exception as e:
                    logger.error(f"Task error callback failed: {e}")
            
            await self._notify_status_callbacks(task, "failed")
            logger.error(f"Worker {worker_name} failed task {task.id} permanently: {error}")
    
    async def _monitor_tasks(self):
        """Monitor tasks for timeouts and cleanup"""
        logger.info("Task monitor started")
        
        while self.is_running:
            try:
                current_time = datetime.now()
                timeout_tasks = []
                
                async with self._lock:
                    for task_id, task in self.active_tasks.items():
                        if task.started_at:
                            elapsed = (current_time - task.started_at).total_seconds()
                            if elapsed > task.timeout:
                                timeout_tasks.append(task_id)
                
                # Handle timeout tasks
                for task_id in timeout_tasks:
                    await self.cancel_task(task_id)
                
                # Cleanup old completed/failed tasks (older than 1 hour)
                cutoff_time = current_time - timedelta(hours=1)
                
                async with self._lock:
                    # Clean completed tasks
                    old_completed = [
                        task_id for task_id, task in self.completed_tasks.items()
                        if task.completed_at and task.completed_at < cutoff_time
                    ]
                    for task_id in old_completed:
                        del self.completed_tasks[task_id]
                    
                    # Clean failed tasks
                    old_failed = [
                        task_id for task_id, task in self.failed_tasks.items()
                        if task.completed_at and task.completed_at < cutoff_time
                    ]
                    for task_id in old_failed:
                        del self.failed_tasks[task_id]
                
                if old_completed or old_failed:
                    logger.info(f"Cleaned up {len(old_completed)} completed and {len(old_failed)} failed tasks")
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Task monitor error: {e}")
                await asyncio.sleep(10)
        
        logger.info("Task monitor stopped")
    
    def _create_progress_updater(self, task_id: str):
        """Create a progress updater function for a task"""
        async def update_progress(progress: float, message: str = ""):
            await self.update_task_progress(task_id, progress, message)
        return update_progress
    
    async def _notify_progress_callbacks(self, task: QueuedTask, message: str):
        """Notify all progress callbacks"""
        for callback in self.progress_callbacks:
            try:
                await callback(task.id, task.progress, message, task.to_dict())
            except Exception as e:
                logger.error(f"Progress callback error: {e}")
    
    async def _notify_status_callbacks(self, task: QueuedTask, event: str):
        """Notify all status callbacks"""
        for callback in self.status_callbacks:
            try:
                await callback(task.id, task.status.value, event, task.to_dict())
            except Exception as e:
                logger.error(f"Status callback error: {e}")