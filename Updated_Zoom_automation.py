#!/usr/bin/env python3
"""
Zoom multi-class scheduler for macOS
- Multiple classes per weekday (Mon–Fri)
- Same Zoom meeting reused for the same course across days
- Optional passcodes, join offset, leave delay, breaks
- Prefer direct Zoom launch via zoommtg:// (more reliable than GUI clicks)
"""

import time
import subprocess
import schedule
import logging
import psutil
import os
import sys
import re
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta
from typing import List, Dict, Any


SCREENSHOT_DIR = os.path.expanduser("~/Documents/Scripts/Screenshots")

JOIN_BTN_FILES = [
    os.path.join(SCREENSHOT_DIR, "Join_button.png"),
    os.path.join(SCREENSHOT_DIR, "Join_button 2.png"),
    os.path.join(SCREENSHOT_DIR, "Join_button 3.png"),
]

# Single Leave button image
LEAVE_BTN_FILES = [
    os.path.join(SCREENSHOT_DIR, "Leave_button.png"),
]

# Supply EITHER meeting_id/passcode OR a full Zoom "link"
# Meeting examples below are placeholders—replace once you send me the real ones.
CLASS_MEETINGS: Dict[str, Dict[str, str]] = {
    # Keys must match the course codes used in CLASSES below
    "COMP1236": {"meeting_id": "95530503060", "passcode": ""},
    "COMP1238": {"meeting_id": "92756075356", "passcode": ""},
    "COMP1151": {"meeting_id": "92534552973", "passcode": ""},
    "MATH1162": {"meeting_id": "", "passcode": ""},
    "COMP1234": {"meeting_id": "", "passcode": ""},
    "COMM1000": {"meeting_id": "92529278422", "passcode": ""},
}

# Weekly schedule (24h times). join_offset_min = join X minutes before start
# leave_delay_min = leave X minutes after end. Add breaks if you want auto-leave/auto-rejoin mid-class.
CLASSES: Dict[str, List[Dict[str, Any]]] = {
    "Monday": [
        {"name": "COMP1236", "start_time": "10:00", "end_time": "12:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "95530503060"},
        {"name": "COMP1238", "start_time": "13:00", "end_time": "15:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "92756075356"},
        {"name": "COMP1151", "start_time": "16:00", "end_time": "18:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "92534552973"},
    ],
    "Tuesday": [
        {"name": "MATH1162", "start_time": "11:00", "end_time": "13:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "92527672175"},
        {"name": "COMP1234", "start_time": "16:00", "end_time": "18:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "96998859436"},
    ],
    "Wednesday": [
        {"name": "COMP1236", "start_time": "09:00", "end_time": "11:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "98941965205"},
        {"name": "COMM1000", "start_time": "11:00", "end_time": "13:00",  # Note: progress report mentions COMM2000; verify later
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "92529278422"},
    ],
    "Thursday": [
        {"name": "MATH1162", "start_time": "10:00", "end_time": "12:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "97251403704"},
        {"name": "COMP1234", "start_time": "14:00", "end_time": "16:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "91606850424"},
    ],
    "Friday": [
        {"name": "COMP1236", "start_time": "10:00", "end_time": "12:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "98703830840"},
        {"name": "COMP1238", "start_time": "12:00", "end_time": "13:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": [],
         "meeting_id": "95408152885"},
    ],
}
# Optional: one-off sessions by date (YYYY-MM-DD)
# Example:
# ONE_OFF = [
#   {"date": "2025-09-17", "name": "Intro to web development", "start_time": "08:55", "end_time": "10:00",
#    "join_offset_min": 2, "leave_delay_min": 0,
#    "zoom_link": "https://us02web.zoom.us/j/1234567890?pwd=abcd", "passcode": "", "breaks": []}
# ]
ONE_OFF: List[Dict[str, Any]] = []

# =========================
# ===== END OF CONFIG =====
# =========================

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

def open_in_chrome(url: str):
    try:
        subprocess.run(["open", "-a", "Google Chrome", url], check=False)
        logging.debug("Launched Chrome with URL.")
    except Exception as e:
        logging.error(f"Failed to open Chrome: {e}")

def is_zoom_running() -> bool:
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = (proc.info['name'] or "").lower()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if "zoom.us" in name or name == "zoom":
            return True
    return False

def maybe_type_passcode(passcode: str):
    if not passcode:
        return
    try:
        import pyautogui
        time.sleep(2)
        pyautogui.typewrite(passcode)
        pyautogui.press("enter")
        logging.info("Typed passcode.")
    except Exception as e:
        logging.debug(f"Skipping passcode typing: {e}")

def click_image(img_path: str, confidence: float = 0.8) -> bool:
    try:
        import pyautogui
        loc = pyautogui.locateOnScreen(img_path, confidence=confidence)
        if loc:
            pyautogui.click(loc)
            return True
    except Exception as e:
        logging.debug(f"click_image error: {e}")
    return False


# Try each image until one matches; return True on first click.
def click_any_image(image_paths: List[str], confidence: float = 0.8) -> bool:
    """Try each image until one matches; return True on first click."""
    for p in image_paths:
        if not os.path.exists(p):
            logging.debug(f"Image not found on disk: {p}")
            continue
        if click_image(p, confidence=confidence):
            logging.info(f"Clicked image: {os.path.basename(p)}")
            return True
    return False

# ---------- Zoom link parsing & direct launch ----------

ZOOM_ID_RE = re.compile(r"/j/(\d+)")
def extract_from_link(link: str):
    """Return (meeting_id, passcode) from a standard Zoom link if possible."""
    try:
        m = ZOOM_ID_RE.search(link)
        meeting_id = m.group(1) if m else ""
        q = parse_qs(urlparse(link).query)
        # Zoom uses "pwd" query param for passcode when present
        passcode = q.get("pwd", [""])[0]
        return meeting_id, passcode
    except Exception:
        return "", ""

def get_zoom_target(klass: str) -> Dict[str, str]:
    """
    Resolve the final meeting_id and passcode for a class,
    whether provided as id/passcode or as a full link.
    Returns {"meeting_id": "...", "passcode": "...", "link": "..."} (link optional)
    """
    info = CLASS_MEETINGS.get(klass, {}) or {}
    meeting_id = info.get("meeting_id", "") or ""
    passcode = info.get("passcode", "") or ""
    link = info.get("link", "") or ""

    if link and not meeting_id:
        mid, pwd = extract_from_link(link)
        meeting_id = meeting_id or mid
        if not passcode:
            passcode = pwd

    return {"meeting_id": meeting_id, "passcode": passcode, "link": link}


# Helper to launch Zoom directly via URL scheme
def open_zoom_direct(meeting_id: str, passcode: str = ""):
    """Launch Zoom via its URL scheme directly."""
    meeting_id = (meeting_id or "").replace(" ", "")
    if not meeting_id:
        logging.error("No Meeting ID provided.")
        return
    scheme = f"zoommtg://zoom.us/join?action=join&confno={meeting_id}"
    if passcode:
        scheme += f"&pwd={passcode}"
    try:
        subprocess.run(["open", scheme], check=False)
        logging.debug("Launched Zoom via zoommtg://")
    except Exception as e:
        logging.error(f"Failed to launch Zoom via URL scheme: {e}")

def zoom_join_with_fallback(meeting_id: str, passcode: str = "", link_hint: str = ""):
    """Try zoommtg:// first; if Zoom doesn't appear, open https:// link and click Join."""
    meeting_id = (meeting_id or "").replace(" ", "")
    if not meeting_id:
        logging.error("zoom_join_with_fallback: missing meeting_id")
        return

    # 1) Try direct zoommtg://
    open_zoom_direct(meeting_id, passcode)
    # Poll for Zoom process up to ~12s
    for _ in range(12):
        if is_zoom_running():
            logging.debug("Zoom process detected after zoommtg://")
            time.sleep(3)  # small extra pause to let UI settle
            return
        time.sleep(1)

    logging.warning("zoommtg:// did not bring up Zoom; falling back to https://")

    # 2) Fallback to https://... which should prompt to open Zoom
    url = link_hint or f"https://zoom.us/j/{meeting_id}"
    open_in_chrome(url)
    # Give browser/Zoom time to prompt and open
    time.sleep(7)

    # Best-effort: click any visible Join button (browser or Zoom app)
    try:
        if click_any_image(JOIN_BTN_FILES, confidence=0.8):
            logging.info("Clicked a Join button after https fallback.")
        else:
            logging.debug("No Join button matched after https fallback.")
    except Exception as e:
        logging.debug(f"Join click skipped during fallback: {e}")

    # If a passcode exists and Zoom shows a passcode field, type it
    maybe_type_passcode(passcode)

# ---------- Join/Leave ----------

def join_meeting(klass: str, zoom_link: str = "", passcode: str = "", meeting_id_override: str = ""):
    """
    Prefer meeting_id from CLASS_MEETINGS; fallback to raw link if needed.
    """
    logging.info(f"[JOIN] {klass} — opening Zoom.")

    target = get_zoom_target(klass)
    meeting_id = target["meeting_id"]
    zpass = target["passcode"] or passcode
    link = target["link"] or zoom_link

    if meeting_id_override:
        meeting_id = meeting_id_override

    if meeting_id:
        zoom_join_with_fallback(meeting_id, zpass, link_hint=link)
        return

    if link:
        open_in_chrome(link)
        time.sleep(15)
        if not is_zoom_running():
            logging.error("Zoom did not launch after opening the link.")
            return
        maybe_type_passcode(zpass)
    else:
        logging.error("No meeting_id or link available to join this meeting.")

def leave_meeting(klass: str):
    logging.info(f"[LEAVE] {klass} — attempting to leave Zoom.")
    if not is_zoom_running():
        logging.info("Zoom not running. Skipping leave.")
        return
    try:
        # Optional: try to click Leave button if you want to guarantee disconnect
        if click_any_image(LEAVE_BTN_FILES, confidence=0.8):
            logging.info("Clicked a Leave button image.")
        else:
            logging.debug("No Leave button image matched; you may still be connected.")
    except Exception as e:
        logging.error(f"Error leaving meeting: {e}")

# ---------- Scheduling ----------

def parse_hhmm(t: str) -> datetime:
    today = datetime.now()
    h, m = map(int, t.split(":"))
    return today.replace(hour=h, minute=m, second=0, microsecond=0)

def schedule_session(day_name: str, sess: Dict[str, Any]):
    name = sess["name"]

    tgt = get_zoom_target(name)
    link = tgt.get("link", "")
    passcode = tgt.get("passcode", "")
    meeting_id_override = (sess.get("meeting_id") or "").replace(" ", "")

    start = sess["start_time"]
    end = sess["end_time"]
    join_offset = int(sess.get("join_offset_min", 0))
    leave_delay = int(sess.get("leave_delay_min", 0))
    breaks = sess.get("breaks", []) or []

    start_dt = parse_hhmm(start) - timedelta(minutes=join_offset)
    end_dt = parse_hhmm(end) + timedelta(minutes=leave_delay)
    join_at = start_dt.strftime("%H:%M")
    leave_at = end_dt.strftime("%H:%M")

    logging.debug(f"{day_name} {name}: join {join_at}, leave {leave_at}, breaks={breaks}")

    day_map = {
        "Monday": schedule.every().monday,
        "Tuesday": schedule.every().tuesday,
        "Wednesday": schedule.every().wednesday,
        "Thursday": schedule.every().thursday,
        "Friday": schedule.every().friday,
    }
    if day_name not in day_map:
        logging.warning(f"Unsupported day: {day_name}")
        return

    day_map[day_name].at(join_at).do(
        join_meeting,
        klass=name,
        zoom_link=link,
        passcode=passcode,
        meeting_id_override=meeting_id_override,
    )

    for br in breaks:
        bs = br.get("start"); be = br.get("end")
        if bs and be:
            day_map[day_name].at(bs).do(leave_meeting, klass=f"{name} (break start)")
            day_map[day_name].at(be).do(
                join_meeting,
                klass=f"{name} (back from break)",
                zoom_link=link,
                passcode=passcode,
                meeting_id_override=meeting_id_override,
            )

    day_map[day_name].at(leave_at).do(leave_meeting, klass=name)

def schedule_for_today():
    today_name = datetime.now().strftime("%A")
    sessions = CLASSES.get(today_name, [])
    if not sessions:
        logging.info(f"No classes scheduled for {today_name}.")
        return
    for sess in sessions:
        if sess["name"] not in CLASS_MEETINGS:
            logging.error(f"No meeting mapping set for class: {sess['name']}. Add it in CLASS_MEETINGS.")
            continue
        schedule_session(today_name, sess)
    logging.info(f"Scheduled {len(sessions)} session(s) for {today_name}.")

def schedule_one_off_for_today():
    today_str = datetime.now().strftime("%Y-%m-%d")
    matched = [s for s in ONE_OFF if s.get("date") == today_str]
    for s in matched:
        name = s["name"]
        link = s.get("zoom_link", "")
        passcode = s.get("passcode", "")
        meeting_id_override = (s.get("meeting_id") or "").replace(" ", "")

        join_offset = int(s.get("join_offset_min", 0))
        leave_delay = int(s.get("leave_delay_min", 0))
        breaks = s.get("breaks", []) or []

        start_dt = parse_hhmm(s["start_time"]) - timedelta(minutes=join_offset)
        end_dt = parse_hhmm(s["end_time"]) + timedelta(minutes=leave_delay)

        schedule.every().day.at(start_dt.strftime("%H:%M")).do(
            join_meeting, klass=name, zoom_link=link, passcode=passcode, meeting_id_override=meeting_id_override
        )

        for br in breaks:
            bs = br.get("start"); be = br.get("end")
            if bs and be:
                schedule.every().day.at(bs).do(leave_meeting, klass=f"{name} (break start)")
                schedule.every().day.at(be).do(
                    join_meeting, klass=f"{name} (back from break)", zoom_link=link, passcode=passcode, meeting_id_override=meeting_id_override
                )

        schedule.every().day.at(end_dt.strftime("%H:%M")).do(leave_meeting, klass=name)

    if matched:
        logging.info(f"Scheduled {len(matched)} one-off session(s) for today.")


# ---------- Late wake / catch-up join ----------

def _now_hhmm() -> str:
    return datetime.now().strftime("%H:%M")


def _time_to_minutes(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m



def catch_up_tick(grace_min: int = 20):
    """If we woke late or the script restarted, auto-join classes that should already be in session.
    Joins if the scheduled join time (start - join_offset) was within the last `grace_min` minutes
    and the class end (plus leave_delay) hasn't passed yet.
    """
    today_name = datetime.now().strftime("%A")
    sessions = CLASSES.get(today_name, [])
    if not sessions:
        return

    now_min = _time_to_minutes(_now_hhmm())

    for sess in sessions:
        name = sess["name"]
        start_min = _time_to_minutes(sess["start_time"]) - int(sess.get("join_offset_min", 0))
        end_min = _time_to_minutes(sess["end_time"]) + int(sess.get("leave_delay_min", 0))

        # Only consider if we're inside the class window
        if not (start_min <= now_min <= end_min):
            continue

        # Only auto-join if the scheduled join moment was within the grace window
        if now_min - start_min <= grace_min:
            meeting_id_override = (sess.get("meeting_id") or "").replace(" ", "")
            tgt = get_zoom_target(name)
            link = tgt.get("link", "")
            passcode = tgt.get("passcode", "")
            logging.info(f"[CATCH-UP] Auto-joining {name} (missed or late wake).")
            join_meeting(name, zoom_link=link, passcode=passcode, meeting_id_override=meeting_id_override)

# ---------- Next-join countdown (quality-of-life logging) ----------

def _today_sessions_with_join_times() -> List[Dict[str, Any]]:
    """Return today's sessions with computed join_at (HH:MM) taking join_offset into account."""
    today_name = datetime.now().strftime("%A")
    sessions = CLASSES.get(today_name, [])
    results: List[Dict[str, Any]] = []
    for s in sessions:
        start_dt = parse_hhmm(s["start_time"]) - timedelta(minutes=int(s.get("join_offset_min", 0)))
        results.append({**s, "join_at": start_dt.strftime("%H:%M")})
    return results


def _mins_until(hhmm: str) -> int:
    now = datetime.now()
    h, m = map(int, hhmm.split(":"))
    tgt = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return int((tgt - now).total_seconds() // 60)


def log_next_join_eta():
    """Log a friendly countdown to the next scheduled join today."""
    sessions = _today_sessions_with_join_times()
    if not sessions:
        logging.debug("[NEXT] No sessions today.")
        return
    # Find the next session whose join_at is now or in the future
    now_str = datetime.now().strftime("%H:%M")
    upcoming = sorted([s for s in sessions if s["join_at"] >= now_str], key=lambda s: s["join_at"]) 
    if not upcoming:
        logging.debug("[NEXT] All joins for today have passed.")
        return
    nxt = upcoming[0]
    mins = _mins_until(nxt["join_at"]) 
    # Bound the value for nicer logs
    if mins < 0:
        mins = 0
    logging.info(f"[NEXT] {nxt['name']} joins at {nxt['join_at']} (in {mins} min)")

# ---------- Validation & Main ----------

def validate_config():
    ok = True
    for day, sessions in CLASSES.items():
        for s in sessions:
            nm = s["name"]
            session_has_meeting_id = bool((s.get("meeting_id") or "").strip())
            if nm not in CLASS_MEETINGS:
                logging.error(f"[CONFIG] Class '{nm}' is in CLASSES but missing in CLASS_MEETINGS.")
                ok = False
                continue
            tgt = get_zoom_target(nm)
            if not (session_has_meeting_id or tgt["meeting_id"] or tgt["link"]):
                logging.warning(f"[CONFIG] '{nm}' has no meeting_id in session and no class-level meeting/link. The session will be scheduled but join will be skipped until an ID is provided.")
    if ok:
        logging.info("[CONFIG] Class schedule and meetings look OK.")
    return ok

def main():
    logging.info("Zoom multi-class scheduler starting…")
    # Log presence of expected button images at startup
    for p in JOIN_BTN_FILES + LEAVE_BTN_FILES:
        logging.info(f"[IMG] {'FOUND' if os.path.exists(p) else 'MISSING'}  {p}")
    validate_config()
    schedule_for_today()
    schedule_one_off_for_today()
    logging.debug("Running immediate catch-up on startup…")
    catch_up_tick(grace_min=30)
    log_next_join_eta()

    # Heartbeat logging
    import datetime as _dt
    def heartbeat():
        now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logging.info(f"[HEARTBEAT] Script is running… {now}")
    schedule.every(1).minutes.do(heartbeat)
    schedule.every(1).minutes.do(catch_up_tick)
    schedule.every(1).minutes.do(log_next_join_eta)

    while True:
        schedule.run_pending()
        time.sleep(1)


# ---- Manual test mode: python Updated_Zoom_automation.py --test COMP1238 --id "927 5607 5356"
if len(sys.argv) >= 3 and sys.argv[1] == "--test":
    which = sys.argv[2]
    mid = ""
    if len(sys.argv) >= 5 and sys.argv[3] == "--id":
        mid = sys.argv[4]
    logging.info(f"[TEST] Manual join for {which} (override id={mid or 'auto'})")
    join_meeting(which, meeting_id_override=mid)
    sys.exit(0)

if __name__ == "__main__":
    main()
