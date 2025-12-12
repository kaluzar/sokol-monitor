#!/usr/bin/env python3
"""
System monitoring script for Sokol Monitor
Helps diagnose resource issues and track system health
"""

import psutil
import time
import logging
import os
from datetime import datetime

# Configure logging with rotation
def setup_logging():
    """Setup logging with rotation policy"""
    from logging.handlers import TimedRotatingFileHandler
    
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Create file handler with 7-day rotation
    file_handler = TimedRotatingFileHandler(
        filename='logs/system_monitor.log',
        when='D',  # Daily rotation
        interval=7,  # Every 7 days
        backupCount=4,  # Keep 4 backup files (28 days total)
        encoding='utf-8'
    )
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Set formatter for file handler
    file_handler.setFormatter(formatter)
    
    # Add file handler to logger
    logger.addHandler(file_handler)
    
    # Add console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

# Setup logging
setup_logging()

def get_system_info():
    """Get comprehensive system information"""
    info = {
        'timestamp': datetime.now().isoformat(),
        'cpu_percent': psutil.cpu_percent(interval=1),
        'memory': psutil.virtual_memory()._asdict(),
        'disk': psutil.disk_usage('/')._asdict(),
        'load_avg': os.getloadavg() if hasattr(os, 'getloadavg') else None,
        'boot_time': datetime.fromtimestamp(psutil.boot_time()).isoformat(),
        'chrome_processes': []
    }
    
    # Get Chrome/Chromium processes
    for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent', 'status', 'create_time']):
        try:
            if 'chrome' in proc.info['name'].lower() or 'chromium' in proc.info['name'].lower():
                proc_info = proc.info.copy()
                proc_info['memory_mb'] = proc.info['memory_info'].rss // 1024 // 1024
                proc_info['create_time'] = datetime.fromtimestamp(proc.info['create_time']).isoformat()
                info['chrome_processes'].append(proc_info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    return info

def check_system_health():
    """Check if system is healthy"""
    info = get_system_info()
    
    issues = []
    
    # Memory check
    if info['memory']['percent'] > 85:
        issues.append(f"HIGH MEMORY USAGE: {info['memory']['percent']:.1f}%")
    
    # CPU check
    if info['cpu_percent'] > 80:
        issues.append(f"HIGH CPU USAGE: {info['cpu_percent']:.1f}%")
    
    # Disk check
    if info['disk']['percent'] > 90:
        issues.append(f"HIGH DISK USAGE: {info['disk']['percent']:.1f}%")
    
    # Chrome processes check
    if len(info['chrome_processes']) > 5:
        issues.append(f"TOO MANY CHROME PROCESSES: {len(info['chrome_processes'])}")
    
    total_chrome_memory = sum(proc['memory_mb'] for proc in info['chrome_processes'])
    if total_chrome_memory > 200:  # 200MB limit for Chrome processes
        issues.append(f"CHROME MEMORY USAGE TOO HIGH: {total_chrome_memory}MB")
    
    return info, issues

def log_system_status():
    """Log current system status"""
    info, issues = check_system_health()
    
    logging.info("=== SYSTEM STATUS ===")
    logging.info(f"CPU: {info['cpu_percent']:.1f}%")
    logging.info(f"Memory: {info['memory']['percent']:.1f}% ({info['memory']['used'] // 1024 // 1024}MB / {info['memory']['total'] // 1024 // 1024}MB)")
    logging.info(f"Disk: {info['disk']['percent']:.1f}% ({info['disk']['used'] // 1024 // 1024 // 1024}GB / {info['disk']['total'] // 1024 // 1024 // 1024}GB)")
    
    if info['load_avg']:
        logging.info(f"Load Average: {info['load_avg'][0]:.2f}, {info['load_avg'][1]:.2f}, {info['load_avg'][2]:.2f}")
    
    logging.info(f"Chrome Processes: {len(info['chrome_processes'])}")
    if info['chrome_processes']:
        total_memory = sum(proc['memory_mb'] for proc in info['chrome_processes'])
        logging.info(f"Total Chrome Memory: {total_memory}MB")
        
        for proc in info['chrome_processes']:
            logging.info(f"  PID {proc['pid']}: {proc['name']} - {proc['memory_mb']}MB - {proc['status']}")
    
    if issues:
        logging.warning("SYSTEM ISSUES DETECTED:")
        for issue in issues:
            logging.warning(f"  - {issue}")
    else:
        logging.info("System is healthy")
    
    logging.info("=" * 50)
    
    return len(issues) == 0

def kill_chrome_processes():
    """Kill all Chrome/Chromium processes"""
    killed_count = 0
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if 'chrome' in proc.info['name'].lower() or 'chromium' in proc.info['name'].lower():
                logging.info(f"Killing Chrome process: PID {proc.info['pid']} ({proc.info['name']})")
                proc.kill()
                killed_count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            logging.error(f"Error killing process: {e}")
    
    if killed_count > 0:
        logging.info(f"Killed {killed_count} Chrome processes")
        time.sleep(5)  # Wait for processes to die
    else:
        logging.info("No Chrome processes found to kill")

def main():
    """Main monitoring loop"""
    import argparse
    
    parser = argparse.ArgumentParser(description='System Monitor for Sokol Monitor')
    parser.add_argument('--continuous', action='store_true', help='Run continuous monitoring')
    parser.add_argument('--interval', type=int, default=60, help='Monitoring interval in seconds')
    parser.add_argument('--kill-chrome', action='store_true', help='Kill all Chrome processes')
    parser.add_argument('--check-health', action='store_true', help='Check system health once')
    
    args = parser.parse_args()
    
    # Create logs directory
    os.makedirs('logs', exist_ok=True)
    
    if args.kill_chrome:
        kill_chrome_processes()
        return
    
    if args.check_health:
        is_healthy = log_system_status()
        exit(0 if is_healthy else 1)
    
    if args.continuous:
        logging.info("Starting continuous monitoring...")
        try:
            while True:
                log_system_status()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            logging.info("Monitoring stopped by user")
    else:
        log_system_status()

if __name__ == "__main__":
    main() 