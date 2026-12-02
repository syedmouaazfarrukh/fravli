"""Private local speech setup preserves unrelated credentials and existing tokens."""
import importlib.util
from pathlib import Path
import stat
import pytest
spec=importlib.util.spec_from_file_location('setup_speech',Path(__file__).resolve().parents[1]/'scripts/setup_speech.py')
setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)


@pytest.mark.parametrize('prefix',['INTERNAL_SPEECH_TOKEN=', ' export INTERNAL_SPEECH_TOKEN = '])
def test_preserves_existing_token_and_budget(tmp_path,prefix):
    p=tmp_path/'.env';p.write_text('DEMO_BUDGET_USD=2\nOPENROUTER_API_KEY=private-placeholder\n'+prefix+'a'*64+'\nENABLE_TRANSCRIPTION=false\n')
    setup.configure(p)
    assert 'INTERNAL_SPEECH_TOKEN='+'a'*64 in p.read_text()
    assert 'DEMO_BUDGET_USD=2\nOPENROUTER_API_KEY=private-placeholder' in p.read_text()
    assert 'ENABLE_TRANSCRIPTION=true' in p.read_text()
    assert stat.S_IMODE(p.stat().st_mode)==0o600


def test_no_symlink_or_duplicate_overwrite(tmp_path):
    p=tmp_path/'.env';p.write_text('INTERNAL_SPEECH_TOKEN='+'a'*64+'\nINTERNAL_SPEECH_TOKEN='+'b'*64+'\n')
    before=p.read_text()
    with pytest.raises(ValueError):setup.configure(p)
    assert p.read_text()==before
    link=tmp_path/'link';link.symlink_to(p)
    with pytest.raises(ValueError):setup.configure(link)
