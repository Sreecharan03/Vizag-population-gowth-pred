"""Exact-version D0 diagnosis. No discovery, retries, writes, or model fitting."""
import hashlib
import io
import json
from urllib.parse import urlsplit

import numpy as np
import pandas as pd

from src.datasets.sentinel_evidence_audit import validate_frames
from src.labels.growth_labels import manifest_output_identity
from src.labels.scientific_diagnosis import diagnose_labels
from src.utils.label_diagnosis_control import encode, digest

ROLES = {'evidence_manifest', 'evidence', 'label_manifest', 'labels'}
ENDPOINT = 'https://s3.us-east-005.backblazeb2.com'
MAX_OUTPUT = 16777216
MAX_RECEIPT = 2097152


def validate_scope(config, prior, approved):
    if approved is not True or config.get('execution_approved') is not True:
        raise PermissionError('Explicit D0 execution approval required')
    for name in ('b2_writes_authorized', 'model_fits_authorized',
                 'image_or_weight_downloads_authorized', 'version_listing_authorized'):
        if config.get(name) is not False:
            raise PermissionError('D0 scope must exclude other operations')
    required = {'maximum_source_bytes': 1125075, 'maximum_get_attempts': 4,
        'maximum_head_attempts': 4, 'retries': 0, 'python': '3.12',
        'expected_cells': 6371, 'expected_epoch_rows': 25484,
        'expected_transition_rows': 19113, 'growth_threshold_fraction': .10,
        'geographic_block_m': 2000, 'fraction_comparison_atol': 1e-10,
        'fraction_comparison_rtol': 0, 'maximum_output_bytes': MAX_OUTPUT,
        'maximum_receipt_bytes': MAX_RECEIPT, 'create_only': True,
        'cpu': 2, 'memory_mib': 4096, 'timeout_seconds': 600, 'runtime': 'modal',
        'bucket': 'satilliate-images', 'start_time_issued_counts': None}
    if any(config.get(k) != v for k, v in required.items()):
        raise ValueError('D0 frozen scope mismatch')
    fields = ('key', 'bytes', 'sha256', 'version_id')
    if (set(config['sources']) != ROLES or set(prior['sources']) != ROLES
            or any(any(config['sources'][role][k] != prior['sources'][role][k]
                       for k in fields) for role in ROLES)):
        raise ValueError('D0 source pins differ from completed prior audit')
    if (sum(s['bytes'] for s in config['sources'].values()) != 1125075
            or len({s['key'] for s in config['sources'].values()}) != 4):
        raise ValueError('D0 exact four-object byte budget mismatch')


class ExactReader:
    """Reserve attempts before IO. Any failure permanently consumes that attempt."""
    def __init__(self, client, config):
        self.client, self.config = client, config
        self.specs = {s['key']: s for s in config['sources'].values()}
        self.attempts = {'HeadObject': set(), 'GetObject': set()}
        self.accounting = {'head_attempts': 0, 'get_attempts': 0,
            'reserved_get_bytes': 0, 'verified_bytes': 0,
            'operation_errors': 0, 'denied_operations': 0}

    def guard(self, model, params, **kwargs):
        name = model.name
        key = params.get('Key')
        valid = (name in self.attempts and key in self.specs
            and params == {'Bucket': self.config['bucket'], 'Key': key,
                           'VersionId': self.specs[key]['version_id']})
        if not valid or key in self.attempts.get(name, set()):
            self.accounting['denied_operations'] += 1
            raise PermissionError('D0 refused API, parameters, version or reread')
        self.attempts[name].add(key)
        field = 'head_attempts' if name == 'HeadObject' else 'get_attempts'
        self.accounting[field] += 1
        if name == 'GetObject':
            self.accounting['reserved_get_bytes'] += self.specs[key]['bytes']
        if (self.accounting['head_attempts'] > 4 or self.accounting['get_attempts'] > 4
                or self.accounting['reserved_get_bytes'] > self.config['maximum_source_bytes']):
            raise PermissionError('D0 attempt/byte budget exceeded')

    def read(self, spec):
        params = dict(Bucket=self.config['bucket'], Key=spec['key'], VersionId=spec['version_id'])
        response = None
        try:
            # Explicit reservation also works with fake clients; no event double-counting.
            from types import SimpleNamespace
            self.guard(SimpleNamespace(name='HeadObject'), params)
            head = self.client.head_object(**params)
            self._identity(head, spec)
            self.guard(SimpleNamespace(name='GetObject'), params)
            response = self.client.get_object(**params)
            self._identity(response, spec)
            body = response['Body'].read(spec['bytes'])
            if len(body) != spec['bytes'] or digest(body) != spec['sha256']:
                raise ValueError('D0 source payload hash/size mismatch')
            self.accounting['verified_bytes'] += len(body)
            return body
        except Exception:
            self.accounting['operation_errors'] += 1
            raise
        finally:
            if response is not None:
                response['Body'].close()

    @staticmethod
    def _identity(response, spec):
        if (response.get('ContentLength') != spec['bytes']
                or response.get('VersionId') != spec['version_id']
                or response.get('ResponseMetadata', {}).get('HTTPStatusCode') != 200):
            raise ValueError('D0 source response identity mismatch')


def attach_transport_guard(client, reader):
    """Block every SDK operation not already reserved by this reader, and redirects."""
    if client.meta.endpoint_url != ENDPOINT:
        raise PermissionError('D0 wrong endpoint')
    sent, wire = set(), set()
    def operation(model, params, **kwargs):
        name, key = model.name, params.get('Key')
        expected = {'Bucket': reader.config['bucket'], 'Key': key,
                    'VersionId': reader.specs.get(key, {}).get('version_id')}
        token = (name, key)
        if (name not in reader.attempts or key not in reader.attempts.get(name, set())
                or params != expected or token in sent):
            reader.accounting['denied_operations'] += 1
            raise PermissionError('D0 unreserved or repeated SDK request')
        sent.add(token)
    def sending(request, **kwargs):
        url = urlsplit(request.url)
        token = (request.method, request.url)
        if (url.scheme != 'https' or url.netloc != 's3.us-east-005.backblazeb2.com'
                or token in wire or len(wire) >= 8):
            raise PermissionError('D0 redirected transport refused')
        wire.add(token)
    client.meta.events.register('before-parameter-build.s3', operation)
    client.meta.events.register('before-send.s3', sending)


def cohort_report(rows):
    common = set.intersection(*[set(g.loc[g.label_eligible, 'grid_id'])
        for _, g in rows.groupby(['start_epoch', 'end_epoch'])])
    result = []
    flags = ['diagnostic_growth', 'diagnostic_drop', 'diagnostic_negative',
             'diagnostic_stable', 'diagnostic_near_threshold']
    for (a, b), group in rows.groupby(['start_epoch', 'end_epoch']):
        supported = group.built_evidence_t1 & group.built_evidence_t2
        masks = {'all_cells': pd.Series(True, index=group.index),
            'all_supported': supported, 'legacy_eligible': group.label_eligible,
            'common_legacy_eligible': group.grid_id.isin(common)}
        for name, mask in masks.items():
            selected = group.loc[mask]
            known = selected.built_evidence_t1 & selected.built_evidence_t2
            result.append({'start_epoch': int(a), 'end_epoch': int(b), 'cohort': name,
                'rows': len(selected), 'supported_rows': int(known.sum()),
                'unsupported_rows': int((~known).sum()),
                'flags': {flag: {'positive': int(selected[flag].sum()),
                    'known': int(selected[flag].notna().sum()),
                    'fraction_of_known': float(selected[flag].mean())
                        if selected[flag].notna().any() else None} for flag in flags}})
    return result, len(common)


def compare_prior(epochs, rows, trajectories, prior):
    """Reproduce fixed existing counts, never tune the new diagnosis to their values."""
    old = prior['diagnostics']
    cohorts, common_count = cohort_report(rows)
    if common_count != old['common_eligible_cells']:
        raise ValueError('Prior common legacy cohort count mismatch')
    for year, group in epochs.groupby('epoch'):
        reference = old['epochs'][str(year)]
        if (int((~group.evidence_available).sum()) != reference['unsupported_cells']
                or int(group.evidence_available.sum()) != reference['supported']['rows']):
            raise ValueError('Prior epoch support mismatch')
        valid = group.loc[group.evidence_available]
        for name, metric in reference['supported']['metrics'].items():
            if not np.isclose(valid[name].mean(), metric['mean'], atol=1e-10, rtol=0):
                raise ValueError('Prior epoch metric mean mismatch')
    for period in old['transitions']:
        a, b = period['start_epoch'], period['end_epoch']
        selected = rows.loc[rows.start_epoch.eq(a) & rows.end_epoch.eq(b)]
        current = {x['cohort']: x for x in cohorts if x['start_epoch'] == a and x['end_epoch'] == b}
        for new, previous in [('all_supported', 'all_supported'), ('legacy_eligible', 'eligible'),
                              ('common_legacy_eligible', 'common_eligible')]:
            if current[new]['rows'] != period['groups'][previous]['rows']:
                raise ValueError('Prior transition cohort count mismatch')
        for flag, previous in [('diagnostic_growth', 'mapped_growth'), ('diagnostic_drop', 'large_decline'),
                               ('diagnostic_near_threshold', 'near_threshold')]:
            if int(selected.loc[selected.label_eligible, flag].sum()) != period['groups'][previous]['rows']:
                raise ValueError('Prior eligible diagnostic count mismatch')
    for window in old['reversals']:
        a, b, c = window['years']
        selected = trajectories.loc[trajectories.first_epoch.eq(a) & trajectories.middle_epoch.eq(b)
                                    & trajectories.last_epoch.eq(c)]
        for flag in ('rise_drop', 'drop_rebound'):
            if int(selected[flag].astype('boolean').sum()) != window['groups'][flag]['cells']:
                raise ValueError('Prior trajectory count mismatch')
    return cohorts, common_count


def run(reader, config, label_config, prior, cases):
    """All identities and manifest bindings verified before either Parquet decode."""
    raw = {}
    for manifest_role, table_role in [('evidence_manifest', 'evidence'), ('label_manifest', 'labels')]:
        raw[manifest_role] = reader.read(config['sources'][manifest_role])
        identity = manifest_output_identity(json.loads(raw[manifest_role]), config['sources'][table_role]['key'])
        if any(identity[k] != config['sources'][table_role][k] for k in ('bytes', 'sha256')):
            raise ValueError('D0 manifest table binding mismatch')
        if identity.get('version_id') not in (None, config['sources'][table_role]['version_id']):
            raise ValueError('D0 manifest table version mismatch')
        raw[table_role] = reader.read(config['sources'][table_role])
    evidence = pd.read_parquet(io.BytesIO(raw['evidence']), engine='pyarrow')
    labels = pd.read_parquet(io.BytesIO(raw['labels']), engine='pyarrow')
    if label_config['primary_threshold_pct'] != 10 or label_config['already_built_exclusion_pct'] != 90:
        raise ValueError('D0 label policy changed')
    old_config = prior['configuration']
    validate_frames(evidence, labels, old_config, label_config)
    epochs, rows, paths, summary = diagnose_labels(evidence, labels, cases)
    cohorts, common = compare_prior(epochs, rows, paths, prior)
    summary.update(cohorts=cohorts, common_legacy_eligible_cells=common,
        prior_aggregate_checks_reproduced=True, prior_audit_sha256=config['prior_audit']['sha256'],
        claim='Internal proxy consistency diagnosis; not physical truth, causality or accuracy validation')
    bodies = {'source-lock.json': encode(config['sources']), 'diagnosis-summary.json': encode(summary)}
    for name, frame in [('epochs', epochs), ('cells', rows), ('trajectories', paths)]:
        stream = io.BytesIO()
        frame.to_parquet(stream, engine='pyarrow', index=False, compression='zstd')
        bodies['diagnosis-'+name+'.parquet'] = stream.getvalue()
    return summary, bodies


