"""Deterministic post-processing of already scoped aggregates. No SQL, chat or I/O from prompts."""
import json
import re
from functools import lru_cache
from pathlib import Path

ALLOWED = {'period-analysis': ('trend_analysis', 6),
           'competitor-analysis': ('cross_analysis', 6), 'analysis-review': ('audit', 0)}
HALVES = re.compile(r'前后(?:两个|两|2个)?半年|上下半年|上半年.{0,5}下半年|下半年.{0,5}上半年')


@lru_cache(maxsize=3)
def contract(name):
    tool, width = ALLOWED[name]
    obj = json.loads((Path(__file__).parent/'skills'/name/'contract.json').read_text('utf8'))
    if (obj['name'], obj['tool'], len(obj['columns'])) != (name, tool, width):
        raise ValueError('Skill 契约与执行器不匹配')
    return obj


def time_intent(question):
    if not HALVES.search(question):
        return question
    # The old scope parser interprets 比较 as a request for a second product.
    q = HALVES.sub('分期月度趋势', question)
    return re.sub('对比|比较|差异', '分析', q)


def check_profile(r, data):
    ps = list(r['scope']['products'])
    if set(ps) != set(data) or len(ps) != len(data):
        raise ValueError('产品不一致')
    audit = {x[0]: x[1:4] for x in r['audit']['rows']}
    for p, (den, hits) in data.items():
        signals = r['profile'][p]
        if (audit[p] != [r['counts'][p], den, len(hits)] or
                not 0 <= len(hits) <= den <= r['counts'][p] or
                len({x[1] for x in hits}) != len(hits) or
                any(not r['scope']['from'] <= x[0] <= r['scope']['to'] for x in hits)):
            raise ValueError('研究范围或分母不一致')
        keys = set(signals['topics']) | {k for x in hits for k in x[3]}
        for k in keys:
            if signals['topics'].get(k) != sum(k in x[3] for x in hits):
                raise ValueError('子主题计数不一致')
    return ps


def periods(ps, series):
    rows = []
    for p in ps:
        months = series[p]
        if len(months) != 12 or not all(m['full'] for m in months):
            return [], '分期比较需要连续十二个完整自然月，请调整起止日期。'
        first = None
        for span in (months[:6], months[6:]):
            n = sum(x['n'] or 0 for x in span)
            den = sum(x['den'] for x in span)
            rate = 100*n/den if all(x['den'] for x in span) else None
            delta = round(rate-first, 2) if first is not None and rate is not None else None
            rows.append([p, span[0]['month']+' 至 '+span[-1]['month'], n if den else None, den,
                         None if rate is None else round(rate, 2), delta])
            first = rate
    return rows, '分期提及率按各期命中总数除以可检索总数。后期减前期，缺月时不计算提及率与差值。'


def compare(ps, profile):
    rows = []
    if any(not profile[p]['searchable'] for p in ps):
        return [], '存在无可检索记录的产品，无法判断共同子主题。'
    common = set.intersection(*({k for k, n in profile[p]['topics'].items() if n} for p in ps))
    for key in sorted(common):
        for i, p in enumerate(ps):
            n = profile[p]['topics'][key]
            d = profile[p]['searchable']
            value = 100*n/d
            if not i:
                first = value
            rows.append([key, p, n, d, round(value, 2), round(first-value, 2) if i else None])
    if not rows:
        return [], '未观察到共同子主题。请查看单侧线索或扩大共同时间窗，不推断问题不存在。'
    note = f'差值按 {ps[0]} 减各款计算。仅列所有产品均有提及的子主题，子主题可重叠。'
    if any(row[2] < 5 for row in rows):
        note += '部分单元格不足 5 条，请先核对原帖，避免对小样本差值排序。'
    return rows, note


def apply(r, data, series=None, question=""):
    ps = check_profile(r, data)
    if len(ps)>1 and question:
        # Reorder the display only. Never change the scope or introduce new products.
        from backend.scope import NAMES
        positions=[re.search(NAMES.get(p,re.escape(p)),question,re.I) for p in ps]
        if all(positions):
            ps=[p for _,p in sorted((m.start(),p) for m,p in zip(positions,ps))]
    trace = []
    def record(key, result=None):
        cfg = contract(key)
        trace.append({k: cfg[k] for k in ('name','version','tool')})
        if result is None:
            return
        rows, note = result
        if not rows:
            r['summary']=note+r['summary']
        if key=='period-analysis' and rows:
            changes='，'.join(f'{row[0]} {row[-1]:+.2f}' if row[-1] is not None else row[0]+' 暂不可算' for row in rows[1::2])
            r['summary']='后半年较前半年的规则提及率变化（百分点）为 '+changes+'。'+r['summary']
        if rows:
            r.setdefault('tables', []).insert(0, [cfg['title'], cfg['columns'][:], rows])
        r['parts'].append([cfg['title'], note+' 规则提及率不能代表产品故障率或用户占比。', []])
    record('analysis-review')
    if len(ps)>1:
        record('competitor-analysis', compare(ps, r['profile']))
    if series is not None:
        for p in ps:
            den,hits=data[p]
            if sum(m['den'] for m in series[p]) != den or sum(m['n'] or 0 for m in series[p]) != len(hits):
                raise ValueError('月度与全期不一致')
        record('period-analysis', periods(ps, series))
    r['analysis36'] = trace
    return r
