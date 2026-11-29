#!/usr/bin/env python3
"""Generate a tiny owned fixture clip. Requires FFmpeg; no inference or remote media."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
destination=root/'apps/studio/public/demo.mp4'
destination.parent.mkdir(parents=True,exist_ok=True)
subprocess.run([
    'ffmpeg','-hide_banner','-loglevel','error','-y',
    '-f','lavfi','-i','color=c=0xE7F6EE:s=360x640:r=24:d=6',
    '-vf',"drawbox=x=30:y=40:w=300:h=560:color=0x17211D:t=3,drawbox=x=60:y=160:w=240:h=290:color=0x0B6B50:t=fill,drawbox=x=85:y=185:w=190:h=240:color=0xF7F8F7:t=fill,drawbox=x=130:y=270:w=100:h=60:color=0x25BA8B:t=fill:enable='lt(t,3)',drawbox=x=130:y=350:w=100:h=60:color=0x25BA8B:t=fill:enable='gte(t,3)',drawbox=x=80:y=500:w=200:h=8:color=0x17211D:t=fill,drawbox=x=110:y=525:w=140:h=5:color=0x6A7770:t=fill",
    '-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(destination)
],check=True)
print('Created owned six-second geometric sample:',destination.relative_to(root))
