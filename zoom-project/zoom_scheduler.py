import pyautogui
import time
import webbrowser
import schedule
import logging
import psutil
import os

# Define paths to screenshots
screenshot_dir = os.path.join(os.path.dirname(__file__), 'screenshots')
join_button_path = os.path.join(screenshot_dir, 'join_button.png')
leave_button_path = os.path.join(screenshot_dir, 'leave_button.png')

# Set up logging for debugging
logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s")

# Dictionary to store meeting links, passcodes, and times
meetings = {

"Monday": {"link: "https://zoom.us/j/96398049475"}, "join_time": "09:00", "leave_time": "15:55"},
    "Tuesday": {"link": "https://zoom.us/j/96398049475", "join_time": "09:00", "leave_time": "15:55"},
    "Wednesday": {"link": "https://zoom.us/j/96398049475", "join_time": "09:00", "break_start": "12:00", "break_end": "13:00", "leave_time": "15:45"},
    "Thursday": {"link": "https://zoom.us/j/96398049475", "join_time": "09:00", "break_start": "12:00", "break_end": "13:00", "leave_time": "15:45"},
}

def is_zoom_running():
    """Check if Zoom is currently running."""
    for proc in psutil.process_iter(['pid', 'name']):
        if "zoom.us" in proc.info['name'].lower():
            logging.debug("Zoom is running.")
            return True
    logging.debug("Zoom is not running.")
    return False

def join_meeting(link, passcode=None):
    """Function to join a Zoom meeting"""
    logging.info(f"Attempting to join meeting at {time.strftime('%H:%M')} with link: {link}")
    try:
        # Use Google Chrome explicitly to open the Zoom link
        logging.debug("Opening Google Chrome...")
        webbrowser.get("chrome").open(link)
        time.sleep(20)  # Wait longer for Zoom to open (increased from 10 to 20 seconds)
        logging.debug("Waiting for Zoom to open...")

        # Ensure Zoom is running
        if not is_zoom_running():
            logging.error("Zoom did not launch after opening the link.")
            return

        # Focus on the Zoom window (may require additional setup on macOS)
        logging.debug("Focusing on Zoom window...")
        pyautogui.hotkey('command', 'tab')  # Switch to Zoom window (if it's the most recent app)
        time.sleep(2)

        # Locate and click the "Join" button using a screenshot
        logging.debug("Locating Join button...")
        join_button_location = pyautogui.locateOnScreen(join_button_path, confidence=0.8)
        if join_button_location:
            logging.debug("Join button found. Clicking...")
            pyautogui.click(join_button_location)
        else:
            logging.error("Join button not found on screen.")
            return

        logging.info("Join attempt completed.")
    except Exception as e:
        logging.error(f"Error joining meeting: {e}")

def maximize_zoom_window():
    zoom_windows = pyautogui.getWindowsWithTitle("Zoom Meeting")  # Or some unique identifier
    if zoom_windows:
        zoom_window = zoom_windows[0]  # Assuming there's only one Zoom Meeting window
        if not zoom_window.isMaximized:
            zoom_window.maximize()
            time.sleep(2)  # Give it time to maximize

def leave_meeting():
    """Function to leave a Zoom meeting if it's still running"""
    logging.info(f"Attempting to leave meeting at {time.strftime('%H:%M')}...")

    if is_zoom_running():
        try:
            maximize_zoom_window()  # Maximize the window before trying to leave

            # Locate and click the "Leave" button using a screenshot
            logging.debug("Locating Leave button...")
            leave_button_location = pyautogui.locateOnScreen(leave_button_path, confidence=0.8)
            if leave_button_location:
                logging.debug("Leave button found. Clicking...")
                pyautogui.click(leave_button_location)
            else:
                logging.error("Leave button not found on screen.")
                return

            logging.info("Successfully left the meeting.")
        except Exception as e:
            logging.error(f"Error leaving meeting: {e}")
    else:
        logging.info("Zoom is not running. Skipping leave attempt.")

def schedule_meetings():
    """Schedule meetings based on the dictionary, including break times"""
    today = time.strftime("%A")  # Get the current day of the week
    if today in meetings:
        details = meetings[today]
        logging.debug(f"Scheduling meetings for {today}: {details}")

        # Schedule join, break, and leave times
        schedule.every().day.at(details["join_time"]).do(join_meeting, details["link"])
        schedule.every().day.at(details["break_start"]).do(leave_meeting)
        schedule.every().day.at(details["break_end"]).do(join_meeting, details["link"])
        schedule.every().day.at(details["leave_time"]).do(leave_meeting)

        logging.info(f"Scheduled all Zoom actions for {today}")
    else:
        logging.info(f"No meetings scheduled for {today}.")

def main():
    logging.info("Zoom Meeting Scheduler is running...")
    schedule_meetings()
    while True:
        schedule.run_pending()
        time.sleep(1)  # Sleep briefly to avoid high CPU usage

if __name__ == "__main__":
    main()
