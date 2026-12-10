#!/usr/bin/env bash
cd /tmp/banding_p01
V=/srv/hermes-control/services/agentic-ai-cabai-kms/.venv-banding/bin/python
( $V jalankan_p01.py /tmp/banding_p01 valentine --data data --out valentine > valentine.log 2>&1; echo "EXIT $?" >> valentine.log ) &
( $V jalankan_p01.py /tmp/banding_p01 magneto --magneto /tmp/banding_skema/ext/magneto-matcher --data data --out magneto --varian "MagnetoZS (mpnet)" "MagnetoZS (bge-m3)" > magneto.log 2>&1; echo "EXIT $?" >> magneto.log ) &
wait
