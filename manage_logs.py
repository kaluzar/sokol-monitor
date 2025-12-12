#!/usr/bin/env python3
"""
Log Management Script for Sokol Monitor
Helps manage log files and rotation settings
"""

import os
import sys
import glob
import time
from datetime import datetime, timedelta
import argparse

def get_log_files():
    """Get all log files in the logs directory"""
    log_files = []
    if os.path.exists('logs'):
        # Get all log files including rotated ones
        patterns = [
            'logs/sokol_checker.log*',
            'logs/system_monitor.log*',
            'logs/chromedriver.log*'
        ]
        
        for pattern in patterns:
            log_files.extend(glob.glob(pattern))
    
    return sorted(log_files)

def show_log_files():
    """Show all log files with their sizes and dates"""
    log_files = get_log_files()
    
    if not log_files:
        print("No log files found.")
        return
    
    print("Log Files:")
    print("-" * 60)
    print(f"{'File':<35} {'Size':<10} {'Modified':<15}")
    print("-" * 60)
    
    total_size = 0
    for log_file in log_files:
        try:
            size = os.path.getsize(log_file)
            total_size += size
            
            # Convert size to human readable format
            if size < 1024:
                size_str = f"{size}B"
            elif size < 1024 * 1024:
                size_str = f"{size/1024:.1f}KB"
            else:
                size_str = f"{size/(1024*1024):.1f}MB"
            
            # Get modification time
            mod_time = os.path.getmtime(log_file)
            mod_date = datetime.fromtimestamp(mod_time).strftime('%Y-%m-%d %H:%M')
            
            print(f"{log_file:<35} {size_str:<10} {mod_date:<15}")
            
        except OSError as e:
            print(f"{log_file:<35} ERROR: {e}")
    
    print("-" * 60)
    if total_size < 1024:
        total_str = f"{total_size}B"
    elif total_size < 1024 * 1024:
        total_str = f"{total_size/1024:.1f}KB"
    else:
        total_str = f"{total_size/(1024*1024):.1f}MB"
    
    print(f"Total size: {total_str}")

def show_recent_logs(lines=50):
    """Show recent log entries"""
    log_files = ['logs/sokol_checker.log', 'logs/system_monitor.log']
    
    for log_file in log_files:
        if os.path.exists(log_file):
            print(f"\n=== Recent entries from {log_file} ===")
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    all_lines = f.readlines()
                    recent_lines = all_lines[-lines:]
                    for line in recent_lines:
                        print(line.strip())
            except Exception as e:
                print(f"Error reading {log_file}: {e}")

def cleanup_old_logs(days=30):
    """Clean up log files older than specified days"""
    log_files = get_log_files()
    cutoff_date = datetime.now() - timedelta(days=days)
    
    removed_files = []
    for log_file in log_files:
        try:
            mod_time = os.path.getmtime(log_file)
            mod_date = datetime.fromtimestamp(mod_time)
            
            if mod_date < cutoff_date:
                os.remove(log_file)
                removed_files.append(log_file)
                print(f"Removed: {log_file}")
        except Exception as e:
            print(f"Error processing {log_file}: {e}")
    
    if removed_files:
        print(f"\nRemoved {len(removed_files)} old log files")
    else:
        print("No old log files to remove")

def test_log_rotation():
    """Test log rotation functionality"""
    print("Testing log rotation...")
    
    # Import logging setup
    import logging
    from logging.handlers import TimedRotatingFileHandler
    
    # Create a test logger
    test_logger = logging.getLogger('test_rotation')
    test_logger.setLevel(logging.INFO)
    
    # Clear any existing handlers
    test_logger.handlers.clear()
    
    # Create file handler with immediate rotation for testing
    handler = TimedRotatingFileHandler(
        filename='logs/test_rotation.log',
        when='S',  # Rotate every second (for testing)
        interval=1,
        backupCount=3,
        encoding='utf-8'
    )
    
    formatter = logging.Formatter('%(asctime)s - %(message)s')
    handler.setFormatter(formatter)
    test_logger.addHandler(handler)
    
    # Generate some log entries
    for i in range(10):
        test_logger.info(f"Test log entry {i+1}")
        time.sleep(1.1)  # Sleep slightly more than 1 second to trigger rotation
    
    print("Log rotation test complete. Check logs/test_rotation.log* files")

def show_rotation_info():
    """Show information about log rotation configuration"""
    print("Log Rotation Configuration:")
    print("-" * 40)
    print("Main Application (sokol_checker.log):")
    print("  - Rotation: Every 7 days")
    print("  - Backup files: 4 (28 days total)")
    print("  - File pattern: sokol_checker.log.YYYY-MM-DD")
    print()
    print("System Monitor (system_monitor.log):")
    print("  - Rotation: Every 7 days")
    print("  - Backup files: 4 (28 days total)")
    print("  - File pattern: system_monitor.log.YYYY-MM-DD")
    print()
    print("ChromeDriver (chromedriver.log):")
    print("  - No rotation (handled by Chrome)")
    print("  - Manual cleanup recommended")

def main():
    parser = argparse.ArgumentParser(description='Log Management for Sokol Monitor')
    parser.add_argument('--show', action='store_true', help='Show all log files')
    parser.add_argument('--recent', type=int, default=50, help='Show recent log entries (default: 50)')
    parser.add_argument('--cleanup', type=int, metavar='DAYS', help='Remove log files older than DAYS')
    parser.add_argument('--test-rotation', action='store_true', help='Test log rotation functionality')
    parser.add_argument('--info', action='store_true', help='Show rotation configuration info')
    
    args = parser.parse_args()
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    if args.show:
        show_log_files()
    elif args.recent:
        show_recent_logs(args.recent)
    elif args.cleanup:
        cleanup_old_logs(args.cleanup)
    elif args.test_rotation:
        test_log_rotation()
    elif args.info:
        show_rotation_info()
    else:
        # Default action: show log files
        show_log_files()
        print("\nUse --help for more options")

if __name__ == "__main__":
    main() 