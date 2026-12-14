"""Kebijakan AUTO_LINK foto alternatif pada jawaban visual yang sudah ada (revisi reviewer v29, R1.4). Tanpa LLM.

Sumber: run visi dua tahap D24 (`hasil_eksperimen/foto_two_stage_2026-11-12/`, ulangan 1 = `hasil/`, 2 = `ulangan2/hasil/`,
3 = `ulangan3/hasil/`). Jawaban visual (status, varietas, visual_confidence) dan petunjuk nama berkas (filename_hint)
dipakai apa adanya; hanya aturan penautan yang diganti.

Kebijakan:
  produksi(τ)  : KNOWN dan vconf >= τ (τ produksi 0,85), atau KNOWN dan vconf >= 0,60 bila nama berkas menyebut varietas
                 yang sama; tidak boleh ada nama berkas yang menyebut varietas terdaftar lain.
  dua_sinyal   : KNOWN, vconf >= 0,60, DAN nama berkas menyebut varietas terdaftar yang sama. Tanpa kesepakatan dua sinyal
                 independen, foto masuk review.
  review_saja  : tidak ada AUTO_LINK (semua ke review).
Tautan benar = gold KNOWN dan varietas tertaut = varietas gold.

Pemeriksaan: produksi(0,85) harus mereproduksi AUTO_LINK yang tercatat (dilaporkan sebagai persentase kecocokan).

Jalankan dari folder data_evaluasi:
  python -I skrip/revisi_kebijakan_foto.py --out hasil_eksperimen/revisi_reviewer_2026-12-14/kebijakan_foto
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path("hasil_eksperimen/foto_two_stage_2026-11-12")
ULANGAN = {1: ROOT / "hasil", 2: ROOT / "ulangan2" / "hasil", 3: ROOT / "ulangan3" / "hasil"}
SET_BERPASANGAN = {"pvt40_netral": "NETRAL", "pvt40_benar": "BENAR", "pvt40_salah_terdaftar": "SALAH_TERDAFTAR"}
SET_LAIN = {"pvt_tertutup": "pvt40_tertutup", "pvt_terlihat": "pvt40_terlihat", "commons": "commons35", "indonesia": None}
GOLD_BERPASANGAN = Path("gold/nama_file_berpasangan/gold_nama_file_berpasangan.csv")
RINCIAN = ROOT / "skor" / "foto" / "rincian_foto.csv"
TAUS = (0.85, 0.90, 0.95)


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def gold():
    g = {}
    for r in read(GOLD_BERPASANGAN):
        if r.get("dinilai", "Y") == "Y":
            g[(r["folder"], r["filename"])] = (r["label_kind"], r["true_variety"])
    for r in read(RINCIAN):
        if r["set"] in set(SET_LAIN.values()) | {"S01", "S02", "S03"}:
            g[(r["set"], r["foto"])] = (r["gold"], r["varietas_gold"])
    return g


def keputusan(r, kebijakan, tau=0.85):
    st, var, vc = r["status"], r["matched_variety"], fnum(r["visual_confidence"] or r["confidence"])
    hint = r["filename_hint"]
    if st != "KNOWN" or not var:
        return None
    sama = bool(hint) and norm(hint) == norm(var)
    lain = bool(hint) and not sama
    if kebijakan == "review_saja":
        return None
    if kebijakan == "dua_sinyal":
        return var if sama and vc >= 0.60 else None
    if lain:
        return None
    return var if vc >= tau or (sama and vc >= 0.60) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    g = gold()
    kebijakan = [(f"produksi τ={t}", "produksi", t) for t in TAUS] + [("dua sinyal", "dua_sinyal", 0.0),
                                                                   ("review saja", "review_saja", 0.0)]
    hasil = {"cek_reproduksi": {}, "per_set": {}}
    cocok = total_cek = 0
    agg = {}
    for rep, base in ULANGAN.items():
        for folder in list(SET_BERPASANGAN) + list(SET_LAIN):
            for f in sorted(x for x in (base / folder).glob("hasil_*.csv") if "_percobaan" not in x.stem):  # percobaan gagal tidak dipakai
                gkey = SET_LAIN.get(folder, folder) or f.stem[len("hasil_"):]  # indonesia: S01/S02/S03
                for r in read(f):
                    if r.get("status") not in ("KNOWN", "OTHER", "UNCERTAIN"):
                        continue
                    gg = g.get((gkey, r["filename"])) or g.get((gkey, Path(r["filename"]).stem))
                    if gg is None:
                        continue
                    kind, true_var = gg
                    rec = keputusan(r, "produksi", 0.85)
                    total_cek += 1
                    cocok += (rec is not None) == (r["fusion_action"] == "AUTO_LINK")
                    for nama, kb, t in kebijakan:
                        v = keputusan(r, kb, t)
                        k = (folder, nama)
                        d = agg.setdefault(k, {"foto": 0, "tautan": 0, "benar": 0, "salah": 0, "known": 0})
                        d["foto"] += 1
                        d["known"] += kind == "KNOWN"
                        if v is not None:
                            d["tautan"] += 1
                            ok = kind == "KNOWN" and norm(v) == norm(true_var)
                            d["benar" if ok else "salah"] += 1
    hasil["cek_reproduksi"] = {"cocok": cocok, "total": total_cek}
    md = ["# Kebijakan AUTO_LINK foto alternatif (tanpa LLM, 3 ulangan D24 dijumlahkan)", "",
          f"Cek: aturan produksi τ=0,85 mereproduksi keputusan AUTO_LINK tercatat pada {cocok}/{total_cek} keputusan foto.", "",
          "| Set foto (3 ulangan) | Kebijakan | Tautan otomatis | Benar | Salah | Recall KNOWN |", "|---|---|---|---|---|---|"]
    tot = {}
    for (folder, nama), d in agg.items():
        hasil["per_set"].setdefault(folder, {})[nama] = d
        md.append(f"| {folder} | {nama} | {d['tautan']} | {d['benar']} | {d['salah']} | "
                  f"{d['benar'] / d['known']:.3f} |" if d["known"] else f"| {folder} | {nama} | {d['tautan']} | {d['benar']} | {d['salah']} | - |")
        if folder in SET_BERPASANGAN:
            t = tot.setdefault(nama, {"tautan": 0, "benar": 0, "salah": 0, "known": 0, "foto": 0})
            for k in t:
                t[k] += d[k]
    md += ["", "Catatan: pvt_tertutup = 40 foto kartu tertutup dengan nama netral (baris 'PVT, card masked' Tabel IV v28); "
           "pvt_terlihat = foto yang sama dengan kartu nama terlihat.", "", "## Total nama berkas berpasangan (3 x 120 keputusan)", "",
           "| Kebijakan | Tautan otomatis | Benar | Salah | Recall KNOWN |", "|---|---|---|---|---|"]
    for nama, t in tot.items():
        md.append(f"| {nama} | {t['tautan']} | {t['benar']} | {t['salah']} | {t['benar'] / t['known']:.3f} |")
    hasil["total_berpasangan"] = tot
    (out / "skor.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
