tell application "System Events"
	set out to "START"
	try
		tell process "World of Warcraft"
			set out to out & " WINS:" & (count of windows)
			repeat with i from 1 to (count of windows)
				set w to window i
				set out to out & " |W" & i & ":"
				try
					set out to out & " ROLE:" & (role of w as text)
				end try
				try
					repeat with b in buttons of w
						set out to out & " B[" & (name of b as text) & "|" & ((position of b) as text) & "]"
					end repeat
				end try
				try
					set out to out & " T[" & ((value of every static text of w) as text) & "]"
				end try
				try
					set out to out & " FLD[" & (count of text fields of w) & "]"
				end try
			end repeat
		end tell
	on error e
		set out to out & " ERR:" & e
	end try
	try
		tell process "UserNotificationCenter"
			set out to out & " UNCW:" & (count of windows)
		end tell
	end try
	do shell script "echo " & quoted form of out & " > /tmp/wowui.txt"
end tell
