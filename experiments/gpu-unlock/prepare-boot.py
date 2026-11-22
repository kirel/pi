#!/usr/bin/env python3
"""Run on AI-Lab after package install. Add a one-boot GRUB entry, keep default."""
import re,subprocess
from pathlib import Path
assert subprocess.check_output(['uname','-r'],text=True).strip()=='6.8.0-147-generic'
assert 'gpu_unlock.targets=' not in Path('/proc/cmdline').read_text()
assert 'GRUB_DEFAULT=0' in Path('/etc/default/grub').read_text()
s=Path('/boot/grub/grub.cfg').read_text()
a=s.index("menuentry 'Ubuntu' ");b=s.index('\n}',a)+2
entry=s[a:b]
assert entry.count('\n\tlinux\t')==1 and '/vmlinuz-6.8.0-147-generic ' in entry
entry=re.sub(r"^menuentry .*? \{", "menuentry 'GPU unlock A/B test (one boot)' --id gpu-unlock-ab {",entry,count=1)
entry=re.sub(r'(\n\tlinux\t[^\n]+)',r'\1 gpu_unlock.targets=0000:01:00.0,0000:02:00.0',entry,count=1)
p=Path('/etc/grub.d/42_gpu_unlock_ab')
assert not p.exists(), 'Existing test entry: inspect before proceeding'
p.write_text("#!/bin/sh\ncat <<'GPU_UNLOCK_ENTRY'\n"+entry+"\nGPU_UNLOCK_ENTRY\n");p.chmod(0o755)
subprocess.run(['update-grub'],check=True)
subprocess.run(['grub-script-check','/boot/grub/grub.cfg'],check=True)
s=Path('/boot/grub/grub.cfg').read_text()
assert s.count('gpu_unlock.targets=')==1
# Select only the next boot. The default stays the ordinary Ubuntu entry.
subprocess.run(['grub-reboot','gpu-unlock-ab'],check=True)
print(subprocess.check_output(['grub-editenv','list'],text=True))
