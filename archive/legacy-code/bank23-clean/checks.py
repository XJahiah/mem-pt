import ast, operator
from source import *
def exact(expression):
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
    funcs={"min":min,"max":max,"rnd":lambda x:F(int(x+F(1,2))),
           "hhmm":lambda x:F(100*(x//60)+x%60),
           "threshold":lambda x,t:F(next(k for k in range(1,20) if x/2**k<t)),
           "weeks":lambda x,y,t:F(next(k for k in range(1,100) if x*k-y*(k//2)>=t))}
    def walk(node):
        if type(node)==ast.Constant and type(node.value) in (int,float):
            return F(ast.get_source_segment(expression,node))
        if isinstance(node,ast.BinOp) and type(node.op) in ops:
            a,b=walk(node.left),walk(node.right)
            if isinstance(node.op,ast.Pow):
                assert b.denominator==1 and 0<=b<=12
                b=int(b)
            return ops[type(node.op)](a,b)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):
            return -walk(node.operand)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in funcs and not node.keywords:
            return funcs[node.func.id](*(walk(arg) for arg in node.args))
        raise ValueError(expression)
    return walk(ast.parse(expression,mode="eval").body)
def manual():
    d={}
    for l in (P/'decisions.txt').read_text(encoding='utf8').splitlines():
        if not l.strip():continue
        k,e,*v=l.split(maxsplit=2)
        assert int(k) not in d
        d[int(k)]=e,v[0] if v else ''
    return d
def audit_eq(q):
    flags=[]
    for left,right in re.findall(r'<<([^=<>]+)=([^<>]+)>>',q['answer']):
        try:
            value=exact(left.strip())
            if value!=F(right.strip()):flags.append((left,right,str(value)))
        except Exception:
            flags.append((left,right,"parse"))
    return flags
if __name__=="__main__":
    train,raw,score,gold=load()
    d=manual()
    print("IDs",set(raw)^set(d))
    for i in d:
        e,n=d[i]
        if e=="?":continue
        v=exact(e.lstrip("!?~"))
        if (v==gold[i])==e.startswith("!"):print("Mismatch",i,e,v,gold[i])
        if not e.startswith("?") and audit_eq(train[i]):print("Eq",i,audit_eq(train[i]))
    for b in (2,3):
        print(b,collections.Counter("hold" if e[0] in "?~" else "drop" if e[0]=="!" else "eligible" for i,(e,_) in d.items() if score[i]//8==b-1))
