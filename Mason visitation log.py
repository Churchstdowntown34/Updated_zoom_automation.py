#!/usr/bin/env python3
import subprocess
import datetime
import sys

NOTE_TITLE = "Mason visitation log"  # case-insensitive match
MISSED_SUFFIX = " missed visits:"
COMPLETED_SUFFIX = " completed visits:"

def fmt_date(d: datetime.date) -> str:
    # "Mon Jul 07"
    return d.strftime("%a %b %d")

def start_end_of_week_monosun(now: datetime.datetime):
    # Monday..Sunday week
    # Python: Monday=0 .. Sunday=6
    monday = (now - datetime.timedelta(days=now.weekday())).date()
    sunday = monday + datetime.timedelta(days=6)
    return monday, sunday

def run_osascript(script: str, *args: str) -> str:
    """Run an AppleScript with optional arguments; returns stdout."""
    cmd = ["osascript", "-"] + list(args)
    proc = subprocess.run(cmd, input=script.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        # Bubble up the stderr for easier debugging
        raise RuntimeError(proc.stderr.decode("utf-8", errors="ignore").strip())
    return proc.stdout.decode("utf-8", errors="ignore").strip()

FIND_NOTE_AS = r'''
on norm(t)
	do shell script "echo " & quoted form of t & " | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9 ]//g'"
end norm

on findNoteCaseInsensitive(targetName)
	tell application "Notes"
		repeat with n in notes
			if my norm(name of n) is equal to my norm(targetName) then return n
		end repeat
	end tell
	return missing value
end findNoteCaseInsensitive

on run argv
	set target to item 1 of argv
	tell application "Notes"
		set theNote to my findNoteCaseInsensitive(target)
		if theNote is missing value then
			return ""
		else
			return name of theNote
		end if
	end tell
end run
'''

GET_BODY_AS = r'''
on run argv
	set noteName to item 1 of argv
	tell application "Notes"
		set theNote to first note whose name is noteName
		return theNote's body
	end tell
end run
'''

PROMPT_AS = r'''
on run argv
	-- Buttons: Yes / No / Logged
	set dlg to display dialog "Did the sperm donor complete his weekly visit?" buttons {"Yes", "No", "Logged"} default button "No"
	return button returned of dlg
end run
'''

# The AppleScript that inserts a line under the proper section or creates it
UPDATE_NOTE_AS = r'''
on norm(t)
	do shell script "echo " & quoted form of t & " | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9 ]//g'"
end norm

on isSectionHeader(t)
	set c to my norm(t)
	return c contains "missed visits" or c contains "completed visits" or c contains "visits he has had"
end isSectionHeader

on run argv
	set noteName to item 1 of argv
	set sectionHeader to item 2 of argv
	set logText to item 3 of argv
	
	tell application "Notes"
		set theNote to first note whose name is noteName
		set bodyText to theNote's body
		set lines to paragraphs of bodyText
		set newBody to ""
		set sectionFound to false
		set appended to false
		
		repeat with i from 1 to count of lines
			set L to item i of lines
			if my norm(L) is equal to my norm(sectionHeader) then
				set sectionFound to true
				set newBody to newBody & L & return
				repeat with j from (i + 1) to (count of lines)
					set N to item j of lines
					if my isSectionHeader(N) then exit repeat
					set newBody to newBody & N & return
					set i to j
				end repeat
				set newBody to newBody & logText & return
				set appended to true
			else
				set newBody to newBody & L & return
			end if
		end repeat
		
		if not sectionFound then
			set formattedHeader to "<b><u>" & sectionHeader & "</u></b>"
			set newBody to newBody & return & formattedHeader & return & logText & return
		end if
		
		if appended or (not sectionFound) then set theNote's body to newBody
	end tell
	return "OK"
end run
'''

def main():
    now = datetime.datetime.now()

    # Only act on Friday(4) or Saturday(5) (Python: Mon=0)
    if now.weekday() not in (4, 5):
        return

    week_start, week_end = start_end_of_week_monosun(now)
    week_range = f"Week of {fmt_date(week_start)} - {fmt_date(week_end)}"
    year_str = str(now.year)

    # Find the actual note name (case-insensitive)
    actual_note_name = run_osascript(FIND_NOTE_AS, NOTE_TITLE)
    if not actual_note_name:
        # Note not found — silently exit (or print for logs)
        return

    # If this week already exists, skip prompting to avoid duplicates
    body = run_osascript(GET_BODY_AS, actual_note_name)
    if week_range in body:
        return

    # Show the prompt
    try:
        choice = run_osascript(PROMPT_AS)
    except RuntimeError:
        # User cancelled dialog or Notes not available
        return

    if choice == "Logged":
        return

    # Determine section + log line
    if choice == "Yes":
        section_header = f"{year_str}{COMPLETED_SUFFIX}"
        log_text = f"{week_range} - Visit completed."
    else:
        section_header = f"{year_str}{MISSED_SUFFIX}"
        log_text = f"{week_range} - Mason canceled/missed visit."

    # Write the update
    try:
        run_osascript(UPDATE_NOTE_AS, actual_note_name, section_header, log_text)
    except RuntimeError as e:
        # If something goes wrong, you can print to stdout/stderr which launchd will capture
        print(f"Update failed: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()