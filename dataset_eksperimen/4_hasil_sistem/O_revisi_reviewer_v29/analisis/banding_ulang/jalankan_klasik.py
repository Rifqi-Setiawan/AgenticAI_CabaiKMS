"""Valentine / MagnetoZS apa adanya pada B01 (deterministik, sekali run); ambang dipilih di dev S01-S03 seperti D27.

  python jalankan_klasik.py <folder skrip banding> valentine|magneto <argumen asli>
"""
import sys
sys.path.insert(0, sys.argv[1])
import banding_valentine as bv
bv.UJI = ("B01",)
mod = sys.argv[2]; sys.argv = [mod] + sys.argv[3:]
if mod == "valentine":
    bv.main()
else:
    import banding_magneto as bm
    bm.bv.UJI = ("B01",)
    bm.main()
