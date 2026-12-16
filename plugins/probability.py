from fractions import Fraction
from itertools import combinations

def utility(bundles, forced):
    keys=sorted({x for b in bundles for x in b}-set(forced))
    hits=0
    for mask in range(1<<len(keys)):
        state=set(forced)|{x for i,x in enumerate(keys) if mask>>i&1}
        hits+=any(set(b)<=state for b in bundles)
    return Fraction(hits,1<<len(keys))

def submodular(bundles):
    keys=sorted({x for b in bundles for x in b})
    if len(keys)>12: raise ValueError('scope too large')
    vals={frozenset(s):utility(bundles,s) for k in range(len(keys)+1) for s in combinations(keys,k)}
    return all(vals[A|{i,j}]+v<=vals[A|{i}]+vals[A|{j}] for A,v in vals.items() for i,j in combinations(set(keys)-A,2))
OPERATORS={'ext.prob.submodular':submodular,'ext.prob.utility':utility}
