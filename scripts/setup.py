#!/usr/bin/env python3
"""Create private local configuration without replacing existing settings."""
import os
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
target = root / '.env'
keys = {'POSTGRES_PASSWORD','PRODUCT_DB_PASSWORD','WORKFLOW_DB_PASSWORD',
        'INTERNAL_API_TOKEN','INTERNAL_ORCHESTRATOR_TOKEN','INTERNAL_AI_TOKEN','INTERNAL_SPEECH_TOKEN','MEDIA_SIGNING_KEY'}
if target.exists():
    print('.env already exists; preserved without reading or printing its secrets.')
else:
    lines=[]
    for line in (root/'.env.example').read_text().splitlines():
        key=line.split('=',1)[0]
        lines.append(key+'='+secrets.token_hex(32) if key in keys else line)
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as file:
        file.write('\n'.join(lines)+'\n')
    print('Created .env with fresh private credentials. Live inference is disabled.')
print('Next: docker compose -p fravli up -d --build --wait db media-store')
print('Then: docker compose -p fravli run --rm --build migrate')
print('Then: docker compose -p fravli up -d --build --wait')
