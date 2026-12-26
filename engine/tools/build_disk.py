#!/usr/bin/env python3
"""build_disk.py program title out.adf: a bootable AmigaDOS (OFS) disk."""
import os, subprocess, sys, tempfile
program, title, out = sys.argv[1:4]
if os.path.exists(out): os.remove(out)
name = os.path.basename(program)
with tempfile.NamedTemporaryFile('w', newline='\n') as startup:
    startup.write(name + '\n'); startup.flush()
    subprocess.run(['xdftool', out, 'create', '+', 'format', title, 'ofs', '+', 'boot', 'install', 'boot1x',
                    '+', 'makedir', 's', '+', 'write', startup.name, 's/startup-sequence',
                    '+', 'write', program, name], check=True)
