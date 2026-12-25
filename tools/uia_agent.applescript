-- uia_agent.applescript — GUI 域常驻 UI 代理: 轮询 /tmp/uia.cmd 执行, 结果写 /tmp/uia.out
repeat 86400 times
	try
		set cmd to do shell script "cat /tmp/uia.cmd 2>/dev/null || true"
		if cmd is not "" then
			do shell script "rm -f /tmp/uia.cmd"
			set res to ""
			try
				if cmd is "esc" then
					tell application "System Events" to key code 53
					set res to "OK esc"
				else if cmd is "return" then
					tell application "System Events" to key code 36
					set res to "OK return"
				else if cmd is "space" then
					tell application "System Events" to key code 49
					set res to "OK space"
				else if cmd is "tab" then
					tell application "System Events" to key code 48
					set res to "OK tab"
				else if cmd starts with "click " then
					set AppleScript's text item delimiters to " "
					set parts to text items of cmd
					set xx to (item 2 of parts) as integer
					set yy to (item 3 of parts) as integer
					tell application "System Events" to click at {xx, yy}
					set res to "OK click " & xx & "," & yy
				else if cmd starts with "dump " then
					set pn to text 6 thru -1 of cmd
					tell application "System Events"
						tell process pn
							set res to "W:" & (count of windows)
							repeat with i from 1 to (count of windows)
								set w to window i
								set res to res & " |W" & i & ":"
								try
									repeat with b in buttons of w
										set res to res & " B[" & (name of b as text) & "|" & ((position of b) as text) & "]"
									end repeat
								end try
								try
									set res to res & " T[" & ((value of every static text of w) as text) & "]"
								end try
							end repeat
						end tell
					end tell
				else
					set res to "UNKNOWN:" & cmd
				end if
			on error e
				set res to "ERR:" & e
			end try
			do shell script "echo " & quoted form of res & " > /tmp/uia.out"
		end if
	end try
	delay 0.4
end repeat
