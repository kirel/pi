"""Scoped permanent-migration rollback, usable by an independent stale-heartbeat watchdog."""
import copy,json,pathlib,subprocess,sys,time,os,fcntl,urllib.request
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');N='Qwen3.8-27B-Instruct-AutoRound-vLLM'
def restored_fields(swap,gateway,old_swap,old_gateway):
    swap,gateway=copy.deepcopy(swap),copy.deepcopy(gateway)
    for field in ['cmd','cmdStop']:swap['models'][N][field]=old_swap['models'][N][field]
    old={x['model_name']:x for x in old_gateway['model_list']}
    for item in gateway['model_list']:
        if item['model_name'] not in [N,N+'-nothink']:continue
        original=old[item['model_name']]
        for dest,key in [(item['litellm_params'],'use_chat_completions_api')]:
            if key in original['litellm_params']:dest[key]=original['litellm_params'][key]
            else:dest.pop(key,None)
        for key in ['context_window','max_context_tokens','max_input_tokens']:
            if key in original.get('model_info',{}):item['model_info'][key]=original['model_info'][key]
            else:item.get('model_info',{}).pop(key,None)
    return swap,gateway

def restore():
    import yaml
    lock=(R/'permanent-restore.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
    paths=[pathlib.Path('/home/daniel/config/llama-swap/config.yaml'),pathlib.Path('/home/daniel/config/litellm/config.yaml')]
    old=[yaml.safe_load((R/n).read_bytes()) for n in ['config.yaml.before.private','litellm.yaml.before.private']]
    live=[yaml.safe_load(p.read_bytes()) for p in paths];desired=restored_fields(*live,*old)
    for i in [1,0]:
        if live[i]==desired[i]:continue
        data=yaml.safe_dump(desired[i],sort_keys=False,width=1000).encode();fd=os.open(paths[i],os.O_WRONLY)
        try:assert os.write(fd,data)==len(data);os.ftruncate(fd,len(data));os.fsync(fd)
        finally:os.close(fd)
    subprocess.run(['docker','restart','litellm-proxy-container'],check=True,capture_output=True)
    # The manager watch reload and shutdown are bounded; warm unchanged residents first.
    time.sleep(10)
    for model in ['qwen3-embedding','whisper-large-v3-turbo-q8-crispasr','qwen3-tts']:
        with urllib.request.urlopen('http://127.0.0.1:9292/upstream/'+model+'/health',timeout=300) as p:assert p.status==200
    payload={'model':N,'messages':[{'role':'user','content':'Reply exactly READY.'}],'max_tokens':16,'temperature':0,'chat_template_kwargs':{'enable_thinking':False}}
    req=urllib.request.Request('http://127.0.0.1:9292/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=900) as p:d=json.load(p)
    expected=json.loads((R/'production-inspect.private.json').read_text());actual=json.loads(subprocess.check_output(['docker','inspect',N]))[0];assert actual['Image']==expected['Image'] and actual['Config']['Cmd']==expected['Config']['Cmd']
    (R/'permanent-rollback-verification.json').write_text(json.dumps({'image_matches':True,'args_match':True,'usage':d.get('usage'),'time':time.time()}));(R/'permanent-restore-needed').unlink(missing_ok=True);(R/'STATE').write_text('ROLLED_BACK\n');print('PRODUCTION_ROLLED_BACK',flush=True)

if __name__=='__main__':
    if '--watchdog' in sys.argv:
        while not (R/'permanent-watchdog-stop').exists():
            if (R/'permanent-restore-needed').exists() and time.time()-(R/'heartbeat').stat().st_mtime>600:
                try:restore()
                except Exception as e:(R/'rollback-error.json').write_text(json.dumps({'error_class':type(e).__name__,'time':time.time()}))
            time.sleep(15)
    else:
        try:restore()
        except Exception as e:print('ROLLBACK_FAILED',type(e).__name__,flush=True);sys.exit(1)
