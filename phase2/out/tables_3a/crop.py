import json,fitz,sys
doc=fitz.open('../data/source.pdf')
rs={}
for l in open('out/page_text_v5.jsonl'):
    r=json.loads(l); rs[r['region_id']]=r
def crop(rid,path,dpi=150,pad=6):
    r=rs[rid]; pg=doc[r['page']-1]
    pg.get_pixmap(dpi=dpi,clip=fitz.Rect(max(0,r['l']-pad),max(0,r['t']-pad),min(612,r['r']+pad),min(792,r['b']+pad))).save(path)
if __name__=='__main__':
    for a in sys.argv[1:]: crop(int(a),f'out/tables_3a/view/crop_{a}.png')
