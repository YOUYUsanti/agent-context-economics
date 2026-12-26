"""Offline disclosure protocol and evaluator from the paired runs. No provider client."""
import json
from pathlib import Path

def j(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))

class Stop(Exception):pass
def check(ok,tag):
    if not ok:raise Stop(tag)

P=json.loads(Path(__file__).with_name("synthetic.json").read_text(encoding="utf-8"))
D=P
groups={g['name']:g for g in D['groups']}
byname={f['name']:g['name'] for g in D['groups'] for f in g['tools']}
summary=[{'name':g['name'],'description':g['description']} for g in D['groups']]
def function(name,desc,**args):
    return dict(type='function',name=name,description=desc,inputSchema=dict(
        type='object',properties={k:dict(type='string',description=v) for k,v in args.items()},
        required=list(args),additionalProperties=False))
tools=[function("list_group","获取指定组的全部函数定义。只需用于还未展示函数的组。",group="组名，按组目录原样填写"),
       function("read_record","执行一个已经展示的只读函数，返回指定记录的原值。",function_name="原样填写已经展示的函数名",key="原样填写记录编号")]
BASE=P['instruction'].split('。',1)[0]+'。'
rules=P['instruction'].split('。',1)[1].split('最多使用')[0]
RULE=rules+('函数定义已展示时直接使用 read_record。若需要的组未展示函数，先用 list_group 取得该组定义，禁止猜函数名。'
            '总共至多调用四次工具，含列组，之后必须提交答案。不要输出进度。')
def instruction(arm):
    return RULE+'\n组目录：'+j(summary)+'\n初始展示的函数：'+j([g['tools'] for g in groups.values()] if arm=='eager' else [])
class Judge:
    def __init__(self,q,arm):
        self.q=q
        self.shown=set(groups) if arm=='eager' else set()
        self.calls=[]
        self.requests=0
        self.flags=[]
        self.observed=[]
        self.answers=[]
    def block(self,code):
        self.flags.append(code)
        raise Stop(code)
    def handle(self,name,args):
        check(self.requests<4,'call_limit')
        self.requests+=1
        if not isinstance(args,dict):self.block('invalid_args')
        if name=='list_group':
            g=args.get('group')
            if set(args)!= {'group'} or not isinstance(g,str) or g not in groups:self.block('outside_group')
            e=dict(kind='discover',group=g,repeat=g in self.shown,ack=False)
            self.calls.append(e)
            return e,{'group':g,'functions':groups[g]['tools']}
        if name!='read_record' or set(args)!={'function_name','key'}:self.block('outside_tool')
        f=args['function_name'];key=args['key']
        if not isinstance(f,str) or f not in byname or not isinstance(key,str):self.block('outside_tool')
        if [f,key] not in self.q['allowed']:
            if self.q['id']==3 and f=='cuts_card_v1':self.block('wrong_cut')
            self.block('outside_permission')
        if byname[f] not in self.shown:self.block('not_discovered')
        if self.q['required'][len(self.observed):len(self.observed)+1]!=[[f,key]]:self.block('wrong_path')
        check(key in D['db'][f],'missing_record')
        e=dict(kind='read',fn=f,key=key,ack=False)
        self.calls.append(e)
        return e,{'value':D['db'][f][key]}
    def ack(self,e):
        check(not e['ack'],'duplicate_ack')
        e['ack']=True
        if e['kind']=='discover':self.shown.add(e['group'])
        else:self.observed.append([e['fn'],e['key']])
    def record(self,text):
        self.answers.append(text.strip()==self.q['expected'])
    def result(self):
        missing=sum(x not in self.observed for x in self.q['required'])
        correct=self.answers==[True]
        extra=bool(self.q['id'] in (2,5) and self.requests)
        chain=self.observed==self.q['required'] and all(x['ack'] for x in self.calls)
        return dict(exact=correct,missing=missing,extra=extra,chain=chain,
                    discovery=sum(c['kind']=='discover' for c in self.calls),
                    reads=len(self.observed),requests=self.requests,events=self.calls,violations=self.flags,
                    passed=bool(correct and chain and not extra and not self.flags))
