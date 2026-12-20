# Backup and recovery

The SQLite database /data/templates.sqlite3 contains the model registry and template library. The backup CLI copies the complete database, including other tables in that file, but does not copy other files in /data, environment secrets, or deployment configuration.

## Online backup

Use a unique filename:

    docker compose exec -T studio python -m renderer.backup backup /data/templates.sqlite3 /data/studio-backup.sqlite3
    docker compose exec -T studio python -m renderer.backup verify /data/studio-backup.sqlite3
    docker compose cp studio:/data/studio-backup.sqlite3 ./studio-backup.sqlite3

Keep copies outside the host and protect them as private business data. Back up other /data files separately; stop writers for a consistent full-volume snapshot.

## Offline recovery rehearsal

Stop the studio and any other writers before restoring. Copy the verified backup into the data volume using an administrative container or volume tooling. Run the following inside an administrative container with the same image and volume, not the running studio:

    python -m renderer.backup restore /data/studio-backup.sqlite3 /data/restored.sqlite3 --offline
    python -m renderer.backup verify /data/restored.sqlite3

The CLI never overwrites existing databases. The offline flag is an operator acknowledgement, not a process lock. Preserve the old database and any SQLite sidecars together before replacing it. Do not mix sidecars from different databases. After replacement, start the studio and verify model and template listings and a sample render. Keep the old database until validation succeeds.

Character ZIP packages are interchange files, not full backups.
