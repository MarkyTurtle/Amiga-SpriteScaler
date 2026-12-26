#!/usr/bin/env python3
"""build_disk.py program filesdir out.adf: a bootable AmigaDOS (OFS) disk."""
import os, subprocess, sys
program, files, out = sys.argv[1:4]
if os.path.exists(out): os.remove(out)
cmd = ['xdftool', out, 'create', '+', 'format', 'SpriteScaler', 'ofs', '+', 'boot', 'install', 'boot1x',
       '+', 'makedir', 's', '+', 'write', os.path.join(files, 's/startup-sequence'), 's/startup-sequence',
       '+', 'write', program, 'scaler']
subprocess.run(cmd, check=True)
