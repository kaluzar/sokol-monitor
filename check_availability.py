import requests
import time
import re
import logging
import os
import traceback
import psutil
import signal
import sys
from datetime import date
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import WebDriverException, TimeoutException, SessionNotCreatedException

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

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
        filename='logs/sokol_checker.log',
        when='D',  # Daily rotation
        interval=7,  # Every 7 days
        backupCount=4,  # Keep 4 backup files (28 days total)
        encoding='utf-8'
    )
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Set formatter for file handler
    file_handler.setFormatter(formatter)
    
    # Add file handler to logger
    logger.addHandler(file_handler)
    
    # Add console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    logging.info("Logging configured with 7-day rotation policy")

# Setup logging
setup_logging()

# Global variable to track driver instances
active_drivers = []

def signal_handler(signum, frame):
    """Handle termination signals gracefully"""
    logging.info("Received termination signal, cleaning up...")
    cleanup_all_drivers()
    sys.exit(0)

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

def log_system_resources():
    """Log current system resource usage"""
    try:
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        logging.info(f"System Resources - Memory: {memory.percent}% used ({memory.used // 1024 // 1024} MB / {memory.total // 1024 // 1024} MB), CPU: {cpu_percent}%")
        
        # Log Chrome/Chromium processes
        chrome_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent']):
            try:
                if 'chrome' in proc.info['name'].lower() or 'chromium' in proc.info['name'].lower():
                    chrome_processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        if chrome_processes:
            logging.info(f"Found {len(chrome_processes)} Chrome/Chromium processes:")
            for proc in chrome_processes:
                memory_mb = proc['memory_info'].rss // 1024 // 1024
                logging.info(f"  PID {proc['pid']}: {proc['name']} - {memory_mb} MB RAM")
        
        # Check if system is under stress
        if memory.percent > 85:
            logging.warning(f"HIGH MEMORY USAGE: {memory.percent}%")
            return False
        if cpu_percent > 80:
            logging.warning(f"HIGH CPU USAGE: {cpu_percent}%")
            return False
            
        return True
        
    except Exception as e:
        logging.error(f"Error checking system resources: {e}")
        return True

def cleanup_all_drivers():
    """Clean up all active driver instances"""
#     global active_drivers
    for driver in active_drivers:
        try:
            driver.quit()
        except Exception as e:
            logging.error(f"Error cleaning up driver: {e}")
    active_drivers.clear()

def kill_zombie_chrome_processes():
    """Kill any zombie Chrome/Chromium processes"""
    try:
        killed_count = 0
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if 'chrome' in proc.info['name'].lower() or 'chromium' in proc.info['name'].lower():
                    proc.kill()
                    proc.wait(timeout=3)  # Wait for process to die
                    killed_count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
                pass

        if killed_count > 0:
            logging.info(f"Killed {killed_count} zombie Chrome/Chromium processes")
            time.sleep(2)  # Additional wait for cleanup

            # Clean up Chrome temp directories
            import glob
            import shutil
            for chrome_dir in glob.glob('/tmp/.org.chromium.*'):
                try:
                    shutil.rmtree(chrome_dir, ignore_errors=True)
                    logging.info(f"Removed Chrome temp dir: {chrome_dir}")
                except Exception as e:
                    logging.warning(f"Could not remove {chrome_dir}: {e}")

    except Exception as e:
        logging.error(f"Error killing zombie processes: {e}")

def setup_driver():
    import shutil

    # Use a fixed user data directory in /app (owned by appuser)
    user_data_dir = '/app/chrome_data'

    # Remove and recreate the directory to ensure clean state
    if os.path.exists(user_data_dir):
        try:
            shutil.rmtree(user_data_dir)
            logging.info(f"Removed old Chrome data directory")
        except Exception as e:
            logging.warning(f"Could not remove {user_data_dir}: {e}")

    # Create fresh directory
    os.makedirs(user_data_dir, exist_ok=True)
    crash_dir = '/app/chrome_crashes'
    os.makedirs(crash_dir, exist_ok=True)
    logging.info(f"Created fresh Chrome data directory")

    chrome_options = Options()

    # Essential headless options
    chrome_options.add_argument('--headless')  # Use standard headless mode
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--remote-debugging-pipe')  # Use pipe instead of port
    chrome_options.add_argument(f'--user-data-dir={user_data_dir}')  # Explicitly set user data dir
    chrome_options.add_argument(f'--crash-dumps-dir={crash_dir}')  # Set crash dumps dir to avoid errors

    # Disable user data dir to avoid conflicts
    chrome_options.add_argument('--disable-background-tasks')
    chrome_options.add_argument('--disable-breakpad')
    
    # Resource optimization options for Raspberry Pi
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--disable-software-rasterizer')
    chrome_options.add_argument('--disable-background-timer-throttling')
    chrome_options.add_argument('--disable-renderer-backgrounding')
    chrome_options.add_argument('--disable-backgrounding-occluded-windows')
    chrome_options.add_argument('--disable-background-networking')
    chrome_options.add_argument('--disable-features=TranslateUI,BlinkGenPropertyTrees')
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument('--disable-plugins')
    chrome_options.add_argument('--disable-images')
    chrome_options.add_argument('--disable-javascript')
    chrome_options.add_argument('--disable-default-apps')
    chrome_options.add_argument('--disable-sync')
    chrome_options.add_argument('--disable-web-security')
    chrome_options.add_argument('--disable-features=VizDisplayCompositor')
    
    # Memory optimization
    chrome_options.add_argument('--memory-pressure-off')
    chrome_options.add_argument('--max_old_space_size=256')
    chrome_options.add_argument('--aggressive-cache-discard')
    chrome_options.add_argument('--disable-background-media-strategy')
    
    # Window size optimization
    chrome_options.add_argument('--window-size=800,600')
    chrome_options.add_argument('--start-maximized')
    
    # Stability options
    chrome_options.add_argument('--disable-crash-reporter')
    chrome_options.add_argument('--disable-logging')
    chrome_options.add_argument('--disable-in-process-stack-traces')
    chrome_options.add_argument('--log-level=3')
    chrome_options.add_argument('--silent')
    
    # Process management
    chrome_options.add_argument('--no-zygote')
    chrome_options.add_argument('--disable-gpu-sandbox')
    
    # Set user agent to avoid detection
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (X11; Linux armv7l) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
    # Set binary location
    chrome_options.binary_location = os.getenv('CHROME_BIN', '/usr/bin/google-chrome')
    
    # Configure service
    service = Service(
        executable_path=os.getenv('CHROMEDRIVER_PATH', '/usr/bin/chromedriver')
    )
    
    try:
        driver = webdriver.Chrome(service=service, options=chrome_options)
        # Set timeouts
        driver.set_page_load_timeout(30)
        driver.implicitly_wait(10)

        # Add to active drivers list
#         global active_drivers
        active_drivers.append(driver)

        return driver
        
    except Exception as e:
        logging.error(f"Failed to create Chrome driver: {e}")
        raise

def notify(message):
    requests.post('https://ntfy.sh/sokol-test', data=message)

def check_availability(max_retries=3):
    retry_count = 0
    while retry_count < max_retries:
        driver = None
        try:
            # Kill any existing Chrome processes before starting
            kill_zombie_chrome_processes()

            # Check system resources before starting
            if not log_system_resources():
                logging.warning("System under stress, waiting...")
                time.sleep(10)
                continue

            driver = setup_driver()
            url = 'https://klubsokol.nakiedy.pl/'
            
            logging.info(f"Navigating to {url}")
            driver.get(url)
            
            wait = WebDriverWait(driver, 15)
           
            # Try to find the link by data-id
            # logging.info("Trying to find link with data-id=48203...")
            
            # Find link by data-id attribute
            link = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[data-id='48203']")))
            logging.info(f"Found link with data-id=48203 (Blazej Bravo): {link.text}, href: {link.get_attribute('href')}")
            
            link.click()
            
            # Wait for any <a> elements to appear and log their text
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "a")))
            all_links = driver.find_elements(By.TAG_NAME, "a")
            
            logging.info("Found links after click:")
            for link in all_links:
                try:
                    text = link.text.strip()
                    if text:  # Only log non-empty text
                        time_pattern = r"\d{1,2}:\d{2}"
                        if re.match(time_pattern, text):
                            return True
                except Exception as e:
                    logging.error(f"Error processing link: {e}")
                    notify('Błąd linku.')
                    continue
            return False
        
        except (WebDriverException, SessionNotCreatedException, TimeoutException) as e:
            retry_count += 1
            error_msg = str(e)
            logging.error(f"Browser session error (attempt {retry_count}/{max_retries}): {error_msg}")
            
            # Clean up current driver
            if driver:
                try:
                    driver.quit()
#                     global active_drivers
                    if driver in active_drivers:
                        active_drivers.remove(driver)
                except Exception:
                    pass
                driver = None
            
            # Kill zombie processes after failure
            kill_zombie_chrome_processes()
            
            if retry_count < max_retries:
                wait_time = 30 + (retry_count * 10)  # Increase wait time with each retry
                logging.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                logging.error(f"Max retries reached. Could not establish browser session.")
                notify('Błąd sesji przeglądarki.')
                return False
                
        except Exception as e:
            logging.error(f"Unexpected error occurred: {str(e)}")
            logging.error(traceback.format_exc())
            notify('Nieoczekiwany Błąd! Sprawdź logi.')
            return False
        
        finally:
            if driver:
                try:
                    driver.quit()
#                     global active_drivers
                    if driver in active_drivers:
                        active_drivers.remove(driver)
                except Exception:
                    pass  # Ignore errors when closing the driver

# Main loop to check periodically
while True:
    try:
        # Log system resources at start of each cycle
        log_system_resources()
        
        today = date.today()
        if today.weekday() in [2, 3, 4]:  # 2=Wednesday, 3=Thursday, 4=Friday
            notify('Zaczynam monitorowanie terminu.')
            found = False
            check_interval = 60  # Check every minute by default
            
            while not found:
                try:
                    # Check system health before each availability check
                    if not log_system_resources():
                        logging.warning("System under stress, waiting longer...")
                        kill_zombie_chrome_processes()
                        time.sleep(check_interval * 2)
                        continue
                        
                    if check_availability():
                        notify('Nowy termin Sokół!!!')
                        logging.info("Availability found!")
                        found = True
                    else:
                        logging.info("Availability not found.")
                    
                    # Clean up any remaining processes
                    cleanup_all_drivers()
                    
                    # Wait before next check
                    time.sleep(check_interval)
                    
                except Exception as e:
                    logging.error(f"Error in check loop: {str(e)}")
                    logging.error(traceback.format_exc())
                    logging.info("Continuing after error...")
                    notify('Nieoczekiwany Błąd! Sprawdź logi.')
                    
                    # Clean up after error
                    cleanup_all_drivers()
                    kill_zombie_chrome_processes()
                    
                    time.sleep(check_interval * 2)  # Wait longer after an error
            
            sleep_days = (6-today.weekday() + 1)
            logging.info(f"Taking a nap till Monday ({sleep_days} days)!")
            time.sleep(60 * 60 * 24 * sleep_days)
        else:
            logging.info(f"Today is {today.strftime('%A')}, not checking.")
            now = time.localtime()
            sleep_till = time.mktime((now.tm_year, now.tm_mon, now.tm_mday + 1, 10, 0, 0, 0, 0, 0))
            logging.info(f"Taking a nap till tomorrow. Will resume at: {time.ctime(sleep_till)}")
            time.sleep(sleep_till - time.mktime(now))
        
    except Exception as e:
        logging.error(f"Error in main loop: {str(e)}")
        logging.error(traceback.format_exc())
        logging.info("Restarting main loop after error...")
        notify('Nieoczekiwany Błąd! Retry za 5 minut.')
        
        # Clean up after main loop error
        cleanup_all_drivers()
        kill_zombie_chrome_processes()
        
        time.sleep(300)  # Wait 5 minutes before restarting main loop
    
    time.sleep(60)
