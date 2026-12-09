"""usage: zoom.py PAGE x0 y0 x1 y1 OUT.png  (PDF points)"""
import sys; sys.path.insert(0,'out/fix_v9_work')
from lib9 import render
a=sys.argv; render(int(a[1]),[float(v) for v in a[2:6]],a[6])
