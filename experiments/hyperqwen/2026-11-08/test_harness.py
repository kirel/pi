"""Offline parser checks, including speculative multi-token SSE chunks and failure privacy."""
import ast,io,json,pathlib,types,urllib.error
s=ast.parse(pathlib.Path(__file__).with_name('bench.py').read_text());fn=next(x for x in s.body if isinstance(x,ast.FunctionDef) and x.name=='generate')
events=[{'choices':[{'delta':{'reasoning_content':'think'}}]},{'choices':[{'delta':{'content':'583194'},'finish_reason':'length'}]},{'choices':[],'usage':{'prompt_tokens':4096,'completion_tokens':4}}]
body=b''.join(b'data: '+json.dumps(x).encode()+b'\n\n' for x in events)+b'data: [DONE]\n'
ticks=iter([1,3,5,6]);g={'json':json,'time':types.SimpleNamespace(monotonic=lambda:next(ticks)),'A':types.SimpleNamespace(sampling='greedy'),'MODEL':'test','TOOLS':[],'hashed':lambda x:'hash','call':lambda *a,**k:io.BytesIO(body)}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'<test>','exec'),g);r=g['generate']([],True,1,4)
assert r['ok'] and r['ttft_s']==2 and r['elapsed_s']==5 and r['truncated']
assert r['answer']=='583194' and r['reasoning']=='think' and r['stream_chunks']==2
# No completion usage must be a failed measurement.
g['call']=lambda *a,**k:io.BytesIO(b'data: [DONE]\n');g['time']=types.SimpleNamespace(monotonic=lambda:1)
assert not g['generate']([],False,1,4)['ok']
def fail(*a,**k):raise urllib.error.HTTPError('private',400,'secret must not escape',{},None)
g['call']=fail;r=g['generate']([],False,1,4);assert r['http_status']==400 and 'secret' not in json.dumps(r)
print('PASS: SSE reasoning/answer, truncation, missing usage, sanitized HTTP failure')

# The native catalog remains present, but denied tools never reach their handlers.
a=ast.parse(pathlib.Path(__file__).with_name('agent_bench.py').read_text())
f=next(x for x in a.body if isinstance(x,ast.FunctionDef) and x.name=='restricted_dispatch')
g={'ALLOWED':{'terminal','read_file'},'_dispatch':lambda agent,state,ref,**kw:kw}
exec(compile(ast.Module(body=[f],type_ignores=[]),'<guard>','exec'),g)
assert g['restricted_dispatch'](None,None,types.SimpleNamespace(name='external_write'))['scope_block']
assert 'scope_block' not in g['restricted_dispatch'](None,None,types.SimpleNamespace(name='terminal'))
print('PASS: denied tools are blocked before real execution; native terminal retains real execution')
import tempfile,subprocess,sys
with tempfile.TemporaryDirectory() as tmp:
 r=pathlib.Path(tmp);sample={'arm':'unit-test','target':100,'rep':0,'think':False,'concurrency':1,'cache':'reuse','ok':True,'results':[{'ok':True,'ttft_s':.3,'elapsed_s':1,'usage':{'prompt_tokens':100,'completion_tokens':100}}],'metrics_delta':{'vllm:prompt_tokens_total':100,'vllm:prefix_cache_hits_total':40,'vllm:request_prefill_time_seconds_sum':.2,'vllm:generation_tokens_total':100,'vllm:request_decode_time_seconds_sum':.5}}
 (r/'unit-raw.jsonl').write_text(json.dumps(sample)+'\n')
 subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('summarize.py')),tmp],check=True,capture_output=True)
 summary=json.loads((r/'matrix-summary.json').read_text())[0]
 assert summary['engine_request_prefill_tps']==300 and summary['engine_request_decode_tps']==200
 assert summary['prefix_hit_fraction']==.4 and summary['success']==1
print('PASS: summary subtracts cached tokens and keeps engine timing separate from client TTFT')
