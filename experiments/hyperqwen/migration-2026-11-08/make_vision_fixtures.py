"""Use Pillow already installed in production vLLM to render ordinary antialiased text."""
import subprocess,pathlib,json,base64
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');d=R/'hqmigrate-vision';d.mkdir(exist_ok=True)
code='''from PIL import Image,ImageDraw,ImageFont
import io,json,base64
out={}
for code,left,right in [('583194','red','blue'),('271828','green','orange'),('314159','purple','yellow')]:
 im=Image.new('RGB',(512,256),'white');draw=ImageDraw.Draw(im);font=ImageFont.load_default(size=48)
 draw.text((90,28),'CODE '+code,fill='black',font=ImageFont.load_default(size=38))
 draw.rectangle((65,145,155,220),fill=left);draw.rectangle((355,145,445,220),fill=right)
 buf=io.BytesIO();im.save(buf,format='PNG');out[code]=base64.b64encode(buf.getvalue()).decode()
print(json.dumps(out))'''
p=subprocess.run(['docker','exec','-i','Qwen3.8-27B-Instruct-AutoRound-vLLM','python3','-'],input=code,capture_output=True,text=True,check=True)
for name,data in json.loads(p.stdout).items():(d/(name+'.png')).write_bytes(base64.b64decode(data))
print('STANDARD_TEXT_FIXTURES_READY')
