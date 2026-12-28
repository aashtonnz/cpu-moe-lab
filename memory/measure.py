"""Score all conditions, preserving failures and timing the CPU-only paths."""
import argparse
from dataclasses import asdict
from io import BytesIO
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from cases import CASES, question
from compare import batch, options, write, ROOT
from english import Clarify, answer, read
from engine import Memory


def classify(text, choices, stop):
    """Accept a single unambiguous name, grading letter case separately."""
    done = stop == 'eog'
    found = [v for v in choices if v.casefold() == text.strip().casefold()]
    choice = found[0] if done and len(found) == 1 else None
    return choice, done and text.strip() in choices


def model_rows(out):
    jobs = batch()
    stream = BytesIO()
    write([(k, [p]) for k, _, _, _, p in jobs], 'lfm', stream)
    if stream.getvalue() != (out/'model.in').read_bytes():
        raise ValueError('Prompt drift')
    lines = (out/'model.tsv').read_text().splitlines()
    if len(lines) != len(jobs)+1 or not lines[0].startswith('warm\t'):
        raise ValueError('Incomplete run')
    for (key, i, j, style, _), line in zip(jobs, lines[1:]):
        tag, _, stop, wall, _, data, ids, stamps = line.split('\t')
        count = ids.count(',')
        if (tag != key or stop not in ('eog','length','timeout') or count > 32 or
                (stop == 'length' and count != 32) or count != stamps.count(',')
                or not 0 < float(wall) < math.inf):
            raise ValueError('Invalid response')
        c = CASES[i]
        text = bytes.fromhex(data).decode(errors='replace')
        choice, form = classify(text, options(c), stop)
        yield dict(method='lfm-'+style, case=c.name, variant=j, gold=c.questions[j][2],
                   response=text, choice=choice, form=form, stop=stop, request_id=key,
                   ms=float(wall), tokens=count)


def recent(events, labels):
    for e in reversed(events):
        if e[0]=='set' and e[1] in labels:
            return e[2]
    return next((e[2] for e in reversed(events) if e[:2]==('set','*')), 'UNKNOWN')


def cpu_rows():
    for c in CASES:
        for j,(day, labels, expected, support) in enumerate(c.questions):
            detail = dict(case=c.name, variant=j, gold=expected)
            for style in ('plain','paraphrase','record','recent'):
                query = question(day, labels, style)
                rules = getattr(c, style, '')
                text = style in ('plain','paraphrase')
                # Include construction, validation and rule execution each time.
                if text:
                    def run():
                        return answer(rules, query)
                elif style == 'record':
                    def run():
                        return Memory(c.events).decide(day, labels)
                else:
                    def run():
                        return recent(c.events, labels)
                try:
                    result = run()
                except Clarify:
                    yield dict(**detail, method='cpu-'+style, response='CLARIFY', choice=None,
                               form=False, ms=None, evidence_ok=False, parsed=False)
                    continue
                timings = []
                for _ in range(101):
                    start = perf_counter_ns()
                    check = run()
                    timings.append(perf_counter_ns()-start)
                    if check != result:
                        raise RuntimeError("Nonrepeatable answer")
                extra = {}
                if style == 'recent':
                    value = result
                else:
                    value = result.answer
                    extra.update(trace=asdict(result), evidence_ok=result.support == support)
                    if text:
                        m, d, tags = read(rules, query)
                        extra.update(parsed=(m.events, d, tags)==(c.events, day, labels))
                yield dict(**detail, method='cpu-'+style, response=value, choice=value, form=True,
                           ms=median(timings)/1e6, **extra)


def summary(rows):
    def correct(r):
        return r['choice'] == r['gold']
    result = {}
    for method in sorted({r['method'] for r in rows}):
        part = [r for r in rows if r['method']==method]
        if {(r['case'],r['variant']) for r in part}!={(c.name,j) for c in CASES for j in (0,1)} or len(part)!=24:
            raise ValueError('Expected one result per query')
        times = [r['ms'] for r in part if r['ms'] is not None]
        result[method] = dict(
            correct=sum(map(correct,part)),
            exact=sum(r['form'] and r['response'].strip()==r['gold'] for r in part),
            formatted=sum(r['form'] for r in part),
            pairs=sum(all(correct(r) for r in part if r['case']==c.name) for c in CASES),
            named_correct=sum(correct(r) for r in part if r['gold']!='UNKNOWN'),
            unknown_correct=sum(correct(r) for r in part if r['gold']=='UNKNOWN'),
            wrong_name=sum(r['choice'] not in (None,'UNKNOWN',r['gold']) for r in part),
            unsupported=sum(r['choice'] not in (None,'UNKNOWN') and r['gold']=='UNKNOWN' for r in part),
            unresolved=sum(r['choice'] is None for r in part),
            parsed=sum(r.get('parsed',False) for r in part) if method in ('cpu-plain','cpu-paraphrase') else None,
            evidence=sum(r.get('evidence_ok',False) for r in part) if method.startswith('cpu-') and method!='cpu-recent' else None,
            median_ms=median(times) if times else None)
    return result


def examples():
    base = ROOT/'research/benchmark'
    keys = {r['id']:r for r in map(json.loads,(base/'rubric.jsonl').read_text().splitlines()) if r['pair']=='M2'}
    results = []
    for q in map(json.loads,(base/'questions.jsonl').read_text().splitlines()):
        if q['id'] in keys:
            m,day,labels = read(' '.join(q['turns'][:-1]),q['turns'][-1])
            result = m.decide(day,labels)
            results.append(dict(**q, events=m.events, day=day, labels=labels,
                                gold=keys[q['id']]['expected'], **asdict(result)))
    if len(results)!=2 or not all(r['answer']==r['gold'] for r in results):
        raise ValueError('Worked example failed')
    return results


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    dest = ap.parse_args().out
    results = [*model_rows(dest), *cpu_rows()]
    for name, obj in [('results',results),('summary',summary(results)),('worked',examples())]:
        (dest/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
    for method, metrics in summary(results).items():
        print(method,metrics)
