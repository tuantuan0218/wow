@echo off
REM air_eye.cmd ? ???????JXA?? -> OCR -> sftp??
REM ??: air_eye.cmd [??png????? .longtask\tmp\air_eye_latest.png]
set OUT=%1
if "%OUT%"=="" set OUT=.longtask\tmp\air_eye_latest.png
python tools\air_ssh.py "osascript -l JavaScript /tmp/eyecap.js /tmp/air_eye_now.png" || exit /b 1
python tools\air_ssh.py "swift /tmp/ocr.swift /tmp/air_eye_now.png 2>/dev/null | head -40" 
python -c "import sys; sys.path.insert(0, r'D:\tdsh\pymods'); sys.path.insert(0, r'D:\tdsh\wow\tools'); from air_ssh import connect; cli=connect(); s=cli.open_sftp(); s.get('/tmp/air_eye_now.png', r'%OUT%'); s.close(); cli.close(); print('pulled -> %OUT%')"
