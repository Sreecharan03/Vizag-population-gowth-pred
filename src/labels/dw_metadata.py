"""Bounded D2 metadata matching. No pixel methods, B2, exports or fitting."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import re
import time
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

from src.labels.dynamic_world import selected_scene_identity
from src.utils.label_diagnosis_control import digest, encode

PROJECT = 'vizag-geoai-ee-20261112'
COLLECTION = 'GOOGLE/DYNAMICWORLD/V1'
PROPERTIES = ['system:index', 'system:time_start', 'dynamicworld_algorithm_version', 'qa_algorithm_version']
CONNECT_TIMEOUT_SECONDS = 15
BOOTSTRAP_READ_TIMEOUT_SECONDS = 45
VALUE_READ_TIMEOUT_SECONDS = 120
TOKEN_URL = 'https://oauth2.googleapis.com/token'
BASE = 'https://earthengine.googleapis.com'
VALUE_URL = BASE+'/v1/projects/'+PROJECT+'/value:compute'
ALGORITHMS_PATH = '/v1/projects/'+PROJECT+'/algorithms'
METADATA_FUNCTIONS = {'ImageCollection.load', 'Collection.filter', 'Collection.limit',
    'Collection.reduceColumns', 'Reducer.toList', 'Dictionary.get',
    'Filter.greaterThanOrEquals', 'Filter.lessThan', 'Filter.stringStartsWith',
    'Filter.stringEndsWith', 'Filter.dateRangeContains', 'DateRange', 'Date', 'Filter.and'}


def expression_functions(node):
    names = set()
    if isinstance(node, dict):
        if 'functionName' in node: names.add(node['functionName'])
        for value in node.values(): names.update(expression_functions(value))
    elif isinstance(node, list):
        for value in node: names.update(expression_functions(value))
    return names


def validate_policy(config, approved):
    monthly = config.get('partition_mode') == 'calendar_month'
    required = dict(project=PROJECT, collection=COLLECTION, epochs=[2020, 2022, 2024],
        tile='44QQE', maximum_value_attempts=9 if monthly else 27, candidate_limit=8, seasonal_limit=128,
        candidate_return_limit=9, seasonal_return_limit=129, maximum_returned_rows=603,
        maximum_output_bytes=2097152, maximum_receipt_bytes=1048576, runtime='modal',
        python='3.12', cpu=2, memory_mib=4096, timeout_seconds=600, retries=0, create_only=True,
        connect_timeout_seconds=CONNECT_TIMEOUT_SECONDS,
        bootstrap_read_timeout_seconds=BOOTSTRAP_READ_TIMEOUT_SECONDS,
        value_read_timeout_seconds=VALUE_READ_TIMEOUT_SECONDS)
    if approved is not True or config.get('execution_approved') is not True:
        raise PermissionError('Exact D2 metadata approval required')
    if any(config.get(k) != v for k, v in required.items()):
        raise ValueError('D2 frozen metadata scope mismatch')
    if any(config.get(k) is not False for k in ('pixels_authorized', 'b2_authorized',
            'weights_authorized', 'fits_authorized', 'exports_authorized')):
        raise PermissionError('D2 prohibits pixels/B2/weights/fits/exports')


def selected_scenes(preflight, plan):
    sources = preflight['scene_sources']
    if len(sources) != 48 or len({s['key'] for s in sources}) != 48:
        raise ValueError('D2 requires pinned 48-source membership')
    groups = {}
    for source in sources:
        scene = source['scene_id']
        identity = selected_scene_identity(source)
        if (identity['tile'] != '44QQE' or identity['epoch'] not in (2020, 2022, 2024)
                or identity['sensing_timestamp'] != source['acquisition']
                or not '0101' <= identity['sensing_timestamp'][4:8] < '0401'):
            raise ValueError('Selected source outside frozen tile/epoch/window')
        entry = groups.setdefault(scene, {'identity': identity, 'roles': set()})
        if entry['identity'] != identity or source['role'] in entry['roles']:
            raise ValueError('Repeated or inconsistent source role')
        entry['roles'].add(source['role'])
    if len(groups) != 24 or any(g['roles'] != {'reflectance', 'scl'} for g in groups.values()):
        raise ValueError('D2 needs 24 paired scene acquisitions')
    identities = sorted([g['identity'] for g in groups.values()], key=lambda i: (i['epoch'], i['product_id']))
    for year in (2020, 2022, 2024):
        dates = [i['sensing_timestamp'][:8] for i in identities if i['epoch'] == year]
        if len(dates) != 8 or len(set(dates)) != 8:
            raise ValueError('D2 needs eight unique dates per epoch')
    cases = plan['selection']['selected']
    if len(cases) != 12 or len({c['grid_id'] for c in cases}) != 12:
        raise ValueError('D2 fixed case assignment mismatch')
    return identities, [{'grid_id': c['grid_id'], 'group': c['group']} for c in cases]


def queries(ee, identities):
    """Build SDK expressions only; evaluation uses our one-shot HTTP transport."""
    def metadata(collection, limit):
        # Native property aggregation avoids materializing/mapping image objects.
        # Index/time are required; the last two version fields are OPTIONAL so
        # missing versions do not silently remove an asset from the inventory.
        return collection.limit(limit, 'system:index').reduceColumns(
            ee.Reducer.toList(tupleSize=4, numOptional=2), PROPERTIES).get('list')
    base = ee.ImageCollection(COLLECTION)
    result = []
    for identity in identities:
        token, stamp = identity['sensing_timestamp'], identity['sensing_time_ms']
        # The SDK's gte shortcut serializes NOT(lessThan). Use the explicit
        # named comparison so the reviewed AST guard need not admit negation.
        subset = (base.filter(ee.Filter.greaterThanOrEquals(
                leftField='system:time_start', rightValue=stamp))
            .filter(ee.Filter.lt('system:time_start', stamp+900000))
            .filter(ee.Filter.stringStartsWith('system:index', token+'_'))
            .filter(ee.Filter.stringEndsWith('system:index', '_T44QQE')))
        result.append({'id': identity['product_id'], 'kind': 'selected', 'identity': identity,
            'maximum_rows': 9, 'expression': ee.serializer.encode(metadata(subset, 9), for_cloud_api=True)})
    for year in (2020, 2022, 2024):
        subset = (base.filterDate(f'{year}-01-01', f'{year}-04-01')
            .filter(ee.Filter.stringEndsWith('system:index', '_T44QQE')))
        result.append({'id': str(year), 'kind': 'seasonal', 'epoch': year,
            'maximum_rows': 129, 'expression': ee.serializer.encode(metadata(subset, 129), for_cloud_api=True)})
    if len(result) != 27 or len({r['id'] for r in result}) != 27:
        raise ValueError('D2 exact query population mismatch')
    return result


class MetadataTransport:
    """One-shot, redirect-free transport. Failure latches prevent hidden retry IO."""
    query_budgets = (9, 27)
    metadata_functions = METADATA_FUNCTIONS
    value_response_cap = 262144

    def __init__(self, session, *, maximum_queries=27):
        if maximum_queries not in self.query_budgets:
            raise ValueError('D2 requires an explicitly supported query budget')
        self.maximum_queries = maximum_queries
        self.session = session
        self._token = None
        self.failed = False
        self.log = []
        self.cache = {}
        self.allowed = {}
        self.used = set()

    def _send(self, kind, method, url, *, body=None, headers=None, maximum_bytes):
        if self.failed:
            raise PermissionError('D2 transport stopped after prior failure')
        record = {'kind': kind, 'method': method, 'request_sha256': digest((method+url).encode()+ (body or b'')),
            'maximum_response_bytes': maximum_bytes, 'response_bytes': 0,
            'connect_timeout_seconds': CONNECT_TIMEOUT_SECONDS,
            'read_timeout_seconds': VALUE_READ_TIMEOUT_SECONDS if kind == 'value' else BOOTSTRAP_READ_TIMEOUT_SECONDS}
        self.log.append(record)
        response = None
        try:
            headers = dict(headers or {})
            if kind != 'oauth':
                if not self._token: raise PermissionError('D2 access token required')
                headers['Authorization'] = 'Bearer '+self._token
                # Match the official SDK: API discovery must not carry the
                # quota-project header. This does not broaden scopes or IAM.
                if kind != 'discovery': headers['x-goog-user-project'] = PROJECT
            response = self.session.request(method, url, data=body, headers=headers,
                timeout=(CONNECT_TIMEOUT_SECONDS, record['read_timeout_seconds']),
                allow_redirects=False, stream=True)
            record['status'] = response.status_code
            if response.status_code != 200:
                # Preserve bounded, redacted server diagnostics rather than
                # discarding the evidence behind a generic 403/500 status.
                chunks, size = [], 0
                for chunk in response.iter_content(chunk_size=4096):
                    size += len(chunk)
                    if size > 65536: break
                    chunks.append(chunk)
                error_raw = b''.join(chunks)
                record.update(error_response_bytes=len(error_raw), error_response_sha256=digest(error_raw))
                try:
                    error = json.loads(error_raw).get('error', {})
                    if isinstance(error, dict):
                        record['server_status'] = str(error.get('status', ''))[:100]
                        message = str(error.get('message', ''))
                        if self._token: message = message.replace(self._token, '[REDACTED]')
                        record['server_message'] = message[:2000]
                except (ValueError, AttributeError):
                    pass
                raise ValueError('D2 HTTP non-200 in '+kind+': '+str(response.status_code))
            chunks, size = [], 0
            for chunk in response.iter_content(chunk_size=16384):
                size += len(chunk)
                if size > maximum_bytes: raise ValueError('D2 response cap exceeded')
                chunks.append(chunk)
            raw = b''.join(chunks)
            record.update(response_bytes=len(raw), response_sha256=digest(raw))
            return raw
        except Exception:
            self.failed = True
            record['failed'] = True
            raise
        finally:
            if response is not None: response.close()

    def authenticate(self, info):
        from google.auth import crypt, jwt
        from urllib.parse import urlencode
        if (info.get('type') != 'service_account' or info.get('project_id') != PROJECT
                or info.get('client_email') != 'vizag-modal-ee@'+PROJECT+'.iam.gserviceaccount.com'
                or info.get('token_uri') != TOKEN_URL or self.log):
            raise PermissionError('D2 credential identity or repeated authentication refused')
        now = int(time.time())
        assertion = jwt.encode(crypt.RSASigner.from_service_account_info(info),
            {'iss': info['client_email'], 'scope': 'https://www.googleapis.com/auth/earthengine',
             'aud': TOKEN_URL, 'iat': now, 'exp': now+3600}).decode()
        body = urlencode({'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer',
                          'assertion': assertion}).encode()
        raw = self._send('oauth', 'POST', TOKEN_URL, body=body,
            headers={'content-type': 'application/x-www-form-urlencoded'}, maximum_bytes=65536)
        value = json.loads(raw)
        if (not isinstance(value.get('access_token'), str) or not value['access_token']
                or value.get('token_type', '').lower() != 'bearer' or value.get('expires_in', 0) < 600):
            self.failed = True
            raise ValueError('D2 malformed or short-lived token response')
        self._token = value['access_token']

    def request(self, uri, method='GET', body=None, headers=None, **kwargs):
        """httplib2-shaped SDK bootstrap adapter; ONLY discovery and algorithms GET."""
        import httplib2
        url = urlsplit(uri)
        query = parse_qs(url.query)
        if (method != 'GET' or url.scheme != 'https' or url.netloc != 'earthengine.googleapis.com'
                or url.fragment or url.username or url.password):
            self.failed = True
            raise PermissionError('D2 refused SDK bootstrap URL/method')
        if url.path == '/$discovery/rest' and query == {'version': ['v1'], 'prettyPrint': ['false']}:
            kind, cap = 'discovery', 4194304
        elif url.path == ALGORITHMS_PATH and all(k in ('prettyPrint', 'alt') for k in query):
            kind, cap = 'algorithms', 16777216
        else:
            self.failed = True
            raise PermissionError('D2 refused non-bootstrap SDK operation')
        if self.failed: raise PermissionError('D2 transport stopped')
        if kind not in self.cache:
            self.cache[kind] = self._send(kind, 'GET', uri, maximum_bytes=cap)
        # SDK builds normal and raw resources; reuse successful schema bytes, not another GET.
        return httplib2.Response({'status': 200, 'content-type': 'application/json'}), self.cache[kind]

    def register(self, planned):
        if self.allowed or len(planned) != self.maximum_queries:
            raise PermissionError('D2 query plan already bound or incomplete')
        for item in planned:
            names = expression_functions(item['expression'])
            if not names or not names <= self.metadata_functions:
                raise PermissionError('D2 expression contains non-metadata algorithms')
            body = encode({'expression': item['expression']})
            key = digest(body)
            if key in self.allowed: raise ValueError('Duplicate D2 expression')
            self.allowed[key] = item['id']

    def evaluate(self, item):
        body = encode({'expression': item['expression']}); key = digest(body)
        if (self.allowed.get(key) != item['id'] or key in self.used or len(self.used) >= self.maximum_queries):
            self.failed = True
            raise PermissionError('D2 unplanned or repeated evaluation refused')
        self.used.add(key)
        before = len(self.log)
        try:
            raw = self._send('value', 'POST', VALUE_URL, body=body,
                headers={'content-type': 'application/json'}, maximum_bytes=self.value_response_cap)
            value = json.loads(raw)
            if set(value) != {'result'} or not isinstance(value['result'], list):
                raise ValueError('D2 response is not a metadata list')
            if len(value['result']) > item['maximum_rows']:
                raise ValueError('D2 server ignored row limit')
            return value['result']
        except Exception:
            self.failed = True
            raise
        finally:
            if len(self.log) > before: self.log[-1]['query_id'] = item['id']


class MetadataValidationError(ValueError):
    """A rejected metadata row, never evidence that a validation gate passed."""
    def __init__(self, clause, row, year, *, offset=None):
        super().__init__('D2 metadata validation failed: '+clause)
        # Only the four requested metadata fields; no credentials or arbitrary
        # properties. Bound strings and refuse nonfinite/nested values.
        safe = {}
        for name in PROPERTIES:
            value = row.get(name)
            if value is None or type(value) in (str, int, float):
                if isinstance(value, str): value = value[:256]
                if isinstance(value, float) and not math.isfinite(value): value = None
                safe[name] = value
        self.diagnostic = dict(clause=clause, expected_epoch=year, rejected_row=safe,
            sensing_time_offset_seconds=offset, validation_passed=False)


def validate_records(rows, year, *, time_policy='legacy_900_seconds'):
    if time_policy not in ('legacy_900_seconds', 'catalog_window_v1'):
        raise ValueError('Unknown D2 timestamp validation policy')
    if not isinstance(rows, list): raise ValueError('D2 metadata rows must be a list')
    seen = set()
    result = []
    for row in rows:
        if isinstance(row, list):
            if len(row) != 4: raise ValueError('D2 metadata tuple width mismatch')
            row = dict(zip(PROPERTIES, row))
        if not isinstance(row, dict) or set(row)-set(PROPERTIES):
            raise ValueError('D2 unexpected metadata properties')
        index, millis = row.get('system:index'), row.get('system:time_start')
        if (not isinstance(index, str) or len(index) > 256 or type(millis) not in (int, float)
                or not float(millis).is_integer()):
            raise ValueError('D2 invalid asset index/time')
        match = re.fullmatch(r'(\d{8}T\d{6})_(\d{8}T\d{6})_T44QQE', index)
        if not match or index in seen: raise ValueError('D2 duplicate or malformed asset index')
        instant = datetime.fromtimestamp(millis/1000, tz=timezone.utc)
        sensing = datetime.strptime(match[1], '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
        offset = (instant-sensing).total_seconds()
        if instant.year != year:
            raise MetadataValidationError('epoch_mismatch', row, year, offset=offset)
        if not datetime(year, 1, 1, tzinfo=timezone.utc) <= instant < datetime(year, 4, 1, tzinfo=timezone.utc):
            raise MetadataValidationError('outside_january_march', row, year, offset=offset)
        if time_policy == 'legacy_900_seconds' and not 0 <= offset <= 900:
            raise MetadataValidationError('sensing_offset_outside_0_900_seconds', row, year, offset=offset)
        for field in PROPERTIES[2:]:
            if row.get(field) is not None and (type(row[field]) not in (str, int, float) or len(str(row[field])) > 256):
                raise ValueError('D2 invalid algorithm version metadata')
            if isinstance(row.get(field), float) and not math.isfinite(row[field]):
                raise ValueError('D2 nonfinite version metadata')
        seen.add(index)
        normalized = dict(row, sensing_token=match[1], sensing_time_offset_seconds=offset)
        if time_policy == 'catalog_window_v1':
            # Catalog membership uses system:time_start, not an undocumented
            # tolerance relative to the name token. Identity acceptance is a
            # separate gate and must not follow from this schema normalization.
            normalized.update(time_validation_policy=time_policy,
                legacy_offset_rule_passed=0 <= offset <= 900,
                canonical_identity_verified=False)
        result.append(normalized)
    return sorted(result, key=lambda r: r['system:index'])


def collect(planned, evaluate, progress=None, *, time_policy='legacy_900_seconds'):
    # A caller-owned bounded journal survives a later exception. It is partial
    # evidence, never a substitute for the final cross-inventory checks.
    if progress is None: progress = []
    selected, seasons = [], []
    for item in planned:
        raw = evaluate(item)
        year = item['identity']['epoch'] if item['kind'] == 'selected' else item['epoch']
        cap = 8 if item['kind'] == 'selected' else 128
        if len(raw) > cap: raise ValueError('D2 metadata overflow sentinel reached')
        try:
            rows = validate_records(raw, year, time_policy=time_policy)
        except MetadataValidationError as exc:
            exc.diagnostic.update(query_id=item['id'], query_kind=item['kind'],
                returned_rows=len(raw), cross_inventory_verified=False)
            raise
        if item['kind'] == 'selected':
            token = item['identity']['sensing_timestamp']
            if any(r['sensing_token'] != token for r in rows):
                raise ValueError('D2 selected sensing-token mismatch')
            selected.append({'scene': item['identity'], 'candidates': rows,
                'match_state': 'missing' if not rows else 'unique' if len(rows) == 1 else 'ambiguous'})
        else:
            if not rows: raise ValueError('D2 seasonal inventory empty')
            groups = {}
            for row in rows: groups.setdefault(row['sensing_token'], []).append(row['system:index'])
            seasons.append({'epoch': year, 'assets': rows, 'acquisition_groups': groups,
                'asset_count': len(rows), 'acquisition_count': len(groups),
                'duplicate_acquisition_groups': {k: v for k, v in groups.items() if len(v) > 1}})
        entry = {'query_id': item['id'], 'kind': item['kind'], 'epoch': year,
                 'records': rows, 'cross_inventory_verified': False}
        if len(encode(progress+[entry])) > 262144:
            raise ValueError('D2 partial evidence journal cap exceeded')
        progress.append(entry)
    if len(selected) != 24 or len(seasons) != 3:
        raise ValueError('D2 result population incomplete')
    by_year = {s['epoch']: {r['system:index']: r for r in s['assets']} for s in seasons}
    for item in selected:
        for row in item['candidates']:
            if by_year[item['scene']['epoch']].get(row['system:index']) != row:
                raise ValueError('D2 selected/seasonal metadata disagreement')
    summary = {'selected_scenes': 24, 'seasonal_inventories': 3,
        'match_states': {state: sum(s['match_state'] == state for s in selected)
                         for state in ('unique', 'missing', 'ambiguous')},
        'epochs': [{k: s[k] for k in ('epoch', 'asset_count', 'acquisition_count')} for s in seasons],
        'historical_seasonal_provenance_verified': False, 'pixels_requested': 0,
        'label_dip_cause_established': False}
    summary['pixel_work_blocked'] = True  # No pixel/provenance scope has been approved.
    summary['matching_gate_passed'] = summary['match_states'] == {'unique': 24, 'missing': 0, 'ambiguous': 0}
    if time_policy == 'catalog_window_v1':
        summary.update(time_validation_policy=time_policy,
            unique_token_candidate_gate_passed=summary['matching_gate_passed'],
            matching_gate_passed=False, canonical_identity_verified=False)
    return selected, seasons, summary


@contextmanager
def sdk_bootstrap(transport):
    """Public SDK init with bounded transport; skip only its optional STAC warning fetch."""
    import ee
    ee.Reset()
    try:
        with patch('ee.deprecation._FetchDataCatalogStac', return_value={}):
            ee.data.setMaxRetries(0)
            ee.Initialize(credentials=None, project=PROJECT, http_transport=transport)
            ee.data.setMaxRetries(0)
            yield ee
    finally:
        ee.Reset()
