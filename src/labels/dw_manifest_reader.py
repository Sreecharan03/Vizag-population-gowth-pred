"""Read-only, exact-version, latched three-object manifest transport."""
import hashlib
from urllib.parse import parse_qs, unquote, urlsplit

ENDPOINT = 'https://s3.us-east-005.backblazeb2.com'
BUCKET = 'satilliate-images'


class ManifestReader:
    def __init__(self, client, specs):
        if (len(specs) != 3 or sum(s['bytes'] for s in specs) != 11844
                or len({s['key'] for s in specs}) != 3):
            raise ValueError('Exact three-manifest scope required')
        self.client = client
        self.specs = {s['key']: s for s in specs}
        self.used, self.sdk_sent, self.wire_sent = set(), set(), set()
        self.active = None
        self.failed = False
        self.accounting = dict(head_attempts=0, get_attempts=0, reserved_get_bytes=0,
                               verified_bytes=0, operation_errors=0, denied_operations=0)

    def deny(self, message):
        self.failed = True
        self.accounting['denied_operations'] += 1
        raise PermissionError(message)

    def reserve(self, name, params):
        key = params.get('Key')
        spec = self.specs.get(key)
        token = (name, key)
        if (self.failed or name not in ('HeadObject', 'GetObject') or spec is None
                or params != dict(Bucket=BUCKET, Key=key, VersionId=spec['version_id'])
                or token in self.used
                or (name == 'GetObject' and ('HeadObject', key) not in self.used)):
            self.deny('Unapproved operation, parameters, version or reread')
        self.used.add(token)
        self.active = token
        self.accounting['head_attempts' if name == 'HeadObject' else 'get_attempts'] += 1
        if name == 'GetObject':
            self.accounting['reserved_get_bytes'] += spec['bytes']
        if (self.accounting['head_attempts'] > 3 or self.accounting['get_attempts'] > 3
                or self.accounting['reserved_get_bytes'] > 11844):
            self.deny('Manifest request/byte budget exceeded')

    def sdk_guard(self, model, params, **kwargs):
        token = (model.name, params.get('Key'))
        spec = self.specs.get(params.get('Key'))
        if (self.failed or token != self.active or token in self.sdk_sent or spec is None
                or params != dict(Bucket=BUCKET, Key=spec['key'], VersionId=spec['version_id'])):
            self.deny('Unreserved or repeated SDK operation')
        self.sdk_sent.add(token)

    def wire_guard(self, request, **kwargs):
        if self.failed or self.active is None or self.active not in self.sdk_sent:
            self.deny('Unreserved wire request')
        name, key = self.active
        url = urlsplit(request.url)
        method = 'HEAD' if name == 'HeadObject' else 'GET'
        if (self.active in self.wire_sent or request.method != method
                or url.scheme != 'https' or url.netloc != 's3.us-east-005.backblazeb2.com'
                or unquote(url.path) != f'/{BUCKET}/{key}' or url.fragment
                or parse_qs(url.query, keep_blank_values=True) != {'versionId': [self.specs[key]['version_id']]}):
            self.deny('Redirect, retry, URL or HTTP operation refused')
        self.wire_sent.add(self.active)

    def attach(self):
        if self.client.meta.endpoint_url != ENDPOINT:
            self.deny('Wrong B2 endpoint')
        self.client.meta.events.register('before-parameter-build.s3', self.sdk_guard)
        self.client.meta.events.register('before-send.s3', self.wire_guard)

    @staticmethod
    def validate_response(response, spec):
        if (type(response.get('ContentLength')) is not int
                or response['ContentLength'] != spec['bytes']
                or response.get('VersionId') != spec['version_id']
                or response.get('ResponseMetadata', {}).get('HTTPStatusCode') != 200):
            raise ValueError('Manifest HTTP response identity mismatch')
        observed_hash = response.get('Metadata', {}).get('sha256')
        if observed_hash is not None and observed_hash != spec['sha256']:
            raise ValueError('Manifest response metadata hash differs from pin')

    def read(self, spec):
        response = None
        try:
            if spec != self.specs.get(spec.get('key')):
                self.deny('Caller manifest identity differs from frozen scope')
            params = dict(Bucket=BUCKET, Key=spec['key'], VersionId=spec['version_id'])
            self.reserve('HeadObject', params)
            self.validate_response(self.client.head_object(**params), spec)
            self.reserve('GetObject', params)
            response = self.client.get_object(**params)
            self.validate_response(response, spec)
            body = response['Body'].read(spec['bytes'])
            if len(body) != spec['bytes'] or hashlib.sha256(body).hexdigest() != spec['sha256']:
                raise ValueError('Manifest payload size/hash mismatch')
            self.accounting['verified_bytes'] += len(body)
            return body
        except Exception:
            self.failed = True
            self.accounting['operation_errors'] += 1
            raise
        finally:
            if response is not None:
                response['Body'].close()
