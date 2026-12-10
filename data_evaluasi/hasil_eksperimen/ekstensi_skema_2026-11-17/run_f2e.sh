#!/bin/bash
# F2 ulang (17 Nov 2026), percobaan kedua. Percobaan pertama (run_f2d.sh, urutan_D) gagal: working tree repo memuat
# perubahan D28 belum di-commit yang mewajibkan model gemini-3.8-flash, sedangkan .env menunjuk ag/gemini-3.8-flash-medium.
# Di sini dipakai kode commit c0c866a yang diekspor ke kode_c0c866a (model ag/gemini-3.8-flash-medium, sama dengan paper).
# SATU sekuens dari database kosong: R02, N07, N08 (asli lalu varian D4), N09, P01.
# Semua tulisan ke database terpisah cabai_kms_eval lewat API di port 18095; DB produksi tidak disentuh.
set -u
REPO=/srv/hermes-control/services/agentic-ai-cabai-kms
E=/srv/hermes-control/eval/cabai-ui-experiment
X=$E/kode_c0c866a
P=/srv/apps/hermes/opt/postgresql/usr/lib/postgresql/16/bin
PY=$REPO/.venv-kms/bin/python
PORT=18095
OUT=$E/hasil_dinamis/urutan_E_2026-11-17
mkdir -p $OUT
cd $X
prod_count() { $P/psql -h /tmp -p 5432 -d cabai_kms -tAc "SELECT status||':'||count(*) FROM kms.schema_rows_ext GROUP BY status ORDER BY 1" | tr '\n' ' '; }
stop_api() { PID=$(ps -eo pid,args | grep "[u]vicorn src.kms_api.app:create_app --factory --host 127.0.0.1 --port $PORT" | awk '{print $1}'); [ -n "$PID" ] && kill $PID; sleep 3; }
echo "=== mulai: $(date)  kode: c0c866a (ekspor)"
echo "produksi schema_rows_ext SEBELUM: $(prod_count)"
stop_api
$P/psql -h /tmp -p 5432 -d postgres -tAc "DROP DATABASE IF EXISTS cabai_kms_eval" >/dev/null
$P/psql -h /tmp -p 5432 -d postgres -tAc "CREATE DATABASE cabai_kms_eval" >/dev/null
env PYTHONPATH=$X $PY -B -c "
from src.storage.migrate import migrate
print('migrasi:', migrate('postgresql+psycopg://hermes@/cabai_kms_eval?host=/tmp&port=5432'))"
$P/psql -h /tmp -p 5432 -d cabai_kms_eval -q -f deploy/grants.sql >/dev/null 2>&1
$P/psql -h /tmp -p 5432 -d cabai_kms_eval -q -f schema_0007_schema_rows_ext.sql >/dev/null 2>&1
EVAL_DB=$(set -a; . $REPO/.env.kms.d/runtime.env; echo "$DATABASE_URL" | sed 's#/cabai_kms$#/cabai_kms_eval#')
case "$EVAL_DB" in *cabai_kms_eval*) ;; *) echo "GAGAL: DATABASE_URL eval tidak terbentuk"; exit 1;; esac
(set -a; . $REPO/.env; . $REPO/.env.kms.d/runtime.env; set +a; export DATABASE_URL="$EVAL_DB"; \
  nohup $REPO/.venv-kms/bin/uvicorn src.kms_api.app:create_app --factory --host 127.0.0.1 --port $PORT --workers 1 --no-access-log > $E/api_eval.log 2>&1 &)
for i in $(seq 1 30); do curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:$PORT/livez | grep -q 200 && break; sleep 2; done
echo "api eval siap"
(set -a; . $REPO/.env; set +a; export KMS_DYNAMIC_SCHEMA=true KMS_API_BASE_URL=http://127.0.0.1:$PORT DATABASE_URL="$EVAL_DB"; \
  $PY -B data_evaluasi/skrip/harness_vps.py --inputs $E/inputs_d22 --out $OUT --reps 1 --only A \
  --ids R02,N07,N08,N09,P01 --ordered 2>&1 | grep -E "rep 1 (ok|gagal)|Traceback|Error")
(set -a; . $REPO/.env; set +a; curl -s -H "Authorization: Bearer $KMS_API_TOKEN" http://127.0.0.1:$PORT/attributes/schema-rows/all) > $OUT/rows_final.json
echo "baris akhir: $(python3 -c "import json;print(len(json.load(open('$OUT/rows_final.json'))['rows']))")"
stop_api
echo "produksi schema_rows_ext SESUDAH: $(prod_count)"
echo "=== SELESAI: $(date)"
