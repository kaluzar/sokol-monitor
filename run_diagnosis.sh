#!/bin/bash

# Sokol Monitor Diagnostic and Fix Script
# This script helps diagnose and fix common issues with the Sokol Monitor

echo "=================================================="
echo "Sokol Monitor Diagnostic and Fix Script"
echo "=================================================="
echo "Timestamp: $(date)"
echo

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to kill Chrome processes
kill_chrome_processes() {
    echo "Killing Chrome/Chromium processes..."
    pkill -f chrome 2>/dev/null || true
    pkill -f chromium 2>/dev/null || true
    echo "Chrome processes killed"
}

# Function to clean up Docker
cleanup_docker() {
    echo "Cleaning up Docker containers..."
    docker stop sokol-monitor 2>/dev/null || true
    docker rm sokol-monitor 2>/dev/null || true
    echo "Docker cleanup complete"
}

# Function to check system resources
check_resources() {
    echo "=== SYSTEM RESOURCES ==="
    echo "Memory usage:"
    free -h
    echo
    echo "CPU usage:"
    top -bn1 | head -5
    echo
    echo "Disk usage:"
    df -h /
    echo
}

# Function to check Chrome processes
check_chrome() {
    echo "=== CHROME PROCESSES ==="
    chrome_count=$(ps aux | grep -c "[c]hrome\|[c]hromium" || echo "0")
    echo "Chrome processes running: $chrome_count"
    if [ "$chrome_count" -gt 0 ]; then
        echo "Chrome processes found:"
        ps aux | grep "[c]hrome\|[c]hromium"
    fi
    echo
}

# Function to run Python diagnostic
run_python_diagnostic() {
    echo "=== RUNNING PYTHON DIAGNOSTIC ==="
    if [ -f "diagnose.py" ]; then
        python3 diagnose.py
    else
        echo "diagnose.py not found"
    fi
    echo
}

# Function to fix common issues
fix_issues() {
    echo "=== FIXING COMMON ISSUES ==="
    
    # Kill Chrome processes
    kill_chrome_processes
    
    # Clean up Docker
    cleanup_docker
    
    # Clear system cache if memory is low
    memory_percent=$(free | grep Mem | awk '{printf "%.0f", $3/$2 * 100.0}')
    if [ "$memory_percent" -gt 85 ]; then
        echo "High memory usage detected ($memory_percent%), clearing cache..."
        sync && echo 3 > /proc/sys/vm/drop_caches 2>/dev/null || echo "Cannot clear cache (requires sudo)"
    fi
    
    # Create logs directory
    mkdir -p logs
    chmod 755 logs
    
    echo "Common issues fixed"
}

# Function to start monitoring
start_monitoring() {
    echo "=== STARTING MONITORING ==="
    
    if command_exists docker-compose; then
        echo "Starting with docker-compose..."
        docker-compose up -d
    elif command_exists docker; then
        echo "Starting with docker..."
        docker build -t sokol-monitor .
        docker run -d --name sokol-monitor -m 512m --restart=on-failure:3 sokol-monitor
    else
        echo "Docker not found, running Python script directly..."
        python3 check_availability.py &
        echo "Python script started in background"
    fi
    
    echo "Monitoring started"
}

# Main menu
while true; do
    echo "What would you like to do?"
    echo "1. Run full diagnosis"
    echo "2. Check system resources"
    echo "3. Check Chrome processes"
    echo "4. Fix common issues"
    echo "5. Start monitoring"
    echo "6. Log management"
    echo "7. Kill Chrome processes"
    echo "8. Exit"
    echo
    read -p "Enter your choice (1-8): " choice
    
    case $choice in
        1)
            echo "Running full diagnosis..."
            check_resources
            check_chrome
            run_python_diagnostic
            ;;
        2)
            check_resources
            ;;
        3)
            check_chrome
            ;;
        4)
            fix_issues
            ;;
        5)
            start_monitoring
            ;;
        6)
            echo "=== LOG MANAGEMENT ==="
            echo "1. Show all log files"
            echo "2. Show recent entries (50 lines)"
            echo "3. Show log rotation info"
            echo "4. Clean up old logs"
            echo
            read -p "Choose log option (1-4): " log_choice
            
            case $log_choice in
                1)
                    python3 manage_logs.py --show
                    ;;
                2)
                    python3 manage_logs.py --recent 50
                    ;;
                3)
                    python3 manage_logs.py --info
                    ;;
                4)
                    read -p "Remove logs older than how many days? (default: 30): " days
                    days=${days:-30}
                    python3 manage_logs.py --cleanup $days
                    ;;
                *)
                    echo "Invalid choice"
                    ;;
            esac
            ;;
        7)
            kill_chrome_processes
            ;;
        8)
            echo "Goodbye!"
            exit 0
            ;;
        *)
            echo "Invalid choice. Please try again."
            ;;
    esac
    echo
    echo "Press Enter to continue..."
    read
    echo
done 