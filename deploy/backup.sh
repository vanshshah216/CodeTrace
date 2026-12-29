#!/bin/sh
# Runs in its container. Every day one copy of the database, and copies older than 14 days are deleted.
#   docker compose exec backup sh /backup.sh now               makes one at once
#   docker compose exec backup sh /backup.sh list
#   docker compose exec backup sh /backup.sh restore FILE      puts it back. Stop api, online and offline first
set -eu
folder=/var/lib/postgresql/data
PGPASSWORD=$(cat "$PASSWORD_FILE")
export PGPASSWORD

make() {
  file="$folder/$(date -u +%Y-%m-%d-%H%M%S).dump"
  # Uploads only wait there for minutes, and limits are only counted for two days
  pg_dump --format=custom --exclude-table-data=uploads --exclude-table-data=rates --file="$file.part"
  mv "$file.part" "$file"
  find "$folder" -name '*.dump*' -mtime +14 -delete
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
    while true; do
      make || echo "The backup failed" >&2
      sleep 86400 &
      wait $!
    done
    ;;
esac
