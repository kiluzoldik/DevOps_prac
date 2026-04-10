Запуск скрипта db:

```
export PGPASSWORD='your_db_password'
python3 backup_db.py \
  --db-name db_notes \
  --db-user note_user \
  --db-host 127.0.0.1 \
  --db-port 5432 \
  --output-dir /var/backups/myapp/postgres \
  --prefix notes
```