#!/bin/bash
# Jalankan perintah CABAI-KMS dari PC lewat gateway Octa (D28). API key dibaca dari eval_octa.env (diisi pengguna).
# Pemakaian: bash jalankan_sistem_octa.sh <perintah python ...>   (dijalankan di folder salinan repo)
L=$(cd "$(dirname "$0")" && pwd)
set -a; . "$L/eval_octa.env"
NINEROUTER_BASE_URL=https://octa.telkomsel.com/v1
NINEROUTER_API_KEY=$CABAI_KMS_EVAL_VISION_API_KEY
NINEROUTER_TEXT_MODEL=gemini-3.8-flash
NINEROUTER_VISION_MODEL=gemini-3.8-flash
CABAI_KMS_TEXT_PROVIDER=9router
CABAI_KMS_VISION_PROVIDER=9router
NINEROUTER_TIMEOUT_SECONDS=120
PYTHONPATH=.
PYTHONIOENCODING=utf-8
set +a
unset CABAI_KMS_EVAL_VISION_BASE_URL CABAI_KMS_EVAL_VISION_API_KEY CABAI_KMS_EVAL_VISION_MODEL
exec "$@"
