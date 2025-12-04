a = {'SGSRC03R': {'DMC01': {'A': {'.DVAL': {}}}}}
b = {'SGSRC03R': {'DMC01': {'B': {'.DVAL': {}}}}}

c = {x: a.get(x,0) + b.get(x,0) for x in set(a).union(b)}
print(c)
