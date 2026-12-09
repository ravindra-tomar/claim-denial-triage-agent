"""Batch and evaluation CLI; no raw claim information is written."""
import argparse
import json
import os
from pathlib import Path
from collections import Counter
from triage import Agent
from tools import Tools, read_csv
from llm import advisor_from_env


def batch(agent, output):
    results = [agent.triage(i).model_dump(mode='json') for i,r in agent.tools.lines.items() if r['status']=='OPEN']
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2)+'\n')
    print(f'{len(results)} unique open lines; {dict(Counter(r["status"] for r in results))}')
    return results


def evaluate(agent, output):
    labels = read_csv(agent.tools.root / 'eval/labeled_sample.csv')
    pairs = [(r['expected_action'], agent.triage(r['line_id'])) for r in labels]
    correct = sum(e == p.action for e,p in pairs)
    classes = sorted({e for e,p in pairs} | {p.action or 'NEEDS_REVIEW' for e,p in pairs})
    counts = Counter((e,p.action or 'NEEDS_REVIEW') for e,p in pairs)
    lines = ['# Evaluation report','', 'Exact action match against the supplied senior-biller labels. No label is used by the agent at inference time.', '', f'**Accuracy: {correct}/{len(pairs)} ({correct/len(pairs):.1%}).**', '', '| Expected / predicted | '+' | '.join(classes)+' |','|---|'+'---|'*len(classes)]
    lines += ['| '+e+' | '+' | '.join(str(counts[e,p]) for p in classes)+' |' for e in classes]
    lines += ['', '| Action | Precision | Recall | F1 |','|---|---:|---:|---:|']
    for c in classes:
        tp=counts[c,c]; pred=sum(counts[e,c] for e in classes); actual=sum(counts[c,p] for p in classes)
        precision=tp/pred if pred else 0; recall=tp/actual if actual else 0
        f1=2*precision*recall/(precision+recall) if precision+recall else 0
        lines.append(f'| {c} | {precision:.3f} | {recall:.3f} | {f1:.3f} |')
    lines += ['', '## Disagreements','', '| Line | Label | Prediction | Reason |','|---|---|---|---|']
    lines += [f'| {p.line_id} | {e} | {p.action} | {p.reason} |' for e,p in pairs if e!=p.action]
    lines += ['', 'These disagreements require adjudication rather than silently changing the policy rules to fit the sample. Action labels alone cannot establish deadline, citation or approval correctness; these are covered by separate tests. This is a development sample, not an independent holdout.']
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text('\n'.join(lines)+'\n')
    print(f'{correct}/{len(pairs)} action matches')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode', choices=['batch','eval'])
    parser.add_argument('--input-dir',default=os.environ.get('TRIAGE_INPUT_DIR','inputs'))
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    agent=Agent(Tools(args.input_dir), advisor_from_env())
    if args.mode=='batch': batch(agent,args.output or Path('outputs/batch.json'))
    else: evaluate(agent,args.output or Path('EVAL_REPORT.md'))

if __name__=='__main__': main()

