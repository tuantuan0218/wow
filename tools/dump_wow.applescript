tell application "System Events"
	set out to ""
	key code 53
	delay 1.2
	set out to out & "UNC_LEFT:" & (count of (every process whose name is "UserNotificationCenter"))
	tell process "World of Warcraft"
		set out to out & " | WOWWINS:" & (count of windows)
		repeat with w in windows
			set out to out & " || WIN[" & (name of w as text) & "]"
			try
				set out to out & " BTNS=" & (count of buttons of w)
				repeat with b in buttons of w
					set out to out & " <" & (name of b as text) & "|" & ((position of b) as text) & ">"
				end repeat
			on error e1
				set out to out & " BTNERR:" & e1
			end try
			try
				set out to out & " TXT:" & (value of every static text of w as text)
			end try
		end repeat
	end tell
	do shell script "echo " & quoted form of out & " > /tmp/osa_out.txt"
end tell
