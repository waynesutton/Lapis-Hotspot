#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
app="$HOME/.local/share/lapis-hotspot-community"
unitdir="$HOME/.config/systemd/user"
unit="$unitdir/lapis-hotspot-community.service"
if [ -e "$app" ] || [ -e "$unit" ] || [ -e "$unitdir/lapis-hotspot.service" ]; then
    echo 'Existing installation or older watcher detected. Review before installing.' >&2
    exit 1
fi
for tool in nmcli busctl python3; do command -v "$tool" >/dev/null; done
/usr/bin/python3 -B -E -s -c 'import configure, prompt; assert len(prompt.render(True)) == 12000'
mkdir -p "$unitdir" "$HOME/.local/share"
mkdir "$app"
cp hotspot.py configure.py prompt.py panel.py panel.html LICENSE "$app/"
cp -R vendor "$app/"
cp lapis-hotspot-community.service "$unit"
echo 'Installed locally. No service started. Run ./manage setup next.'
