"""Post-hoc diagnostic only. Read private runs locally without printing excerpts."""
from blind import answer, read, here, Path, sys
results=read(here/'result.json')
for arm in ('old','new'):
    rows=[row for row in results['rows'] if row['arm']==arm]
    assert len(rows)==8 and all(not row['error'] for row in rows)
    repeats=extra=0
    for row in rows:
        refs=answer(Path(sys.argv[1])/'runs'/(row['id']+arm+'.json'))['refs']
        unique=len({r[0] for r in refs})
        repeats+=len(refs)-unique
        extra+=unique-row['supported']
    print(arm, 'repeated', repeats, 'unmatched unique', extra)
    assert sum(r['cited']-r['supported'] for r in rows)==repeats+extra
