"""Apply a fixed E090 stream to four shorter pages outside the search."""
import bisect
import math
import time
from page_stream import fit, np
from word_orbit import DEPS, load, registered, corpus, to_indices, digest

PLAN = 'experiments/page_stream_transfer_plan.json'


def transfer(pages, key, logp):
    rows = []
    for c in pages:
        p = [(v-k)%29 for v,k in zip(c,key)]
        assert len(p)==len(c) and [(v+k)%29 for v,k in zip(p,key)]==c
        scores = [math.fsum(logp[(c[(j+s)%len(c)]-key[j])%29] for j in range(len(c)))
                  for s in range(len(c))]
        rows.append(dict(cipher=c, plain=p, scores=scores,
                         page_p=sum(x>=scores[0]-1e-8 for x in scores)/len(c)))
    a,b,c,d = [r['scores'] for r in rows]
    observed = math.fsum(s[0] for s in (a,b,c,d))
    right = sorted(x+y for x in c for y in d)
    count = sum(len(right)-bisect.bisect_left(right,observed-1e-8-x-y) for x in a for y in b)
    total = math.prod(len(r['cipher']) for r in rows)
    return dict(rows=rows, key=key, observed=observed, exceedances=count, rotations=total,
                raw_p=count/total, sensitivity_p=min(1.,10*count/total))


def run():
    tick = time.perf_counter()
    plan = load(PLAN)
    data = load(plan['frozen_result'])
    known = next(r for r in data['unknown'] if r['group']==plan['group'])
    logp = [math.log((x+.5)/(sum(data['counts'])+14.5)) for x in data['counts']]
    pages = {p['id']:p for p in load('transcriptions/pages.json')}
    sizes = [pages[k]['rune_count'] for k in plan['pages']]
    assert sum(sizes)<800 and all(0<n<200 for n in sizes)
    held = [x for r in corpus() if r['chapter'] in ('X','XI','XII') for w in r['words'] for x in w]
    controls = []
    for i, t in enumerate(data['controls']):
        pos = i*10000
        long = np.array(held[pos:pos+9200]).reshape(46,200)[known['indices']]
        encrypted = (long+np.array(t['injected']))%29
        table = np.array(logp)[(np.arange(29)[:,None]-np.arange(29))%29]
        key = fit(encrypted[None],table)[1][0].tolist()
        if i==0:
            assert key == t['runs'][-1]['key']
        pos += 9200
        truths, samples = [], []
        for n in sizes:
            text = held[pos:pos+n]
            pos += n
            truths.extend(text)
            samples.append([(x+k)%29 for x,k in zip(text,t['injected'])])
        row = transfer(samples,key,logp)
        row['correct'] = sum(x==y for x,y in zip(truths,[x for r in row['rows'] for x in r['plain']],strict=True))
        controls.append(row)
    gate = all(r['correct']>=.6*sum(sizes) and r['raw_p']<=.01 for r in controls)
    result = dict(controls=controls, gate_passed=gate, pages=plan['pages'], sizes=sizes, new_decryptions=[])
    if gate:
        result['target'] = transfer([to_indices(pages[k]['runes']) for k in plan['pages']],known['key'],logp)
    assert time.perf_counter()-tick<178
    return result


if __name__ == '__main__':
    plan=load(PLAN)
    registered('E091-stream-transfer',plan|{'numpy':np.__version__}, DEPS + [
        PLAN,plan['frozen_result'],'experiments/page_stream.py','experiments/page_stream_transfer.py',
        'transcriptions/pages.json','results/phase32_unknown_validation.json'],run)
