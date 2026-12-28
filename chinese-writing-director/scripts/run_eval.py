"""离线评测工具。生成匿名卷、核对外部录入、汇总评审给出的分数，不生成或预测中文质量分。"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import secrets
import statistics
import sys
from check_output import analyze

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "evals/test-cases.json"
MAX = [25, 15, 15, 15, 10, 10, 10]
DIMS = ["中文自然程度", "语法及词语搭配", "语言节奏与语气", "逻辑和语义完整性", "标题设计", "文体适配", "原意与事实保留"]
CATS = 'ABCDEF'
ARMS = 'ABCD'
GENRE = dict(B="dialogue", C="business", D="title", F="spoken")
PUBLIC = ("id", "context", "task", "original")


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def unique(items):
    out = {}
    for k, v in items:
        require(k not in out, f"重复键 {k}")
        out[k] = v
    return out


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def save(path, obj):
    with Path(path).open('x', encoding='utf-8', newline='\n') as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def filled(v):
    return isinstance(v, str) and bool(v.strip())


def total(scores, title):
    require(isinstance(scores, list) and len(scores) == len(MAX), '须给七个分项')
    for i, (s, m) in enumerate(zip(scores, MAX)):
        if i == 4 and not title:
            require(s is None, '无标题题第五项应为 null')
        else:
            require(type(s) is int and 0 <= s <= m, f'第{i+1}项应为 0 至 {m} 的整数')
    return round(sum(s or 0 for s in scores) * 100 / (100 if title else 90), 2)


def bank(path=BANK):
    rows = load(path)
    cases = unique((row['id'], row) for row in rows)
    counts = Counter()
    for k, r in cases.items():
        require(len(k)==3 and k[0] in CATS and k[1:].isdigit(), f'非法题号 {k}')
        require(all(filled(r[x]) for x in (*PUBLIC, 'revision', 'reason')) and 'human_feedback' in r, f'缺字段 {k}')
        total(r['scores'], r['scores'][4] is not None)
        counts[k[0]] += 1
    require(all(counts[c] >= 5 for c in CATS), '每类至少五题')
    return cases


def external_template(cases):
    return {key: "" for key in ('entry','mode','model','version','date_timezone','settings')} | {
        'rows': [dict(id=k, prompt='请完成以下任务，只用所给材料。\n背景：'+r['context']+'\n要求：'+r['task']+'\n原文：'+r['original'], output='', error='') for k,r in cases.items()]}


def external(cases, path):
    data = load(path)
    expected = external_template(cases)
    for field in expected.keys()-{'rows'}:
        require(filled(data.get(field)), '缺少入口信息 '+field)
    rows = unique((r['id'],r) for r in data['rows'])
    require(rows.keys() == cases.keys(), '外部题号不完整或有多余题号')
    for item in expected['rows']:
        k=item['id']
        require(item['prompt'] == rows[k]['prompt'], '题面被改动 '+k)
        require(filled(rows[k]['output']) and not rows[k].get('error'), '该题缺答或有错误 '+k)
    return {k:r['output'] for k,r in rows.items()}


def responses(cases, run, override=None):
    data = {}
    shared = {}
    for arm in ARMS:
        if arm=='D' and override:
            data[arm]=external(cases,override)
            continue
        data[arm]={}
        for cat in CATS:
            folder = run/(arm+'-'+cat)
            request = load(folder/'request.json')
            require(request['arm']==arm and request['category']==cat and filled(request.get('model')), '实验臂、模型或类别不明')
            prompt=request['prompt']
            require(shared.setdefault(cat,prompt)==prompt,'共同提示不同 '+cat)
            batch=json.loads(prompt.split('\n',1)[1],object_pairs_hook=unique)
            wanted=[{key:r[key] for key in PUBLIC} for k,r in cases.items() if k[0]==cat]
            require(batch == wanted,'题库与提示不符 '+cat)
            out=load(folder/'outputs.json')
            require(set(out)=={r['id'] for r in wanted} and all(filled(s) for s in out.values()), '答案不全 '+str(folder))
            data[arm].update(out)
    return data


def blind(cases, data, dest, seed=None):
    rng=random.Random(seed if seed is not None else secrets.randbits(128))
    mapping={}
    dest.mkdir(parents=True)
    packet=dest/'review'
    packet.mkdir()
    for cat in CATS:
        block=[]
        for k,case in cases.items():
            if not k.startswith(cat):
                continue
            order=list(ARMS)
            rng.shuffle(order)
            q={f:case[f] for f in PUBLIC}
            q['title']=case['scores'][4] is not None
            q['answers']={}
            for n,a in enumerate(order,1):
                token=f'{k}-{n}'
                mapping[token]=a
                q['answers'][token]=data[a][k]
            block.append(q)
        save(packet/(cat+'.json'),block)
    save(dest/'key.json',{'map':mapping,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in packet.glob('*.json')}})


def summarize(cases, dest, reviews):
    key=load(dest/'key.json')
    mapping=key['map']
    for cat in CATS:
        p=dest/'review'/(cat+'.json')
        require(hashlib.sha256(p.read_bytes()).hexdigest()==key['sha256'][p.name], '匿名卷已被改动 '+cat)
    require(set(mapping)=={f'{k}-{i}' for k in cases for i in range(1,5)},'缺匿名号')
    for k in cases:
        require(set(mapping[f'{k}-{i}'] for i in range(1,5))==set(ARMS),'映射错误 '+k)
    judgments=unique((r['token'],r) for f in reviews for r in load(f))
    require(mapping.keys()==judgments.keys(),'评审记录未覆盖全部匿名答案')
    rows=[]
    for token,arm in mapping.items():
        k=token.split('-')[0]
        review=judgments[token]
        title=cases[k]['scores'][4] is not None
        s=review['scores']
        t=total(s,title)
        require(all(filled(review[f]) for f in ('reviewer','reason')) and type(review['critical']) is bool,'缺评审信息 '+token)
        passed=t>=85 and s[0]>=20 and s[6]>=9 and (not title or s[4]>=8) and not review['critical']
        rows.append(dict(review,id=k,arm=arm,total=t,passed=passed))
    def avg(items):
        v=[x for x in items if x is not None]
        return round(statistics.mean(v),2) if v else None
    def stats(rs):
        return dict(n=len(rs),passed=sum(r['passed'] for r in rs),mean=avg(r['total'] for r in rs),
                    critical=sum(r['critical'] for r in rs),dimensions=[avg(col) for col in zip(*(r['scores'] for r in rs))])
    tables={cat:{a:stats([r for r in rows if r['arm']==a and r['id'].startswith(cat)]) for a in ARMS} for cat in ['',*CATS]}
    tables['all']=tables.pop('')
    return dict(dimensions=DIMS,summary=tables,rows=rows)


def risks(cases, outputs=None):
    return {k:analyze(outputs[k] if outputs else r['revision'],r['original'],genre=GENRE.get(k[0],'general')) for k,r in cases.items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(required=True,dest='mode')
    check=commands.add_parser('check',help='检查题库与示范稿。加 --run 则检查四组实答')
    check.add_argument('--run',type=Path)
    check.add_argument('--out',type=Path)
    for name in ['export','verify']:
        cmd=commands.add_parser(name,help='导出或核验外部单题表')
        cmd.add_argument('path',type=Path)
    b=commands.add_parser('blind',help='生成匿名评阅卷，映射留在上级目录')
    b.add_argument('run',type=Path)
    b.add_argument('dest',type=Path)
    b.add_argument('--external',type=Path)
    b.add_argument('--seed',type=int)
    s=commands.add_parser('score',help='按匿名评审记录汇总，缺卷拒算')
    s.add_argument('dest',type=Path)
    s.add_argument('reviews',nargs='+',type=Path)
    s.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    try:
        cases=bank()
        if args.mode=='check':
            result={a:risks(cases,answers) for a,answers in responses(cases,args.run).items()} if args.run else {'revision':risks(cases)}
            if args.out:
                save(args.out,result)
            print({a:sum(bool(v) for v in d.values()) for a,d in result.items()}, '为需复核的题数，不是错误数')
        elif args.mode=='export':
            save(args.path,external_template(cases))
        elif args.mode=='verify':
            external(cases,args.path)
        elif args.mode=='blind':
            blind(cases,responses(cases,args.run,args.external),args.dest,args.seed)
        else:
            save(args.out,summarize(cases,args.dest,args.reviews))
        print(f'完成 {len(cases)} 题')
    except (OSError,KeyError,ValueError,TypeError,IndexError) as e:
        parser.error(str(e))


if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main()
