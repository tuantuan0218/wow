#!/bin/bash
echo ===CRASH_HEAD===
head -80 "/Users/Shared/Battle.net/Setup/bna/Errors/2026-12-23 16.22.38 Crash.txt" | cut -c1-240
echo ===CRASH_GREP===
grep -iE 'exception|signal|crash reason|termination|abort' "/Users/Shared/Battle.net/Setup/bna/Errors/2026-12-23 16.22.38 Crash.txt" | head -12 | cut -c1-240
echo ===DONE===
