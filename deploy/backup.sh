#!/bin/sh
# Runs in its container. Every day one copy of the database, and copies older than 14 days are deleted.
#   docker compose exec backup sh /backup.sh now               makes one at once
#   docker compose exec backup sh /backup.sh list
#   docker compose exec backup sh /backup.sh restore FILE      puts it back. Stop api, online and offline first
set -eu
folder=/var/lib/postgresql/data
PGPASSWORD=$(cat "$PASSWORD_FILE")
export PGPASSWORD

# `set -e` doesn't count inside a function that is called with `||`. So each step says itself what happens when it fails.
make() {
  file="$folder/$(date -u +%Y-%m-%d-%H%M%S).dump"
  # Uploads only wait there for minutes, and limits are only counted for two days
  pg_dump --format=custom --exclude-table-data=uploads --exclude-table-data=rates --file="$file.part" || { rm -f "$file.part"; return 1; }
  # A copy that can't be read is none. This reads its table of contents.
  pg_restore --list "$file.part" | grep -q "TABLE DATA public users" || { rm -f "$file.part"; echo "The copy can't be read" >&2; return 1; }
  mv "$file.part" "$file" || return 1
  find "$folder" -name '*.dump*' -mtime +14 -delete # only after a good copy, so that the last good one never disappears
  echo "Saved $file, $(du -h "$file" | cut -f1)"
}

case "${1:-}" in
  now) make ;;
  list) ls -lh "$folder" ;;
  restore)
    file="$folder/$(basename "${2:-nothing}")"
    [ -s "$file" ] || { echo "There is no such copy. These exist:" >&2; ls "$folder" >&2; exit 1; }
    pg_restore --clean --if-exists --single-transaction --dbname=codetrace "$file"
    echo "Restored $file"
    ;;
  *)
    # It looks every five minutes whether the newest copy is older than a day. So a database that is still starting, or a computer that
    # was asleep, only delays a copy.
    while true; do
      if [ -z "$(find "$folder" -name '*.dump' -size +0 -mmin -1435)" ]; then make || echo "The backup failed. Next try in five minutes" >&2; fi
      sleep 300 &
      wait $!
    done
    ;;
esac
