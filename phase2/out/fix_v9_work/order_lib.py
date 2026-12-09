"""Printed order of a region's words: lines by vertical overlap of the word boxes, then left to right."""
import re,statistics
def lines_of(ws):                      # ws: [p,x0,y0,x1,y1,text]
    lines=[]
    for w in sorted(ws,key=lambda w:((w[2]+w[4])/2,w[1])):
        best=None
        for L in lines:
            y0=statistics.median(x[2] for x in L); y1=statistics.median(x[4] for x in L)
            ov=min(w[4],y1)-max(w[2],y0)
            if ov>0.5*min(w[4]-w[2],y1-y0) and (best is None or ov>best[0]): best=(ov,L)
        if best: best[1].append(w)
        else: lines.append([w])
    lines.sort(key=lambda L:statistics.median((x[2]+x[4])/2 for x in L))
    return [sorted(L,key=lambda w:w[1]) for L in lines]
def printed(ws): return [w for L in lines_of(ws) for w in L]
NUMRE=re.compile(r'\d')
SIGN=re.compile(r'[<>≤≥=±×÷+\-−–%→↑↓°~≈/]')
UNIT=re.compile(r'(?i)(?<![a-z])(mg|g|kg|ml|l|dl|mmol|meq|mosm|[μµ]g|mcg|mm|cm|m|h|hr|hours?|min|mins?|s|sec|days?|weeks?|months?|years?|ms|mmhg|bpm|iu|u|units?|doses?)(?![a-z])')
