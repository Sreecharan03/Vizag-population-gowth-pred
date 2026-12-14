import copy
import pytest

from src.utils.clay_preflight_control import pack_preflight, validate_bundle, publish_bundle, make_client


def fixture():
    return pack_preflight({'status': 'p1_metadata_complete_primary_ranges_only',
        'source_lock': {'bucket': 'synthetic'}, 'range_plan': [{'key': 'synthetic'}],
        'b2_writes': 0}, {'code_sha256': 'a'*64})


def test_bundle_create_only_and_transport_hash(tmp_path):
    bundle = fixture(); target = tmp_path/'new'
    publish_bundle(target, bundle)
    assert {p.name for p in target.iterdir()} == {'source-lock.json', 'range-plan.json', 'receipt.json'}
    assert (target/'receipt.json').read_bytes() == validate_bundle(bundle)['receipt.json']
    with pytest.raises(FileExistsError): publish_bundle(target, bundle)


@pytest.mark.parametrize('fault', ['name', 'hash', 'size', 'encoding', 'receipt_cap'])
def test_bundle_rejected_before_output_creation(tmp_path, fault):
    bundle = copy.deepcopy(fixture()); target = tmp_path/'absent'
    if fault == 'name': bundle['files']['../escape.json'] = bundle['files'].pop('range-plan.json')
    if fault == 'hash': bundle['receipt']['artifacts']['range-plan.json']['sha256'] = '0'*64
    if fault == 'size': bundle['receipt']['artifacts']['range-plan.json']['bytes'] += 1
    if fault == 'encoding': bundle['files']['range-plan.json'] = '!!'
    if fault == 'receipt_cap': bundle['receipt']['oversize'] = 'x'*2097152
    with pytest.raises((ValueError, TypeError)): publish_bundle(target, bundle)
    assert not target.exists()


def test_no_retry_explicit_endpoint_and_no_credential_fallback():
    from botocore.config import Config
    captured = {}
    def factory(service, **kwargs): captured.update(service=service, **kwargs); return 'client'
    assert make_client(factory, Config, key_id='synthetic', application_key='synthetic') == 'client'
    assert captured['config'].retries['total_max_attempts'] == 1
    assert captured['config'].proxies == {}
    assert captured['endpoint_url'] == 'https://s3.us-east-005.backblazeb2.com'
    with pytest.raises(PermissionError): make_client(factory, Config, key_id='', application_key='')


def test_boto_client_construction_with_dummy_credentials_is_offline():
    import boto3
    from botocore.config import Config
    client = make_client(boto3.client, Config, key_id='synthetic', application_key='synthetic')
    assert client.meta.config.retries['total_max_attempts'] == 1
    assert client.meta.endpoint_url == 'https://s3.us-east-005.backblazeb2.com'
    client.close()
