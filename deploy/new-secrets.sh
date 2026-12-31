#!/bin/sh
# After a theft: new passwords and keys for all parts, everybody is logged out, and saved AI keys are deleted because nobody could open
# them any more. Projects and answers stay.   sh deploy/new-secrets.sh
set -eu
export MSYS_NO_PATHCONV=1 # Git Bash on Windows would change /backup.sh into a path of its own
docker compose exec -T backup sh /backup.sh now
docker compose down
docker volume rm "$(docker compose config --format json | sed -n 's/^  "name": "\(.*\)",$/\1/p')_secrets"
docker compose up -d --wait db # `keys` runs before it and makes the new ones
# Inside its own container, the owner of the database needs no password
docker compose exec -T db sh -c 'psql -q -v ON_ERROR_STOP=1 -U postgres -d codetrace -v new="$(cat /secrets/password)"' <<'SQL'
alter user postgres password :'new';
delete from ai_keys;
delete from logins;
SQL
docker compose up -d --wait
echo "Done. The AI key for everybody is gone too: docker compose run --rm keys ai-key /secrets"
echo "Tell the people to delete their old AI key at the service and to enter a new one."
