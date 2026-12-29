#!/bin/sh
# Checks the running containers from the inside: sh deploy/check.sh
# Each line says what must not be possible. The script ends with 1 if something is.
bad=0
ok() { echo "ok      $1"; }
no() { echo "WRONG   $1"; bad=1; }

closed() { # name, container, host, port
  if docker compose exec -T "$2" python -c "import socket; socket.create_connection(('$3', $4), 3)" 2> /dev/null; then no "$1"; else ok "$1"; fi
}
closed "the offline worker has no internet" offline 1.1.1.1 443
closed "the offline worker can't reach the API" offline api 8000
closed "the offline worker can't reach the website" offline web 3000
closed "the API has no internet" api 1.1.1.1 443
closed "the online worker can't reach the API" online api 8000
closed "the API can't reach the website" api web 3000
if docker compose exec -T web node -e "require('net').connect(8000, 'api').on('connect', () => process.exit(0)).on('error', () => process.exit(1))" 2> /dev/null
then no "the website can't reach the API"; else ok "the website can't reach the API"; fi

for name in caddy web api online offline db backup; do
  if docker compose exec -T "$name" sh -c 'touch /etc/x /usr/x' 2> /dev/null; then no "$name can write to its disk"; else ok "$name can't write to its disk"; fi
done
for name in web api online offline db backup; do
  if [ "$(docker compose exec -T "$name" id -u | tr -d '\r')" = 0 ]; then no "$name runs as root"; else ok "$name doesn't run as root"; fi
done
for name in api online offline; do
  if [ -z "$(docker compose exec -T "$name" sh -c 'grep CapEff /proc/self/status | grep -v 0000000000000000')" ]; then ok "$name has no special rights"; else no "$name has special rights"; fi
done
files=$(docker compose exec -T offline sh -c 'ls /secrets' | tr -d '\r' | tr '\n' ' ')
[ "$files" = "database_url " ] && ok "the offline worker only has its own login" || no "the offline worker sees: $files"
docker compose exec -T api sh -c 'ls /secrets' | grep -q private && no "the API can open AI keys" || ok "the API can't open AI keys"

docker compose exec -T backup sh /backup.sh now && ok "a backup can be made" || no "the backup fails"
docker compose exec -T api python -m codetrace_server status || bad=1
exit $bad
