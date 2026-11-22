"""Run isolated HA-engine checks inside installed HA container; never calls live HA."""
import pathlib,shlex,subprocess
base=pathlib.Path(__file__).parent
cfg=(base/'scripts.json').read_text()
test=(base/'check_offline.py').read_text()
code=("import builtins,io,sys,logging\nlogging.disable(logging.CRITICAL)\n"
      "realopen=builtins.open\n"
      "builtins.open=lambda p,*a,**k: io.StringIO("+repr(cfg)+") if p=='offline.json' else realopen(p,*a,**k)\n"
      "sys.argv=['check','offline.json']\n"+test)
raise SystemExit(subprocess.run([
 'ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no',
 'root@192.168.50.5','docker exec homeassistant python3 -c '+shlex.quote(code)]).returncode)
