import os
import logging
import functools
import time
from typing import Callable, Any
from datetime import datetime


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def log_errors(func: Callable) -> Callable:
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
            raise
    
    return wrapper


def log_errors_async(func: Callable) -> Callable:
    @functools.wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
            raise
    
    return wrapper


def measure_time(func: Callable) -> Callable:
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        logger.info(f"{func.__name__} executed in {execution_time:.4f} seconds")
        
        return result
    
    return wrapper


def measure_time_async(func: Callable) -> Callable:
    @functools.wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        result = await func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        logger.info(f"{func.__name__} executed in {execution_time:.4f} seconds")
        
        return result
    
    return wrapper


def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    logger.warning(
                        f"Attempt {attempt + 1}/{max_retries} failed for {func.__name__}: {str(e)}"
                    )
                    if attempt < max_retries - 1:
                        time.sleep(delay * (attempt + 1))
            
            logger.error(f"All {max_retries} attempts failed for {func.__name__}")
            raise last_exception
        
        return wrapper
    
    return decorator


def validate_input(*validators: Callable):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            for i, validator in enumerate(validators):
                if i < len(args):
                    try:
                        validator(args[i])
                    except ValueError as e:
                        logger.error(f"Validation failed for argument {i}: {str(e)}")
                        raise
            
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorator


class PerformanceMonitor:
    def __init__(self):
        self.metrics = {}
    
    def record(self, operation: str, duration: float):
        if operation not in self.metrics:
            self.metrics[operation] = {
                'count': 0,
                'total_time': 0.0,
                'min_time': float('inf'),
                'max_time': 0.0,
                'avg_time': 0.0
            }
        
        self.metrics[operation]['count'] += 1
        self.metrics[operation]['total_time'] += duration
        self.metrics[operation]['min_time'] = min(
            self.metrics[operation]['min_time'], 
            duration
        )
        self.metrics[operation]['max_time'] = max(
            self.metrics[operation]['max_time'], 
            duration
        )
        self.metrics[operation]['avg_time'] = (
            self.metrics[operation]['total_time'] / 
            self.metrics[operation]['count']
        )
    
    def get_metrics(self) -> dict:
        return self.metrics
    
    def reset(self):
        self.metrics = {}
    
    def summary(self) -> str:
        lines = ["Performance Metrics Summary:"]
        lines.append("-" * 60)
        
        for operation, metrics in self.metrics.items():
            lines.append(f"\n{operation}:")
            lines.append(f"  Count: {metrics['count']}")
            lines.append(f"  Total Time: {metrics['total_time']:.4f}s")
            lines.append(f"  Average Time: {metrics['avg_time']:.4f}s")
            lines.append(f"  Min Time: {metrics['min_time']:.4f}s")
            lines.append(f"  Max Time: {metrics['max_time']:.4f}s")
        
        return "\n".join(lines)


performance_monitor = PerformanceMonitor()


def monitor_performance(operation: str):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            result = func(*args, **kwargs)
            end_time = time.time()
            
            duration = end_time - start_time
            performance_monitor.record(operation, duration)
            
            return result
        
        return wrapper
    
    return decorator


class ErrorCollector:
    def __init__(self):
        self.errors = []
    
    def add_error(self, error: Exception, context: dict = None):
        error_info = {
            'timestamp': datetime.now().isoformat(),
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context or {}
        }
        self.errors.append(error_info)
        logger.error(f"Error collected: {error_info}")
    
    def get_errors(self) -> list:
        return self.errors
    
    def clear(self):
        self.errors = []
    
    def has_errors(self) -> bool:
        return len(self.errors) > 0
    
    def summary(self) -> str:
        if not self.errors:
            return "No errors collected."
        
        lines = [f"Error Summary ({len(self.errors)} errors):"]
        lines.append("-" * 60)
        
        for i, error in enumerate(self.errors, 1):
            lines.append(f"\nError {i}:")
            lines.append(f"  Type: {error['error_type']}")
            lines.append(f"  Message: {error['error_message']}")
            lines.append(f"  Timestamp: {error['timestamp']}")
            if error['context']:
                lines.append(f"  Context: {error['context']}")
        
        return "\n".join(lines)


error_collector = ErrorCollector()
