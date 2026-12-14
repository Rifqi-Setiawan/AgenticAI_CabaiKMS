#!/bin/bash
# Lanjutan revisi v29 setelah gangguan Gater 14 Des 2026 (~09.45 WIB: CAPACITY/RATE_LIMIT pada semua model).
# Menggantikan sisa jalankan_vps.sh dan cabai-revisi-v29.panel.sh. Urutan prioritas: MagnetoLLM B01 u3 -> panel LLM ->
# MagnetoLLM P01 u2, u3 -> panel lagi (melanjutkan butir yang galat). Pemanggilan LLM menunggu gateway pulih.
set -u
K=/srv/hermes-control/eval/banding-revisi-v29
W=/srv/hermes-control/eval/cabai-revisi-v29
V=/srv/hermes-control/services/agentic-ai-cabai-kms/.venv-banding/bin/python
M=$K/ext/magneto-matcher
R=$K/RIWAYAT.txt
log() { echo "$(date '+%F %T') $*" >> $R; }
set -a; . /srv/apps/gater/.env; set +a
mag() {
  local ds=$1 tag=$2 lc; lc=$(echo $ds | tr A-Z a-z)
  cd $K
  HF_HUB_OFFLINE=1 PYTHONIOENCODING=utf-8 NINEROUTER_BASE_URL="$GATER_BASE_URL" NINEROUTER_API_KEY="$GATER_API_KEY" \
    NINEROUTER_TEXT_MODEL=gemini-3.8-flash NINEROUTER_REASONING_EFFORT=medium \
    $V jalankan_llm_ulang.py --magneto $M --skrip /tmp/banding_p01 --data data --dataset $ds --tag $tag --out magneto_llm \
    > magneto_llm_${ds}_${tag}.log 2>&1
  local rc=$? ok=tidak
  [ -f magneto_llm/per_butir_magneto_llm_${lc}_${tag}.csv ] && ok=ya
  log "$ds $tag EXIT $rc hasil=$ok (lanjutan)"
}
panel() {
  log "panel mulai ($1)"
  cd $W
  sudo -u hermes env -i HOME=/srv/apps/hermes PATH=/usr/bin:/bin LANG=C.UTF-8 PYTHONPATH=. PYTHONIOENCODING=utf-8 \
    PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 PANEL_BASE_URL="$GATER_BASE_URL" \
    /srv/hermes-control/services/agentic-ai-cabai-kms/.venv-kms/bin/python -B data_evaluasi/skrip/revisi_panel_llm.py \
    --out data_evaluasi/hasil_eksperimen/revisi_reviewer_2026-12-14/panel_llm --models claude-haiku-5.5,gpt-4o \
    <<< "$GATER_API_KEY" >> /srv/hermes-control/eval/revisi_v29_panel.log 2>&1
  log "panel selesai ($1) EXIT $?"
}
log "lanjutan mulai (gangguan Gater); log gagal disimpan *_gagal_gater.log"
mag B01 u3
panel "putaran 1"
mag P01 u2
mag P01 u3
panel "putaran 2, melengkapi galat"
log "SEMUA SELESAI"
