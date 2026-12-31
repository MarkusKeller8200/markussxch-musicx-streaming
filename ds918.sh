#!/bin/sh
# Run from the extracted repository. No host Python or private registry required.
set -eu
cd "$(dirname "$0")"
umask 077
project=${MXT_DS_PROJECT:-musicx918}
case "$project" in musicx918|mxtci[0-9a-f]*) ;; *) echo "Invalid project" >&2; exit 1;; esac
envfile=.env.standalone
fail() { echo "$*" >&2; exit 1; }
init() {
    [ ! -L "$envfile" ] || fail "Symlink nicht erlaubt"
    if [ -f "$envfile" ]; then
        [ -s "$envfile" ] || fail "Leere Konfiguration"
        echo "Bestehende Konfiguration bleibt erhalten."
        return
    fi
    (umask 022; mkdir -p music emergency)
    tmp=$(mktemp ./.env.setup-XXXXXX)
    trap 'rm -f "$tmp"' 0
    for name in MXT_SENDER MXT_ADMIN MXT_WORKER MUSICX_SOURCE; do
        key=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
        [ "${#key}" = 48 ] || fail "Schlüsselerzeugung fehlgeschlagen"
        printf '%s=%s\n' "$name" "$key" >> "$tmp"
    done
    printf '%s\n' MXT_STATION=local MXT_MUSIC=./music MXT_BITRATE=192 MXT_AUTODJ=smart MXT_CLIENTS=12 >> "$tmp"
    ln "$tmp" "$envfile" || fail "Konfiguration bereits vorhanden"
    echo "Konfiguration erstellt. Eigene MP3s in music/ und Ersatzaufnahme in emergency/backup.mp3 ablegen."
}
if [ "${1:-}" = init ]; then init; exit 0; fi
unset MXT_ADMIN MXT_SENDER MXT_WORKER MUSICX_SOURCE MXT_MUSIC MXT_STATION MXT_CLIENTS MXT_BITRATE MXT_AUTODJ
[ "$(uname -m)" = x86_64 ] || fail "Linux x86-64 erforderlich"
[ -s "$envfile" ] && [ ! -L "$envfile" ] || fail "Zuerst sh ds918.sh init ausführen"
if docker compose version >/dev/null 2>&1; then
    engine() { docker compose "$@"; }
elif docker-compose version >/dev/null 2>&1; then
    engine() { docker-compose "$@"; }
else
    fail "Container Manager und Compose v2 prüfen"
fi
radio() { engine -p "$project" --env-file "$envfile" -f compose.standalone.yaml "$@"; }
check() {
    radio config -q
    radio run --rm --no-deps -T import python3 -c "from publish_plan import rotation_mode; rotation_mode()"
    radio run --rm --no-deps -T sender python3 -c "from station_node import output_rate; output_rate()"
    [ -s emergency/backup.mp3 ] && [ ! -L emergency/backup.mp3 ] || fail "Ersatzaufnahme fehlt"
    radio run --rm --no-deps -T import python3 setup_station.py --check-import
    radio run --rm --no-deps -T sender ffmpeg -nostdin -v error -xerror -i /emergency/backup.mp3 -map 0:a:0 -t 3 -f null -
}
case "${1:-}" in
    build) radio config -q; COMPOSE_PARALLEL_LIMIT=1; export COMPOSE_PARALLEL_LIMIT; radio --profile tools build ;;
    check) check ;;
    start) check; radio up -d --no-build; radio ps ;;
    import) check; radio run --rm --no-deps -T import ;;
    status) radio ps ;;
    logs) radio logs --tail 40 sender liquidsoap icecast ;;
    stop) radio stop ;;
    *) fail "sh ds918.sh init|build|check|start|import|status|logs|stop" ;;
esac
