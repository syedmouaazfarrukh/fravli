#!/usr/bin/env python3
"""Enable optional local speech without exposing or replacing existing credentials."""
import os
from pathlib import Path
import re
import secrets
import tempfile


def configure(target):
    if target.is_symlink() or not target.is_file():
        raise ValueError('Run scripts/setup.py first; expected a regular .env file.')
    original=target.read_text()
    token=None
    for line in original.splitlines():
        match=re.match(r'^\s*(?:export\s+)?INTERNAL_SPEECH_TOKEN\s*=\s*(.*?)\s*$',line)
        if match:
            if token is not None:
                raise ValueError('Duplicate speech token declarations; resolve the local configuration first.')
            token=match.group(1)
    if not token:
        token=secrets.token_hex(32)
    if not re.fullmatch(r'[A-Za-z0-9_-]{32,256}',token):
        raise ValueError('Existing speech token is invalid; fix the local configuration first.')
    replacements={'INTERNAL_SPEECH_TOKEN':token,'ENABLE_TRANSCRIPTION':'true'}
    output=[line for line in original.splitlines() if not any(re.match(r'^\s*(?:export\s+)?'+key+r'\s*=',line) for key in replacements)]
    output += [key+'='+value for key,value in replacements.items()]
    fd,name=tempfile.mkstemp(prefix='.env.',suffix='.tmp',dir=target.parent)
    try:
        with os.fdopen(fd,'w') as stream:
            stream.write('\n'.join(output)+'\n');stream.flush();os.fsync(stream.fileno())
        if target.is_symlink() or target.read_text()!=original:
            raise ValueError('Configuration changed; retry after the other edit finishes.')
        os.replace(name,target)
    finally:
        if os.path.exists(name):os.unlink(name)


if __name__=='__main__':
    configure(Path(__file__).resolve().parents[1]/'.env')
    print('Local speech configured privately. Provider keys and spending limits are unchanged.')
    print('Prepare the model, then start the speech profile and recreate media-worker; see documents/17-AUDIO-STORY-ANTHROPIC.md.')
