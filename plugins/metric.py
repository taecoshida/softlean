"""New, independent mathematical domain."""
def hamming(x,y):
 if len(x)!=len(y): raise ValueError('unequal lengths')
 return sum(a!=b for a,b in zip(x,y))
OPERATORS={'ext.metric.hamming':hamming}
