"""
Health Check Module: Provides system health status.
"""
import logging
import psutil
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_health_status():
    """
    Get system health status.
    Returns:
        dict: Health status information
    """
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        status = "healthy"
        if cpu_percent > 90 or memory.percent > 90 or disk.percent > 90:
            status = "warning"
        if cpu_percent > 95 or memory.percent > 95 or disk.percent > 95:
            status = "critical"

        health = {
            "status": status,
            "timestamp": time.time(),
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "disk_percent": disk.percent,
            "uptime": time.time() - psutil.boot_time()
        }
        logger.info(f"Health check: {status}")
        return health
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {"status": "error", "error": str(e), "timestamp": time.time()}
