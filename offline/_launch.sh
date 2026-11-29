#!/bin/bash
# start a chain script detached, by name (keeps the script name out of the caller's command line)
cd "$(dirname "$0")/.."
setsid nohup bash "offline/$1" > /dev/null 2>&1 < /dev/null &
echo "started $1 pid $!"
