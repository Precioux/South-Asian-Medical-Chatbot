"""Merge the MODEL review passes. python out/accuracy_sample_v3/merge_v3.py passes | final   (any python3; run from phase2/)"""
import collections,csv,glob,json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
BASE=['chunk_id','stratum','pdf_pages','printed_pages']; JUDGE=['verdict','severity','error_type','note']
VERD={'right','wrong','cannot_judge'}; SEV={'critical','major','minor'}
TYPES={'wrong_cell','wrong_column','changed_word','changed_number','missing_row','missing_header','not_linked_continuation','duplicate','order','caption','heading_split','other'}
def norm(j):
    v=(j.get('verdict') or '').strip().lower(); sev=(j.get('severity') or '').strip().lower() if v=='wrong' else ''
    ty=';'.join(sorted({t.strip().lower() for t in (j.get('error_type') or '').replace(',',';').split(';') if t.strip()})) if v=='wrong' else ''
    return dict(verdict=v,severity=sev,error_type=ty,note=(j.get('note') or '').strip(),evidence=(j.get('evidence') or '').strip(),confidence=(j.get('confidence') or '').strip().lower())
def load_pass(folder):
    d={}
    for f in sorted(glob.glob(f'{HERE}/{folder}/*.jsonl')):
        for l in open(f,encoding='utf-8'):
            if l.strip(): j=json.loads(l); d[j['chunk_id']]=norm(j)
    return d
def check(d,ids,tag):
    bad=[]
    if ids-set(d): bad.append(f'{tag}: missing {sorted(ids-set(d))}')
    if set(d)-ids: bad.append(f'{tag}: extra {sorted(set(d)-ids)}')
    for k,j in d.items():
        if j['verdict'] not in VERD: bad.append(f'{tag} {k}: verdict {j["verdict"]}')
        if j['verdict']=='wrong' and (j['severity'] not in SEV or not j['error_type'] or set(j['error_type'].split(';'))-TYPES): bad.append(f'{tag} {k}: sev/type {j["severity"]}/{j["error_type"]}')
        if j['confidence'] not in('low','medium','high'): bad.append(f'{tag} {k}: confidence {j["confidence"]}')
    if bad: sys.exit('\n'.join(bad))
def write(path,rows,cols):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
base=list(csv.DictReader(open(f'{HERE}/review.csv',encoding='utf-8'))); base=[{k:b[k] for k in BASE} for b in base]; ids={b['chunk_id'] for b in base}
PC=[f'pass{n}_{k}' for n in(1,2) for k in('verdict','severity','error_type','confidence','note','evidence')]
def passes():
    p={n:load_pass(f'pass{n}') for n in(1,2)}
    for n in(1,2): check(p[n],ids,f'pass{n}'); write(f'{HERE}/pass{n}.csv',[dict(b,**p[n][b['chunk_id']]) for b in base],BASE+JUDGE+['evidence','confidence'])
    dis=[]
    for b in base:
        a,c=p[1][b['chunk_id']],p[2][b['chunk_id']]; why=[k for k in('verdict','severity','error_type') if a[k]!=c[k]]
        why+=[f'pass{n} confidence low' for n,x in((1,a),(2,c)) if x['confidence']=='low']+[f'pass{n} cannot_judge' for n,x in((1,a),(2,c)) if x['verdict']=='cannot_judge']
        if why:
            r=dict(b,reason='; '.join(why))
            for n,x in((1,a),(2,c)): r.update({f'pass{n}_{k}':x[k] for k in('verdict','severity','error_type','confidence','note','evidence')})
            dis.append(r)
    write(f'{HERE}/disagreements.csv',dis,BASE+['reason']+PC)
    cards={}
    for f in glob.glob(f'{HERE}/batches/pass1_batch_*.json'):
        for c in json.load(open(f)): cards[c['chunk_id']]=c
    todo=[dict(cards[r['chunk_id']],pass1={k[6:]:r[k] for k in PC if k.startswith('pass1_')},pass2={k[6:]:r[k] for k in PC if k.startswith('pass2_')},reason=r['reason']) for r in dis]
    for f in glob.glob(f'{HERE}/batches/third_look_batch_*.json'): os.remove(f)
    nb=max(1,(len(todo)+9)//10)
    for i in range(nb):
        if todo[i::nb]: json.dump(todo[i::nb],open(f'{HERE}/batches/third_look_batch_{i:02d}.json','w'),indent=1,ensure_ascii=False)
    same=sum(p[1][i]['verdict']==p[2][i]['verdict'] for i in ids)
    print('pass1',collections.Counter(x['verdict'] for x in p[1].values()),'pass2',collections.Counter(x['verdict'] for x in p[2].values()))
    print(f'identical verdict {same}/{len(ids)}; disagreements {len(dis)}; third-look batches {nb}')
def final():
    p1,p2,third=load_pass('pass1'),load_pass('pass2'),load_pass('third_look')
    dis={r['chunk_id']:r for r in csv.DictReader(open(f'{HERE}/disagreements.csv',encoding='utf-8'))}
    if set(dis)-set(third): sys.exit(f'third look missing {sorted(set(dis)-set(third))}')
    rows=[]
    for b in base:
        k=b['chunk_id']; a,c=p1[k],p2[k]
        if k in dis: f,src=third[k],'third look'
        else:
            f=dict(a); f['confidence']=min(a['confidence'],c['confidence'],key=['low','medium','high'].index); f['evidence']=a['evidence']+' || pass2: '+c['evidence']; f['note']=a['note'] or c['note']; src='pass1 and pass2 agree'
        r=dict(b,**f,reviewer='claude-code-final (MODEL-JUDGED)',final_source=src,third_look_reason=dis[k]['reason'] if k in dis else '')
        for n,x in((1,a),(2,c)): r.update({f'pass{n}_{kk}':x[kk] for kk in('verdict','severity','error_type','confidence','note')})
        rows.append(r)
    ex=['final_source','third_look_reason']+[f'pass{n}_{kk}' for n in(1,2) for kk in('verdict','severity','error_type','confidence','note')]
    write(f'{HERE}/final.csv',rows,BASE+JUDGE+['reviewer','evidence','confidence']+ex)
    os.makedirs(f'{HERE}/score_input',exist_ok=True); sc=[]
    for r in rows:
        s={k:r[k] for k in BASE+JUDGE+['reviewer']}; s.update(flagged_before='no',auto_flags='not checked')
        if r['verdict']=='cannot_judge': s.update(verdict='',severity='',error_type='',note='cannot_judge (model): '+r['note'])
        sc.append(s)
    write(f'{HERE}/score_input/review.csv',sc,BASE+['flagged_before','auto_flags']+JUDGE+['reviewer'])
    print('final.csv written; cannot_judge',sum(r['verdict']=='cannot_judge' for r in rows))
{'passes':passes,'final':final}[sys.argv[1]]()
