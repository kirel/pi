#!/usr/bin/env python3
"""Offline summaries from measured JSONL only; no personal request contents in report."""
import argparse,collections,json,pathlib,statistics,csv
p=argparse.ArgumentParser();p.add_argument('root');a=p.parse_args();R=pathlib.Path(a.root)
def med(v):return statistics.median(v) if v else None
def interval(v):return '—' if not v else f'{med(v):.2f} [{min(v):.2f}–{max(v):.2f}]'
def read(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
groups=collections.defaultdict(list);failures=[]
for f in R.glob('*-raw.jsonl'):
 if 'agent' in f.name:continue
 for row in read(f):
  if row.get('warmup'):continue
  if 'target' not in row:continue
  key=(row['arm'],row.get('sampling','greedy'),row['target'],row['concurrency'],row['think'],row['cache']);groups[key].append(row)
summary=[]
for key,rows in sorted(groups.items()):
 arm,sampling,ctx,c,think,cache=key;results=[r for row in rows for r in row['results']];ok=[r for r in results if r.get('ok')];pre=[];dec=[];hits=[]
 for row in rows:
  m=row.get('metrics_delta',{});own_prompt=sum(r.get('usage',{}).get('prompt_tokens',0) for r in row['results']);own_output=sum(r.get('usage',{}).get('completion_tokens',0) for r in row['results'])
  row['engine_metrics_valid']=not row.get('busy_before') and abs(m.get('vllm:prompt_tokens_total',0)-own_prompt)<=1 and abs(m.get('vllm:generation_tokens_total',0)-own_output)<=2
  if not row['engine_metrics_valid']:continue
  t=m.get('vllm:request_prefill_time_seconds_sum',0);prompt=m.get('vllm:prompt_tokens_total',0);hit=m.get('vllm:prefix_cache_hits_total',0)
  if t>0:pre.append(max(0,prompt-hit)/t)
  t=m.get('vllm:request_decode_time_seconds_sum',0);n=m.get('vllm:generation_tokens_total',0)
  if t>0:dec.append(n/t)
  if prompt>0:hits.append(hit/prompt)
 for r in results:
  if not r.get('ok'):failures.append({'arm':arm,'sampling':sampling,'context':ctx,'C':c,'think':think,'cache':cache,'error':r.get('error_class','no visible content'),'http_status':r.get('http_status')})
 ts=[r['ttft_s'] for r in ok if r.get('ttft_s') is not None];total=[r['elapsed_s'] for r in ok];gpu=[s for row in rows for s in row.get('gpu_samples',[])];cards=[card for s in gpu for card in s['rows'] if card[0] in [0,1]]
 d={'arm':arm,'sampling':sampling,'context_target':ctx,'C':c,'think':think,'cache':cache,'repeats':len(rows),'requests':len(results),'success':len(ok),'truncated':sum(bool(r.get('truncated')) for r in results),'ttft_median_s':med(ts),'ttft_min_s':min(ts) if ts else None,'ttft_max_s':max(ts) if ts else None,'total_median_s':med(total),'engine_request_prefill_tps':med(pre),'engine_request_decode_tps':med(dec),'prefix_hit_fraction':med(hits),'actual_prompt_tokens_min':min((r.get('usage',{}).get('prompt_tokens',0) for r in results),default=0),'actual_prompt_tokens_max':max((r.get('usage',{}).get('prompt_tokens',0) for r in results),default=0),'output_tokens':sum(r.get('usage',{}).get('completion_tokens',0) for r in results),'reasoning_tokens_reported':sum(r.get('usage',{}).get('completion_tokens_details',{}).get('reasoning_tokens',0) for r in results),'non_reasoning_tokens_reported':sum(r.get('usage',{}).get('completion_tokens',0)-r.get('usage',{}).get('completion_tokens_details',{}).get('reasoning_tokens',0) for r in results),'reasoning_chars':sum(r.get('reasoning_chars',0) for r in results),'answer_chars':sum(r.get('answer_chars',0) for r in results),'max_gpu_memory_mib':max((x[1] for x in cards),default=None),'max_power_w':max((x[2] for x in cards),default=None),'max_temp_c':max((x[3] for x in cards),default=None),'stream_tpot_median_ms':med([r['stream_tpot_s']*1000 for r in ok if r.get('stream_tpot_s') is not None]),'preemptions':sum(row.get('metrics_delta',{}).get('vllm:num_preemptions_total',0) for row in rows),'busy_cells':sum(bool(x.get('busy_before')) for x in rows),'invalid_engine_metric_cells':sum(not x['engine_metrics_valid'] for x in rows),'ttft_display':interval(ts)};summary.append(d)
(R/'matrix-summary.json').write_text(json.dumps(summary,indent=2))
if summary:
 with (R/'matrix-summary.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
quality={(r['arm'],r['task'],r['think'],r['rep']):r for r in json.loads((R/'quality-summary.json').read_text())} if (R/'quality-summary.json').exists() else {}
ag=collections.defaultdict(list)
for f in (R/'agent').glob('*-agent-raw.jsonl') if (R/'agent').exists() else []:
 for r in read(f):
  if not r.get('warmup'):
   r['original_pass']=r.get('passed',False)
   q=quality.get((r['arm'],r['task'],r['think'],r['rep']))
   if q is not None:r['passed']=q['verified_pass']
   ag[(r['arm'],r['task'],r['think'])].append(r)
ag_summary=[]
for key,rs in sorted(ag.items()):
 successful=[r for r in rs if r.get('passed')]
 finals=[r['results'][-1]['result'] for r in rs if r.get('results')]
 ag_summary.append({'arm':key[0],'task':key[1],'think':key[2],'repeats':len(rs),'passed':sum(bool(r.get('passed')) for r in rs),'harness_total_s':interval([r['elapsed_s'] for r in rs]),'total_s':interval([sum(t['elapsed_s'] for t in r.get('results',[])) for r in successful if r.get('results')]),'all_runs_total_s':interval([sum(t['elapsed_s'] for t in r.get('results',[])) for r in rs if r.get('results')]),'output_tokens':sum(x.get('output_tokens',0) or 0 for x in finals),'reasoning_tokens':sum(x.get('reasoning_tokens',0) or 0 for x in finals),'non_reasoning_tokens_including_tools':sum((x.get('output_tokens',0) or 0)-(x.get('reasoning_tokens',0) or 0) for x in finals),'max_last_prompt_tokens':max((x.get('last_prompt_tokens',0) or 0 for x in finals),default=0),'failure_reasons':dict(collections.Counter(str(t['result'].get('failure_reason') or t['result'].get('turn_exit_reason')) for r in rs for t in r.get('results',[]) if t['result'].get('completed') is False)),'first_turn_s':interval([r['results'][0]['elapsed_s'] for r in successful if r.get('results')]),'followup_s':interval([r['results'][1]['elapsed_s'] for r in successful if len(r.get('results',[]))>1]),'tool_calls':sum(r.get('tool_calls',0) for r in rs),'invalid_argument_runs':sum(not r.get('valid_tool_arguments',False) for r in rs),'error_classes':dict(collections.Counter(r.get('error_class') for r in rs if r.get('error_class'))),'initial_tools_hashes':sorted(set(r['calls'][0]['tools_sha256'] for r in rs if r.get('calls')))})
(R/'agent-summary.json').write_text(json.dumps(ag_summary,indent=2));(R/'failures.json').write_text(json.dumps(failures,indent=2))
lines=['# Measured benchmark tables','', 'Generated from durable raw JSONL. A table does not imply that all requested phases have finished.','', 'TTFT and total are client wall times; brackets show min–max, not confidence intervals. Prefill/decode rates use the engine request-time Prometheus histogram sums, not pure kernel timing. Prefill counts exclude prefix-hit tokens. C3 rates divide by summed request times; they are not aggregate GPU throughput. Engine rates are suppressed when global counters do not match this cell or the backend was already busy; original baseline 240K has such interference and is repeated separately as baseline-capacity-clean.','', '| Arm | Sampling | Context target | C | Think | Cache | Repeats | OK/requests | TTFT s [range] | Total s | Engine prefill tok/s | Engine decode tok/s |','|---|---|---:|---:|---|---|---:|---:|---|---:|---:|---:|']
for x in summary:
 def fmt(k):return '—' if x[k] is None else f'{x[k]:.2f}'
 lines.append(f"| {x['arm']} | {x['sampling']} | {x['context_target']} | {x['C']} | {x['think']} | {x['cache']} | {x['repeats']} | {x['success']}/{x['requests']} | {x['ttft_display']} | {fmt('total_median_s')} | {fmt('engine_request_prefill_tps')} | {fmt('engine_request_decode_tps')} |")
lines += ['', '## Native Hermes tasks', '', 'Includes Hermes, the normal LiteLLM Responses path, real tool execution, and local tests. Separate sessions and a disposable fixture; no prerecorded tool-result replays.','', '| Arm | Task | Think | Passed/repeats | Successful 2 turns s [range] | First turn s [range] | Follow-up s [range] | Tool calls | Invalid argument runs |','|---|---|---|---:|---|---|---|---:|---:|']
for x in ag_summary:lines.append(f"| {x['arm']} | {x['task']} | {x['think']} | {x['passed']}/{x['repeats']} | {x['total_s']} | {x['first_turn_s']} | {x['followup_s']} | {x['tool_calls']} | {x['invalid_argument_runs']} |")
(R/'tables.md').write_text('\n'.join(lines)+'\n');print('SUMMARY_WRITTEN',len(summary),'matrix groups;',len(ag_summary),'agent groups')
