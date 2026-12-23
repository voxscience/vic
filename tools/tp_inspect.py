import numpy as np, tess_stars2px as tp
s = tp.TESS_Spacecraft_Pointing_Data()
print([a for a in dir(s) if not a.startswith("__")])
for a in ("sectors", "ras", "decs", "rolls", "camRa", "camDec"):
    v = getattr(s, a, None)
    print(a, None if v is None else (np.shape(v), np.asarray(v).ravel()[:6]))
