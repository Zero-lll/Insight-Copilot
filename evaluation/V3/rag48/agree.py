"""Pre-adjudication agreement. Use only completed local reviewer files."""
import sys,json
from pathlib import Path
from audit import check
import pool

def compare(left,right):
    check(bool(left) and left.keys()==right.keys())
    names=[]
    for sheet in [left,right]:
        reviewers={v['annotator'].strip() for v in sheet.values()}
        versions={v['version'].strip() for v in sheet.values()}
        check(len(reviewers)==1 and len(versions)==1 and '' not in reviewers|versions)
        names.extend(reviewers)
    check(names[0]!=names[1])
    matrix=[[0]*3 for _ in range(3)]
    for key in left:
        a,b=left[key]['relevance'],right[key]['relevance']
        check(a in ('0','1','2') and b in ('0','1','2'))
        matrix[int(a)][int(b)]+=1
    n=len(left)
    matched=sum(matrix[i][i] for i in range(3))
    expected=sum(sum(matrix[i])*sum(row[i] for row in matrix) for i in range(3))
    return dict(pairs=n,conflicts=n-matched,agreement=matched/n,
                cohen_kappa=(matched*n-expected)/(n*n-expected) if n*n!=expected else None,
                matrix_012=matrix)
if __name__=='__main__':
    _,_,keys=pool.load(Path(sys.argv[1]))
    print(json.dumps(compare(*[pool.sheet(path,keys) for path in sys.argv[2:]]),indent=2))
