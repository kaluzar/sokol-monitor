#!/usr/bin/env python3
"""
Diagnostic script for Sokol Monitor
Runs comprehensive checks to identify issues
"""

import subprocess
import sys
import time
import os
import json
from datetime import datetime

def run_command(cmd, timeout=30):
    """Run a command and return output"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)

def check_system_resources():
    """Check system resources"""
    print("\n=== SYSTEM RESOURCES ===")
    
    # Memory
    success, output, error = run_command("free -h")
    if success:
        print("Memory Usage:")
        print(output)
    else:
        print(f"Error checking memory: {error}")
    
    # CPU
    success, output, error = run_command("top -bn1 | head -5")
    if success:
        print("CPU Usage:")
        print(output)
    else:
        print(f"Error checking CPU: {error}")
    
    # Disk
    success, output, error = run_command("df -h /")
    if success:
        print("Disk Usage:")
        print(output)
    else:
        print(f"Error checking disk: {error}")

def check_chrome_processes():
    """Check Chrome processes"""
    print("\n=== CHROME PROCESSES ===")
    
    success, output, error = run_command("ps aux | grep -i chrome")
    if success and output.strip():
        print("Chrome processes found:")
        print(output)
    else:
        print("No Chrome processes found")

def check_docker_status():
    """Check Docker status"""
    print("\n=== DOCKER STATUS ===")
    
    # Check if Docker is running
    success, output, error = run_command("docker --version")
    if success:
        print(f"Docker version: {output.strip()}")
    else:
        print(f"Docker not available: {error}")
        return
    
    # Check containers
    success, output, error = run_command("docker ps -a")
    if success:
        print("Docker containers:")
        print(output)
    else:
        print(f"Error checking containers: {error}")
    
    # Check container resources if sokol-monitor exists
    success, output, error = run_command("docker stats sokol-monitor --no-stream")
    if success:
        print("Container resource usage:")
        print(output)
    else:
        print("sokol-monitor container not running")

def check_chrome_installation():
    """Check Chrome/Chromium installation"""
    print("\n=== CHROME INSTALLATION ===")
    
    # Check chromium
    success, output, error = run_command("which chromium")
    if success:
        print(f"Chromium found at: {output.strip()}")
    else:
        print("Chromium not found")
    
    # Check chromedriver
    success, output, error = run_command("which chromedriver")
    if success:
        print(f"ChromeDriver found at: {output.strip()}")
    else:
        print("ChromeDriver not found")
    
    # Check versions
    success, output, error = run_command("chromium --version")
    if success:
        print(f"Chromium version: {output.strip()}")
    else:
        print(f"Error getting Chromium version: {error}")

def test_chrome_startup():
    """Test Chrome startup"""
    print("\n=== CHROME STARTUP TEST ===")
    
    # Test basic Chrome startup
    cmd = "timeout 30 chromium --headless --no-sandbox --disable-gpu --disable-dev-shm-usage --version"
    success, output, error = run_command(cmd)
    
    if success:
        print("✓ Chrome startup test passed")
        print(f"Output: {output.strip()}")
    else:
        print("✗ Chrome startup test failed")
        print(f"Error: {error}")

def test_python_dependencies():
    """Test Python dependencies"""
    print("\n=== PYTHON DEPENDENCIES ===")
    
    try:
        import requests
        print("✓ requests library available")
    except ImportError:
        print("✗ requests library not available")
    
    try:
        import selenium
        print(f"✓ selenium library available (version: {selenium.__version__})")
    except ImportError:
        print("✗ selenium library not available")
    
    try:
        import psutil
        print(f"✓ psutil library available (version: {psutil.__version__})")
    except ImportError:
        print("✗ psutil library not available")

def test_selenium_chrome():
    """Test Selenium with Chrome"""
    print("\n=== SELENIUM CHROME TEST ===")
    
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        
        # Setup Chrome options
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--single-process')
        chrome_options.binary_location = '/usr/bin/chromium'
        
        service = Service('/usr/bin/chromedriver')
        
        print("Attempting to start Chrome with Selenium...")
        
        # Try to create driver
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Test navigation
        print("Testing navigation to Google...")
        driver.get("https://www.google.com")
        
        print("✓ Selenium Chrome test passed")
        print(f"Page title: {driver.title}")
        
        driver.quit()
        
    except Exception as e:
        print("✗ Selenium Chrome test failed")
        print(f"Error: {str(e)}")

def check_network_connectivity():
    """Check network connectivity"""
    print("\n=== NETWORK CONNECTIVITY ===")
    
    # Test basic connectivity
    success, output, error = run_command("ping -c 3 google.com")
    if success:
        print("✓ Internet connectivity available")
    else:
        print("✗ Internet connectivity issues")
        print(f"Error: {error}")
    
    # Test target site
    success, output, error = run_command("curl -I https://klubsokol.nakiedy.pl/")
    if success:
        print("✓ Target site reachable")
    else:
        print("✗ Target site unreachable")
        print(f"Error: {error}")

def check_system_limits():
    """Check system limits"""
    print("\n=== SYSTEM LIMITS ===")
    
    # Check memory limits
    success, output, error = run_command("ulimit -v")
    if success:
        print(f"Virtual memory limit: {output.strip()}")
    
    # Check process limits
    success, output, error = run_command("ulimit -u")
    if success:
        print(f"Process limit: {output.strip()}")
    
    # Check file descriptor limits
    success, output, error = run_command("ulimit -n")
    if success:
        print(f"File descriptor limit: {output.strip()}")

def generate_recommendations():
    """Generate recommendations based on findings"""
    print("\n=== RECOMMENDATIONS ===")
    
    print("Based on the diagnostic results:")
    print("1. If Chrome processes are accumulating, use: python monitor_system.py --kill-chrome")
    print("2. If memory usage is high (>85%), consider reducing Docker memory limits")
    print("3. If Chrome startup fails, check Chrome installation and permissions")
    print("4. If network issues exist, check firewall and DNS settings")
    print("5. Monitor system resources with: python monitor_system.py --continuous")
    print("6. Use docker-compose for better resource management")
    print("7. Check logs regularly: tail -f logs/sokol_checker.log")

def main():
    """Main diagnostic function"""
    print("Sokol Monitor Diagnostic Tool")
    print("=" * 50)
    print(f"Timestamp: {datetime.now().isoformat()}")
    
    # Create logs directory
    os.makedirs('logs', exist_ok=True)
    
    # Run all checks
    check_system_resources()
    check_chrome_processes()
    check_docker_status()
    check_chrome_installation()
    test_python_dependencies()
    test_chrome_startup()
    test_selenium_chrome()
    check_network_connectivity()
    check_system_limits()
    generate_recommendations()
    
    print("\n" + "=" * 50)
    print("Diagnostic complete. Check the output above for issues.")
    print("For more detailed monitoring, run: python monitor_system.py --continuous")

if __name__ == "__main__":
    main() 