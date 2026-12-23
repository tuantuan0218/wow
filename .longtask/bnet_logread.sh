#!/bin/bash
echo ===SETUP_LOG_0815===
tail -40 /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-20261223T081501.log | cut -c1-220
echo ===PREV_0758_TAIL===
tail -12 /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-20261223T075823.log | cut -c1-220
echo ===DONE===
