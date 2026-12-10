#!/usr/bin/env bash
# MagnetoLLM pada P01 lewat gateway Octa Telkomsel (gemini-3.8-flash), dijalankan dari PC lokal seperti run D27
# (magneto_llm_octa 14-15 Nov). Data dan skrip sama dengan run Valentine/MagnetoZS di folder ini; ambang dari dev S01-S03.
# Pemakaian (Git Bash, dari folder ini):  bash run_magneto_llm_octa.sh [probe]
set -euo pipefail
cd "$(dirname "$0")"
PROJECT="$(cd ../../.. && pwd)"
PY="C:/Users/Rifqi/AppData/Local/Temp/cvm/Scripts/python.exe"        # venv banding lokal (D27)
MAGNETO="C:/Users/Rifqi/AppData/Local/Temp/cbm/magneto-matcher"      # magneto-matcher 6620623
set -a; . "$PROJECT/.env.octa"; set +a
export HF_HUB_OFFLINE=1 PYTHONIOENCODING=utf-8 HF_HUB_DISABLE_SYMLINKS_WARNING=1

if [[ "${1:-}" == "probe" ]]; then
  "$PY" - <<'EOF'
import os, time, litellm
t = time.time()
try:
    r = litellm.completion(model="openai/" + os.environ["NINEROUTER_TEXT_MODEL"], api_base=os.environ["NINEROUTER_BASE_URL"],
                           api_key=os.environ["NINEROUTER_API_KEY"], messages=[{"role": "user", "content": "Reply with OK"}],
                           max_tokens=5, timeout=60)
    print("PROBE OK", repr(r.choices[0].message.content), r.model, f"{time.time() - t:.1f}s")
except Exception as e:
    print("PROBE FAIL", type(e).__name__, str(e)[:300])
EOF
  exit 0
fi

{
  echo "magneto-matcher $(git -C "$MAGNETO" rev-parse --short HEAD 2>/dev/null || echo 6620623)"
  echo "LLM: $NINEROUTER_TEXT_MODEL lewat gateway Octa Telkomsel ($NINEROUTER_BASE_URL), dijalankan dari PC $(date '+%Y-%m-%d %H:%M')"
  "$PY" -c "import torch, sentence_transformers, transformers, litellm, importlib.metadata as m; print('torch=='+torch.__version__, 'sentence-transformers=='+sentence_transformers.__version__, 'transformers=='+transformers.__version__, 'litellm=='+m.version('litellm'), 'valentine=='+m.version('valentine'))"
} > magneto_llm_octa/versi.txt
# Hanya bge-m3 pada P01, ambang dev dari D27 (run lengkap dev+P01 dua varian dihentikan 16 Nov karena terlalu lama).
"$PY" jalankan_p01_llm_ambang_tetap.py --magneto "$MAGNETO" --data data --out magneto_llm_octa 2>&1 \
  | tee magneto_llm_octa/run_bge_p01.log
