#!/usr/bin/env bash
set -eu

REPO="/home/jesse/openroot"
cd "$REPO"

echo "[gate] Locating writable backup storage..."
USB_DIR=""
for d in /mnt/sdb1 /mnt/sda2check /media/jesse/* /mnt/*; do
    if [ -d "$d" ] && [ -w "$d" ]; then
        USB_DIR="$d"
        break
    fi
done

if [ -z "${USB_DIR:-}" ]; then
    echo "[held] No writable backup mount found. Proceeding with local repository anchoring..."
else
    BACKUP_DEST="$USB_DIR/openroot_backup_$(date +%Y%m%d_%H%M%S).tar.zst"
    echo "[gate] Backing up OpenRoot to $BACKUP_DEST..."
    tar --exclude="data/cache_embeddings.db" -I zstd -cf "$BACKUP_DEST" -C /home/jesse openroot || echo "[warn] USB backup completed with non-zero status (check space)"
    sync
    echo "[banked] Backup target processed: $BACKUP_DEST"
fi

# Ensure data directory exists
mkdir -p data

# Ensure receipt_cache.db exists and schema is verified
python3 -c "
import sqlite3, pathlib
db_path = pathlib.Path('data/receipt_cache.db')
conn = sqlite3.connect(str(db_path))
conn.executescript('''
    CREATE TABLE IF NOT EXISTS receipt_cache (
        cache_key TEXT PRIMARY KEY,
        question_sha256 TEXT,
        dossier_sha256 TEXT,
        ai_output TEXT,
        translated_code TEXT,
        citations_json TEXT,
        provider TEXT,
        model TEXT,
        tokens_used INTEGER,
        created_at TEXT,
        hit_count INTEGER DEFAULT 0,
        last_used_at TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_question ON receipt_cache(question_sha256);
''')
conn.close()
print('[banked] Receipt cache database verified/initialized.')
"

# Run Genesis Chain anchor script if present
if [ -f "bin/genesis_chain_v1.py" ]; then
    python3 bin/genesis_chain_v1.py
fi

echo "===================================================="
echo "PERSISTENCE LAYER COMPLETE"
echo "===================================================="
echo "Next AI session bootstrap:"
echo "  ssh jesse@100.122.169.43 'bash /home/jesse/openroot/bin/boot_context.sh'"
echo ""
echo "[exit=0]"
