#!/usr/bin/env python3
"""Store an Anthropic key locally without echo, shell arguments, or network calls."""
import getpass
import os
from pathlib import Path
import re
import sys
import tempfile
import warnings

ROOT = Path(__file__).resolve().parents[1]
ASSIGNMENT = re.compile(r'^\s*(?:export\s+)?ANTHROPIC_API_KEY\s*=')


def save_key(target: Path, key: str):
    # Restrict dotenv metacharacters as well as accidental pasted whitespace.
    if not re.fullmatch(r'[A-Za-z0-9_-]{20,256}', key):
        raise ValueError('Invalid key format; enter only the API key.')
    if target.is_symlink() or not target.is_file():
        raise ValueError('Expected a regular .env file; run scripts/setup.py first.')
    original = target.read_text()
    lines = original.splitlines(keepends=True)
    replacement = 'ANTHROPIC_API_KEY=' + key + '\n'
    found = False
    output = []
    for line in lines:
        if ASSIGNMENT.match(line):
            if not found:
                output.append(replacement)
                found = True
        else:
            output.append(line)
    if not found:
        if output and not output[-1].endswith('\n'):
            output[-1] += '\n'
        output.append(replacement)
    # A private, same-directory temporary file makes replacement atomic.
    fd, name = tempfile.mkstemp(prefix='.env.', suffix='.tmp', dir=target.parent)
    try:
        with os.fdopen(fd, 'w') as file:
            file.write(''.join(output))
            file.flush()
            os.fsync(file.fileno())
        if target.is_symlink() or target.read_text() != original:
            raise ValueError('.env changed during setup; rerun after the other edit finishes.')
        os.replace(name, target)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def main():
    if len(sys.argv) != 1 or not sys.stdin.isatty():
        print('Run python3 scripts/connect_anthropic.py in your terminal. Do not pass a key as an argument.')
        return 2
    try:
        # getpass otherwise falls back to echoing when terminal control fails.
        with warnings.catch_warnings():
            warnings.simplefilter('error', getpass.GetPassWarning)
            key = getpass.getpass('Anthropic API key (hidden): ')
        save_key(ROOT / '.env', key)
    except (ValueError, OSError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        print('Key not saved. Check the key format, terminal access and existing .env file; no secret was printed.')
        return 1
    print('Key saved to private .env (0600). Other settings and running containers are unchanged.')
    print('Saving the key does not enable calls or restart containers. The operator must validate pricing and configure the connection.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
