"""Jalankan banding_valentine / banding_magneto apa adanya, hanya himpunan uji diganti P01 (ambang tetap dari dev S01-S03)."""
import sys, runpy
sys.path.insert(0, sys.argv[1])  # folder skrip
import banding_valentine as bv
bv.UJI = ("P01",)
mod = sys.argv[2]; sys.argv = [mod] + sys.argv[3:]
if mod == "valentine":
    bv.main()
else:
    import banding_magneto as bm
    bm.bv.UJI = ("P01",)
    bm.main()
