def reachable(edges,start):
    seen={start}
    while True:
        nxt=seen|{v for u,v in edges if u in seen}
        if nxt==seen:return sorted(seen)
        seen=nxt
OPERATORS={'ext.graph.reachable':reachable}
