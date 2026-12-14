#!/bin/bash
# Pembanding ulang revisi v29 (14 Des 2026) di VPS. Folder kerja: /srv/hermes-control/eval/banding-revisi-v29.
#  1. ekspor B01 ke sumber.json (dari data run P01 16 Nov);
#  2. Valentine + MagnetoZS pada B01 (deterministik, sekali);
#  3. MagnetoLLM bge-m3: P01 ulangan u2,u3 dan B01 u1,u2,u3 (LLM sama dengan sistem: gemini-3.8-flash, reasoning medium).
# Key gateway lewat file env root; tidak dicetak. Gater hanya menerima 1 request bersamaan per key, jadi langkah 3
# menunggu run sistem (cabai-revisi-v29.penggerak.sh) selesai dan dijalankan berurutan.
set -u
K=/srv/hermes-control/eval/banding-revisi-v29
V=/srv/hermes-control/services/agentic-ai-cabai-kms/.venv-banding/bin/python
M=/tmp/banding_skema/ext/magneto-matcher
R=/srv/hermes-control/eval/cabai-revisi-v29
cd $K
export HF_HUB_OFFLINE=1 PYTHONIOENCODING=utf-8
$V ekspor_b01.py $R /tmp/banding_p01/data/sumber.json data > ekspor.log 2>&1 || { echo "ekspor gagal"; exit 1; }
( $V jalankan_klasik.py /tmp/banding_p01 valentine --data data --out valentine_b01 > valentine_b01.log 2>&1; echo "EXIT $?" >> valentine_b01.log ) &
( $V jalankan_klasik.py /tmp/banding_p01 magneto --magneto $M --data data --out magneto_zs_b01 --varian "MagnetoZS (mpnet)" "MagnetoZS (bge-m3)" > magneto_zs_b01.log 2>&1; echo "EXIT $?" >> magneto_zs_b01.log ) &
until grep -q SELESAI /srv/hermes-control/eval/revisi_v29_penggerak.log; do sleep 60; done
echo "$(date '+%F %T') run sistem selesai, MagnetoLLM mulai" >> RIWAYAT.txt
set -a; . /srv/apps/gater/.env; set +a
export NINEROUTER_BASE_URL="$GATER_BASE_URL" NINEROUTER_API_KEY="$GATER_API_KEY" NINEROUTER_TEXT_MODEL=gemini-3.8-flash NINEROUTER_REASONING_EFFORT=medium
$V - > probe.log 2>&1 <<'PY'
import os, litellm
r = litellm.completion(model="openai/gemini-3.8-flash", api_base=os.environ["NINEROUTER_BASE_URL"],
    api_key=os.environ["NINEROUTER_API_KEY"], messages=[{"role": "user", "content": "Reply with OK"}],
    max_tokens=50, timeout=60, reasoning_effort="medium")
print("PROBE OK", repr(r.choices[0].message.content), r.usage)
PY
grep -q "PROBE OK" probe.log || { echo "$(date '+%F %T') probe reasoning_effort gagal, lihat probe.log; berhenti" >> RIWAYAT.txt; exit 1; }
for job in B01:u1 B01:u2 B01:u3 P01:u2 P01:u3; do
  ds=${job%%:*}; tag=${job##*:}
  $V jalankan_llm_ulang.py --magneto $M --skrip /tmp/banding_p01 --data data --dataset $ds --tag $tag --out magneto_llm > magneto_llm_${ds}_${tag}.log 2>&1
  echo "$(date '+%F %T') $ds $tag EXIT $?" >> RIWAYAT.txt
done
wait
echo SELESAI >> RIWAYAT.txt
