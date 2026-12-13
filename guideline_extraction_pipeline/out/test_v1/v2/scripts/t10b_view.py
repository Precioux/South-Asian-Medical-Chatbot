from lib import *
from draw import sheet
import random
S=json.load(open(f'{T}/t10_starts.json'))
rng=random.Random(20261211)
pick=sorted(set(rng.sample([s[2] for s in S],10))|{285,293,417})
print('seed 20261211 section starts viewed',pick)
sheet(pick[:8],'secstart_a'); sheet(pick[8:],'secstart_b')
