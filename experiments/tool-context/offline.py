"""Local, first-request only. No UI, online model or user tool servers."""
from pathlib import Path
import os,sys,tempfile,subprocess as sp,http.server,json,threading,queue
from profiles import initial_tools
root=Path(__file__).resolve().parent
import shutil
import tiktoken
tok=tiktoken.get_encoding('o200k_base')
def nt(x):return len(tok.encode_ordinary(x))
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
domains={'catalog':'馆藏检索、借阅记录与书号查询，只读。','parcels':'包裹进度、快递网点和寄送状态，只读。','weather':'天气预报、逐小时温度和风力，只读。','venues':'场馆开放时间、地址和无障碍设施，只读。'}
ops=['lookup','search','history','details','availability','recent']
def toolset(kind):
    result=[]
    for tag,desc in domains.items():
        fs=[]
        for op in ops:
            tool={'type':'function','name':tag+'_'+op,'description':desc+' Operation '+op+'. Use an exact code or a literal query string. Do not submit any personal information. This operation only returns matching public records. The cursor is optional and may be used to request the next page from the same query.',
                 'inputSchema':{'type':'object','additionalProperties':False,'properties':{'query':{'type':'string','description':'Record code or exact query text.'},'limit':{'type':'integer','minimum':1,'maximum':20,'description':'Maximum number of results.'},'cursor':{'type':'string','description':'Optional cursor from the previous result.'}},'required':['query']},'deferLoading':False}
            fs.append(tool)
        result.append({'type':'namespace','name':tag,'description':desc,'tools':fs})
    eager={(g['name'],f['name']) for g in result for f in g['tools'] if kind in ('all','again') or (kind=='mixed' and f['name'].endswith('_lookup'))}
    return initial_tools(result,eager=eager)
def count(x):
    parts=[t.get('text','') for msg in x.get('input',[]) if msg['type']=='message' for t in msg.get('content',[])]
    if x.get('instructions'):parts.append(x['instructions'])
    tools=list(x.get('tools',[]))
    for m in x.get('input',[]):
        if m['type']=='additional_tools':tools.extend(m['tools'])
    s='\n'.join(parts)+'\n'+dump(tools)
    return dict(text=sum(map(nt,parts)),schema=nt(dump(tools)),total=sum(map(nt,parts))+nt(dump(tools)),
        descriptions=s.count('This operation only returns'),names=sum((k+'_'+f in s) for k in domains for f in ops),
        titles=sum(desc in s for desc in domains.values()),discover='ALL_TOOLS' in s or 'tool_search' in s,
        shell='exec_command' in s,tools_count=len(tools))
class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            obj=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            if 'offlinecheck17' in dump(obj.get('input',[])):self.server.hits.put(count(obj))
        except Exception:pass
        self.send_response(400);self.send_header('Content-Type','application/json');self.end_headers()
        self.wfile.write(b'{"error":{"message":"offline_fixture_complete","type":"invalid_request_error"}}')
    def log_message(self,*a):pass
def main():
    exe=os.environ.get('CODEX_EXE') or shutil.which('codex.exe') or shutil.which('codex')
    if not exe:raise SystemExit('Set CODEX_EXE to the native Codex CLI executable')
    with tempfile.TemporaryDirectory(dir=root) as tmp,http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
        srv.hits=queue.Queue()
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        h=Path(tmp)/'codex-local';cwd=Path(tmp)/'repo';cwd.mkdir();h.mkdir()
        env={k:v for k,v in os.environ.items() if k.lower() in ('path','systemroot','windir','tmp','temp','pathext','comspec','localappdata','appdata','programfiles','programfiles(x86)','userprofile')}
        env['CODEX_HOME']=str(h)
        (h/'config.toml').write_text(f'''model="gpt-6.3-astra"
model_provider="offlineonly"
[model_providers.offlineonly]
name="offline"
base_url="http://127.0.0.1:{srv.server_port}/v1"
wire_api="responses"
request_max_retries=0
stream_max_retries=0
[features]
memories=false
[memories]
use_memories=false
generate_memories=false
''',encoding='utf8')
        proc=sp.Popen([str(exe),'app-server'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,cwd=cwd,env=env,encoding='utf8',creationflags=getattr(sp,'CREATE_NO_WINDOW',0))
        q=queue.Queue()
        def read():
            for line in proc.stdout:
                try:q.put(json.loads(line))
                except ValueError:pass
        threading.Thread(target=read,daemon=True).start()
        def call(i,method,**data):
            proc.stdin.write(dump(dict(id=i,method=method,params=data))+'\n');proc.stdin.flush()
            while True:
                x=q.get(timeout=12)
                if x.get('id')==i:
                    if 'error' in x:raise ValueError(i,x['error']['code'])
                    return x['result']
        stats={}
        try:
            call(1,'initialize',clientInfo=dict(name='synthetic_test',version='1.0'),capabilities=dict(experimentalApi=True))
            for j,mode in enumerate(['empty','all','group','mixed','again']):
                t=call(10+j*2,'thread/start',cwd=str(cwd),ephemeral=True,dynamicTools=[] if mode=='empty' else toolset(mode))['thread']['id']
                call(11+j*2,'turn/start',threadId=t,input=[dict(type='text',text='offlinecheck17')],effort='xhigh')
                stats[mode]=srv.hits.get(timeout=12)
                print(mode,stats[mode],flush=True)
                while True:
                    event=q.get(timeout=12)
                    if event.get('method')=='turn/completed' and event.get('params',{}).get('threadId')==t:break
            assert stats['all']==stats['again']
            assert all(stats[m]['titles']==4 for m in ('all','mixed','group'))
            assert [stats[m]['descriptions'] for m in ('all','mixed','group')]==[24,4,0]
            print('Estimated incremental tokens:',{m:stats[m]['total']-stats['empty']['total'] for m in ('all','mixed','group')})
        finally:
            proc.stdin.close()
            try:proc.wait(4)
            except sp.TimeoutExpired:proc.terminate();proc.wait()
            srv.shutdown()
if __name__=='__main__':main()
