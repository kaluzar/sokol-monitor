# Troubleshooting Guide for Sokol Monitor

## Common Issues and Solutions

### 1. Browser Session Errors (Chrome Crashes)

**Symptoms:**
- `session deleted as the browser has closed the connection`
- `tab crashed`
- `session not created from chrome not reachable`
- Raspberry Pi becoming unresponsive

**Root Causes:**
- Chrome running out of memory on Raspberry Pi
- Too many Chrome processes accumulating
- System resource exhaustion

**Solutions:**

#### A. Check System Resources
```bash
# Check current system status
python monitor_system.py --check-health

# Run continuous monitoring
python monitor_system.py --continuous --interval 30
```

#### B. Kill Zombie Chrome Processes
```bash
# Kill all Chrome processes
python monitor_system.py --kill-chrome

# Or manually:
sudo pkill -f chrome
sudo pkill -f chromium
```

#### C. Monitor Docker Container
```bash
# Check container resource usage
docker stats sokol-monitor

# Check container logs
docker logs sokol-monitor --tail 50

# Check container health
docker inspect sokol-monitor | grep -A 5 Health
```

### 2. Memory Issues

**Symptoms:**
- High memory usage (>85%)
- OOM (Out of Memory) kills
- System becoming unresponsive

**Solutions:**

#### A. Reduce Memory Usage
The improved script now includes:
- Single-process Chrome mode (`--single-process`)
- Disabled unnecessary features (`--disable-images`, `--disable-javascript`)
- Memory pressure management (`--memory-pressure-off`)
- Aggressive cache management (`--aggressive-cache-discard`)

#### B. Docker Memory Limits
```bash
# Run with strict memory limits
docker run -m 512m --memory-swap 512m sokol-monitor
```

#### C. System-level Memory Management
```bash
# Check memory usage
free -h

# Check swap usage
swapon -s

# Clear system cache (if needed)
sudo sync && sudo sysctl vm.drop_caches=3
```

### 3. CPU Overload

**Symptoms:**
- High CPU usage (>80%)
- System lag
- Chrome processes consuming too much CPU

**Solutions:**

#### A. Monitor CPU Usage
```bash
# Check CPU usage
top -p $(pgrep chrome)

# Check system load
uptime
```

#### B. Limit CPU Usage
The script now includes:
- CPU-efficient Chrome options
- Single-process mode to reduce context switching
- Disabled background processes

### 4. Docker Container Issues

**Symptoms:**
- Container repeatedly restarting
- Health checks failing
- Permission errors

**Solutions:**

#### A. Check Container Status
```bash
# Check container status
docker ps -a

# Check container logs
docker logs sokol-monitor

# Check restart count
docker inspect sokol-monitor | grep RestartCount
```

#### B. Fix Permissions
```bash
# Ensure logs directory exists and has correct permissions
mkdir -p logs
chmod 755 logs
```

#### C. Rebuild Container
```bash
# Rebuild with no cache
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### 5. Network Issues

**Symptoms:**
- Connection timeouts
- Website loading errors
- DNS resolution failures

**Solutions:**

#### A. Test Network Connectivity
```bash
# Test basic connectivity
ping google.com

# Test specific site
curl -I https://klubsokol.nakiedy.pl/
```

#### B. Check Docker Network
```bash
# Check container network
docker inspect sokol-monitor | grep -A 10 NetworkSettings
```

## Monitoring Commands

### Real-time Monitoring
```bash
# Monitor system resources continuously
python monitor_system.py --continuous --interval 30

# Monitor Docker container
docker stats sokol-monitor

# Monitor Chrome processes
watch -n 5 "ps aux | grep chrome"
```

### One-time Checks
```bash
# Check system health
python monitor_system.py --check-health

# Check memory usage
free -h

# Check disk usage
df -h

# Check running processes
ps aux | grep chrome
```

### Log Analysis
```bash
# View recent logs
tail -f logs/sokol_checker.log

# Search for errors
grep -i error logs/sokol_checker.log

# Check resource warnings
grep -i "high.*usage" logs/sokol_checker.log

# Show all log files with sizes
python manage_logs.py --show

# Show recent log entries (last 50 lines)
python manage_logs.py --recent 50

# View log rotation configuration
python manage_logs.py --info
```

## Prevention Strategies

### 1. Resource Management
- Set proper Docker memory limits (512MB)
- Use docker-compose for better resource control
- Monitor system health regularly

### 2. Chrome Optimization
- Use headless mode with minimal features
- Single-process mode for lower memory usage
- Disable unnecessary Chrome features

### 3. System Maintenance
- Regular cleanup of zombie processes
- Monitor system resources
- Set up proper logging and alerting

### 4. Error Recovery
- Automatic retry mechanisms
- Graceful cleanup on failures
- Process monitoring and restart

## Emergency Recovery

If your Raspberry Pi becomes unresponsive:

1. **Hard Reset**: Power cycle the device
2. **SSH Access**: If you can still SSH:
   ```bash
   sudo pkill -f chrome
   sudo pkill -f chromium
   docker stop sokol-monitor
   ```
3. **Check Logs**: After restart, check logs for patterns
4. **Adjust Limits**: Reduce memory/CPU limits if needed

## Configuration Tuning

### For Lower Memory Systems (< 1GB RAM)
```yaml
# In docker-compose.yml
mem_limit: 256m
mem_reservation: 128m
```

### For Higher Memory Systems (> 2GB RAM)
```yaml
# In docker-compose.yml  
mem_limit: 1024m
mem_reservation: 512m
```

### Chrome Options Tuning
Add these to Chrome options for even lower resource usage:
```python
chrome_options.add_argument('--disable-background-timer-throttling')
chrome_options.add_argument('--disable-renderer-backgrounding')
chrome_options.add_argument('--disable-backgrounding-occluded-windows')
```

## Log Management and Rotation

### Log Rotation Policy
The application uses automatic log rotation to prevent log files from growing indefinitely:

- **Rotation Schedule**: Every 7 days
- **Backup Files**: 4 files kept (28 days total history)
- **File Pattern**: `sokol_checker.log.YYYY-MM-DD`
- **Automatic Cleanup**: Old files are automatically removed

### Log Management Commands
```bash
# Show all log files with sizes and dates
python manage_logs.py --show

# Show recent log entries (default: 50 lines)
python manage_logs.py --recent 100

# View log rotation configuration
python manage_logs.py --info

# Clean up old log files (older than 30 days)
python manage_logs.py --cleanup 30

# Test log rotation functionality
python manage_logs.py --test-rotation
```

### Log Files Location
- `logs/sokol_checker.log` - Main application logs
- `logs/sokol_checker.log.YYYY-MM-DD` - Rotated log files
- `logs/system_monitor.log` - System monitoring logs
- `logs/chromedriver.log` - ChromeDriver logs

### Log Rotation Benefits
- **Prevents disk space issues** - Logs don't grow indefinitely
- **Maintains history** - Keeps 28 days of log history
- **Automatic management** - No manual intervention required
- **Better performance** - Smaller active log files

## Support

If issues persist:
1. Check logs: `python manage_logs.py --recent 100`
2. Run system health check: `python monitor_system.py --check-health`
3. Check Docker stats: `docker stats sokol-monitor`
4. Review system resources: `free -h` and `top`
5. View all log files: `python manage_logs.py --show` 