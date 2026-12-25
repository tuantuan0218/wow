#!/bin/bash
cd '/Applications/World of Warcraft/_forever_/Logs/'
for f in General.log Connection.log WowConnection.log; do echo "=== $f"; head -c 600 $f; echo ""; done
echo "=== threadpool (tail)"
tail -c 600 threadpool.log
