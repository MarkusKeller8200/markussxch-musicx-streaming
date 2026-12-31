#!/bin/sh
set -eu
cd "$(dirname "$0")"
[ "$(uname -m)" = x86_64 ] || { echo "Linux x86-64 erforderlich"; exit 1; }
sha256sum -c SHA256SUMS
sh ds918.sh init
docker image load -i images.tar
if [ ! -s emergency/backup.mp3 ] || [ -z "$(find music -type f -iname '*.mp3' -print -quit)" ]; then
    echo "Eigene MP3s in music/ und Ersatzaufnahme in emergency/backup.mp3 ablegen."
    echo "Dann sudo sh ds918.sh start && sudo sh ds918.sh import ausführen."
    exit 0
fi
sh ds918.sh start
sh ds918.sh import
sh ds918.sh status
