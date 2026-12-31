#!/bin/sh
# Checks the running containers from the inside: sh deploy/check.sh
# Each line says what has to be true. Only the expected answer counts, so a check that can't run is WRONG too.
# The script ends with 1 if something is.
export MSYS_NO_PATHCONV=1 # Git Bash on Windows would change /backup.sh into a path of its own
bad=0
expect() { # what, expected answer, answer
  if [ "$3" = "$2" ]; then echo "ok      $1"; else echo "WRONG   $1: ${3:-no answer}"; bad=1; fi
}
inside() { # container, command
  name=$1; shift
  docker compose exec -T "$name" "$@" 2> /dev/null | tr -d '\r'
}
reach() { # container, host, port
  inside "$1" python -c "
import socket
try: socket.create_connection(('$2', $3), 3); print('open')
except OSError: print('closed')"
}

# These connections are needed. They also show that the checks below would notice an open one
expect "the API reaches the database" open "$(reach api db 5432)"
expect "the offline worker reaches the database" open "$(reach offline db 5432)"
expect "the online worker reaches GitHub" open "$(reach online github.com 443)"

expect "the offline worker has no internet" closed "$(reach offline 1.1.1.1 443)"
expect "the offline worker can't reach the API" closed "$(reach offline api 8000)"
expect "the offline worker can't reach the website" closed "$(reach offline web 3000)"
expect "the API has no internet" closed "$(reach api 1.1.1.1 443)"
expect "the API can't reach the website" closed "$(reach api web 3000)"
expect "the online worker can't reach the API" closed "$(reach online api 8000)"
for place in "api 8000" "db 5432" "1.1.1.1 443"; do
  set -- $place
  expect "the website can't reach $1" closed "$(inside web node -e "
    const s = require('net').connect({ port: $2, host: '$1', timeout: 3000 });
    const say = (text) => { console.log(text); process.exit(); };
    s.on('connect', () => say('open')).on('error', () => say('closed')).on('timeout', () => say('closed'));")"
done

for name in caddy web api online offline db backup; do
  expect "$name can only write to /tmp" "/tmp" \
    "$(inside "$name" sh -c 'for place in /tmp /etc /usr /; do touch $place/x 2> /dev/null && rm $place/x && echo $place; done')"
done
for name in web api online offline db backup; do
  case "$(inside "$name" id -u)" in
    [1-9]*) echo "ok      $name doesn't run as root" ;;
    *) echo "WRONG   $name runs as root, or gives no answer"; bad=1 ;;
  esac
  expect "$name has no special rights" 0000000000000000 "$(inside "$name" sh -c 'while read -r key value; do [ "$key" = CapEff: ] && echo $value; done < /proc/self/status')"
done
expect "caddy may only open the ports 80 and 443" 0000000000000400 "$(inside caddy sh -c "sed -n 's/^CapEff:[^0-9a-f]*//p' /proc/self/status")"

expect "the offline worker only has its own login" "database_url" "$(inside offline ls /secrets)"
expect "the API has no key that opens AI keys" "database_url seal_public" "$(inside api ls /secrets | grep -v '^included_service$' | tr '\n' ' ' | sed 's/ $//')"
expect "the API only knows the name of the AI for everybody" "end" "$(inside api sh -c 'cat /secrets/included_service 2> /dev/null; printf "\nend\n"' | grep -vxE 'groq|gemini|openrouter|' | tr -d '\n')"

if inside backup sh /backup.sh now; then echo "ok      a backup can be made"; else echo "WRONG   the backup fails"; bad=1; fi
docker compose exec -T api python -m codetrace_server status || bad=1
exit $bad
