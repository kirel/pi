"""Paired baseline check of the exact synthetic images that failed candidate OCR."""
import ast,pathlib,struct,zlib,json,urllib.request,base64,time
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');s=ast.parse((R/'qualification.py').read_text());nodes=[n for n in s.body if (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ['DIGITS','COLORS','vision_schema'] for t in n.targets)) or isinstance(n,ast.FunctionDef) and n.name=='png'];g={'struct':struct,'zlib':zlib,'pathlib':pathlib,'__file__':str(R/'qualification.py')};exec(compile(ast.Module(body=nodes,type_ignores=[]),'fixture','exec'),g);rows=[]
for i,(code,left,right) in enumerate([('583194','red','blue'),('271828','green','orange'),('314159','purple','yellow')]):
 image=g['png'](code,left,right);uri='data:image/png;base64,'+base64.b64encode(image).decode();prompt='Read the six-digit number at the top of this image. Identify the color of the LEFT and RIGHT rectangular patches. Return code, left and right; use lowercase English color names.'
 body={'model':'Qwen3.8-27B-Instruct-AutoRound-vLLM','messages':[{'role':'user','content':[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':uri}}]}],'max_tokens':512,'temperature':0,'seed':20261108+i,'chat_template_kwargs':{'enable_thinking':False},'response_format':{'type':'json_schema','json_schema':{'name':'vision_probe','strict':True,'schema':g['vision_schema']}}};t=time.monotonic()
 try:
  with urllib.request.urlopen(urllib.request.Request('http://172.24.0.2:5801/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}),timeout=180) as p:d=json.load(p)
  answer=json.loads(d['choices'][0]['message']['content']);rows.append({'passed':answer=={'code':code,'left':left,'right':right},'expected':{'code':code,'left':left,'right':right},'answer':answer,'usage':d.get('usage'),'elapsed_s':time.monotonic()-t})
 except Exception as e:rows.append({'passed':False,'error_class':type(e).__name__})
(R/'baseline-vision-paired.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows))
