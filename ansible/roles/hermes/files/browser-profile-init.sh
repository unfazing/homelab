#!/bin/sh
set -eu
# s6 executes this before starting the desktop/Chromium. This profile belongs to
# exactly one browser container. Only transient singleton metadata is removed;
# cookies, passwords, history and other profile data remain untouched.
for name in SingletonLock SingletonSocket SingletonCookie; do
  rm -f "/config/browser-profile/$name"
done
