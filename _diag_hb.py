# -*- coding: utf-8 -*-
import subprocess as sp
out = sp.check_output(['wmic','process','where',"name='python.exe'",'get','commandline'],
                      text=True, stderr=sp.DEVNULL)
for line in out.splitlines():
    if '_enrich' in line:
        print(line[:150])
