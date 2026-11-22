import json,random,itertools,pathlib,sys
root=pathlib.Path(sys.argv[1])
gold={}
prompts={
'accounts':('Reconcile payments.jsonl for account LAB. Deduplicate by event id, keeping highest rev; include only settled EUR events. Credits add cents, refunds subtract. Use file tools. Return only JSON object {"net":integer,"count":integer}.','Audit correction: void the largest included credit (ties: smallest event id) and convert every still-eligible settled USD event to EUR using 0.93 EUR per USD, rounding each amount half-up to cents. Return only JSON {"net":integer,"removed":"event id","usd_count":integer}.'),
'schedule':('Use jobs.json to find a minimum-makespan nonpreemptive schedule on resources A and B (one job at a time per resource, integer start >=0). A job starts after all its predecessors finish. Return only JSON {"makespan":integer}.','Maintenance blocks resource A during [3,8). Jobs may end at 3 or start at 8, but may not overlap maintenance. Find an optimal schedule and return only JSON {"makespan":integer,"starts":{"job id":integer,...}} for every job.'),
'policy':('Read policy.json and evaluate every user/project/action. Any matching deny wins; otherwise any matching allow grants; default deny. Subject is a group or "*"; project and action may be "*". Return only JSON {"count":number of granted triples,"deployers":[sorted distinct users with any deploy access]}.','Remove group ops from user u2, then delete rule R3. Relative to the ORIGINAL policy list every changed grant as "user/project/action", sorted. Return only JSON {"lost":[...],"gained":[...]}.'),
'telemetry':('Use samples.jsonl. Deduplicate by (sensor, minute), highest revision wins. State applies from its timestamp until the next sample or window end. A sensor is down only when its state is DOWN. Over [0,60), return only JSON {"both_down":integer minutes,"any_down":integer minutes}.','The clock of sensor B was 3 minutes fast: subtract 3 from ALL its timestamps, clamp negative timestamps to 0 (latest original timestamp wins ties). Across both sensors find the longest continuous interval when at least one was down. Earliest wins ties. Return only JSON {"start":integer,"end":integer,"both_down":integer} for [0,60).')}
for rep in range(10):
 rng=random.Random(51190+rep)
 for task,prompt in prompts.items():
  d=root/f'{task}-{rep}';d.mkdir(parents=True,exist_ok=True)
  def write(name,obj,lines=False):
   (d/name).write_text('\n'.join(map(json.dumps,obj))+'\n' if lines else json.dumps(obj,indent=2))
  if task=='accounts':
   rows=[]
   for i in range(40):
    for rev in range(1,rng.choice([2,3,4])):
     rows.append(dict(id=f'E{i:02}',rev=rev,account=rng.choice(['LAB','LAB','HOME']),currency=rng.choice(['EUR','EUR','USD']),status=rng.choice(['settled','settled','pending']),kind=rng.choice(['credit','credit','refund']),cents=rng.randrange(50,6000)))
   rng.shuffle(rows);write('payments.jsonl',rows,True)
   ded={r['id']:r for r in sorted(rows,key=lambda x:x['rev'])}
   eur,usd=([r for r in ded.values() if (r['account'],r['currency'],r['status'])==('LAB',c,'settled')] for c in ['EUR','USD'])
   sign=lambda r:1 if r['kind']=='credit' else -1
   net=sum(sign(r)*r['cents'] for r in eur);rm=min((r for r in eur if sign(r)==1),key=lambda r:(-r['cents'],r['id']))
   a={'net':net,'count':len(eur)};b={'net':net-rm['cents']+sum(sign(r)*((93*r['cents']+50)//100) for r in usd),'removed':rm['id'],'usd_count':len(usd)}
  if task=='schedule':
   jobs={str(i):dict(resource='AB'[i%2],duration=rng.randrange(2,8),after=[str(j) for j in range(i) if rng.random()<.22]) for i in range(7)}
   write('jobs.json',jobs)
   def optimum(maint):
    best=10000
    for order in itertools.permutations(jobs):
     ends={};avail={'A':0,'B':0}
     for j in order:
      z=jobs[j];deps=z['after'];res=z['resource'];dur=z['duration']
      if any(k not in ends for k in deps):break
      s=max([avail[res]]+[ends[k] for k in deps])
      if maint and res=='A' and s<8 and s+dur>3:s=8
      ends[j]=avail[res]=s+dur
     else:best=min(best,max(ends.values()))
    return best
   a={'makespan':optimum(False)};b={'makespan':optimum(True)}
  if task=='policy':
   projects=['beta','delta','rho'];actions=['read','deploy'];groups={'u0':['dev'],'u1':['ops'],'u2':['ops','qa'],'u3':['qa'],'u4':['dev','ops']}
   rules=[['R0','allow','dev','*','read'],['R1','allow','ops','*','deploy'],['R2','allow','qa','*','read'],['R3','deny','*',rng.choice(projects),'deploy']]
   for i in range(4,14):rules.append([f'R{i}',rng.choice(['allow','deny']),rng.choice(['ops','qa','dev','*']),rng.choice(projects),rng.choice(actions)])
   write('policy.json',dict(projects=projects,actions=actions,groups=groups,rule_columns=['id','effect','subject','project','action'],rules=rules))
   def grants(after):
    result=set()
    for u,p,ac in itertools.product(groups,projects,actions):
     g=set(groups[u]);g.discard('ops') if after and u=='u2' else None
     effects={e for i,e,s,x,y in rules if not(after and i=='R3') and (s=='*' or s in g) and x in ('*',p) and y in ('*',ac)}
     if effects=={'allow'}:result.add('/'.join([u,p,ac]))
    return result
   old,new=grants(False),grants(True);a={'count':len(old),'deployers':sorted({x.split('/')[0] for x in old if x.endswith('/deploy')})};b={'lost':sorted(old-new),'gained':sorted(new-old)}
  if task=='telemetry':
   rows=[]
   for s in ['A','B']:
    for t in [0]+sorted(rng.sample(range(1,58),10)):
     for rev in range(1,rng.choice([2,3,4])):
      rows.append(dict(sensor=s,minute=t,rev=rev,state=rng.choice(['UP','DOWN'])))
   rng.shuffle(rows);write('samples.jsonl',rows,True)
   def intervals(shift):
    counts=[]
    for t in range(60):
     counts.append(sum(max((r for r in rows if r['sensor']==s and max(0,r['minute']-(shift if s=='B' else 0))<=t),key=lambda r:(r['minute'],r['rev']))['state']=='DOWN' for s in 'AB'))
    return counts
   c=intervals(0);a={'both_down':c.count(2),'any_down':sum(x>0 for x in c)}
   c=intervals(3);runs=[list(gr) for key,gr in itertools.groupby(range(60),key=lambda t:c[t]>0) if key];run=max(runs,key=len);b={'start':run[0],'end':run[-1]+1,'both_down':c.count(2)}
  gold[f'{task}-{rep}']=[a,b]
(root.parent/'gold.json').write_text(json.dumps(gold))
(root.parent/'tasks.json').write_text(json.dumps(prompts))
