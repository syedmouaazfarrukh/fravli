"""Deletion must revoke access even when physical cleanup needs a retry."""
import pytest
from fastapi.testclient import TestClient
from fravli import media_store
from fravli.common import capability, uid


def test_failed_physical_deletion_stays_tombstoned_and_can_retry(tmp_path,monkeypatch):
    monkeypatch.setenv('MEDIA_SIGNING_KEY','d'*64)
    monkeypatch.setattr(media_store,'ROOT',tmp_path)
    asset=uid()
    folder=tmp_path/asset;folder.mkdir();(folder/'source.bin').write_bytes(b'owned synthetic media')
    headers={'Authorization':'Bearer '+capability(asset,('delete',))}
    with TestClient(media_store.app) as client:
        with monkeypatch.context() as patch:
            def fail_delete(_):
                raise PermissionError('simulated filesystem cleanup failure')
            patch.setattr(media_store.shutil,'rmtree',fail_delete)
            response=client.delete('/v1/assets/'+asset,headers=headers)
            assert response.status_code==503
        assert (tmp_path/'.tombstones'/asset).exists()
        read=client.get('/v1/objects/'+asset+'/source.bin',headers={'Authorization':'Bearer '+capability(asset,('read',))})
        assert read.status_code==410
        retry=client.delete('/v1/assets/'+asset,headers=headers)
        assert retry.status_code==200 and not folder.exists()
