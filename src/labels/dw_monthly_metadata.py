"""Catalog-window inventory; timestamp offsets do not establish identity."""
from datetime import datetime, timezone

from src.labels.dw_metadata import (
    COLLECTION, PROPERTIES, MetadataValidationError, validate_records, collect,
)
from src.utils.label_diagnosis_control import encode


def monthly_queries(ee):
    base = ee.ImageCollection(COLLECTION)
    planned = []
    for year in (2020, 2022, 2024):
        for month in (1, 2, 3):
            start, end = f'{year}-{month:02d}-01', f'{year}-{month+1:02d}-01'
            subset = (base.filterDate(start, end)
                .filter(ee.Filter.stringEndsWith('system:index', '_T44QQE')))
            value = subset.limit(129, 'system:index').reduceColumns(
                ee.Reducer.toList(tupleSize=4, numOptional=2), PROPERTIES).get('list')
            planned.append(dict(id=f'{year}-{month:02d}', epoch=year,
                kind='monthly', start=start, end_exclusive=end, maximum_rows=129,
                expression=ee.serializer.encode(value, for_cloud_api=True)))
    return planned


def collect_monthly(planned, evaluate, progress):
    expected = [f'{year}-{month:02d}' for year in (2020, 2022, 2024) for month in (1, 2, 3)]
    if [q['id'] for q in planned] != expected or progress:
        raise ValueError('Monthly plan order/membership or fresh journal mismatch')
    merged = {year: [] for year in (2020, 2022, 2024)}
    seen = set(); total = 0
    for query in planned:
        year, month = map(int, query['id'].split('-'))
        if (query['epoch'] != year or query['kind'] != 'monthly' or query['maximum_rows'] != 129
                or query['start'] != f'{year}-{month:02d}-01'
                or query['end_exclusive'] != f'{year}-{month+1:02d}-01'):
            raise ValueError('Monthly partition contract mismatch')
        raw = evaluate(query)
        if not isinstance(raw, list) or len(raw) > 128:
            raise ValueError('Monthly overflow sentinel or malformed list')
        total += len(raw)
        if total > 603: raise ValueError('D2 original cumulative returned-row budget exceeded')
        try:
            rows = validate_records(raw, year, time_policy='catalog_window_v1')
            start = datetime(year, month, 1, tzinfo=timezone.utc).timestamp()*1000
            end = datetime(year, month+1, 1, tzinfo=timezone.utc).timestamp()*1000
            if any(not start <= r['system:time_start'] < end for r in rows):
                raise ValueError('Monthly response outside half-open window')
        except MetadataValidationError as exc:
            exc.diagnostic.update(query_id=query['id'], query_kind='monthly',
                returned_rows=len(raw), cross_inventory_verified=False)
            raise
        for row in rows:
            if row['system:index'] in seen:
                raise ValueError('Duplicate asset across disjoint calendar partitions')
            seen.add(row['system:index'])
        if len(merged[year])+len(rows) > 128:
            raise ValueError('Original epoch asset budget exceeded')
        entry = dict(query_id=query['id'], kind='monthly', epoch=year,
            start=query['start'], end_exclusive=query['end_exclusive'],
            records=rows, cross_inventory_verified=False)
        if len(encode(progress+[entry])) > 262144:
            raise ValueError('Monthly partial journal cap exceeded')
        progress.append(entry)
        merged[year].extend({k: v for k, v in row.items() if k in PROPERTIES} for row in rows)
    if any(not rows for rows in merged.values()):
        raise ValueError('Merged seasonal inventory empty')
    return merged


def reconcile_inventory(scenes, merged, saved):
    """Compare tokens without claiming L2A/L1C canonical equivalence.

    Prior positive results must remain identical. Prior narrow-query negatives
    are evidence of that query's result, not evidence that no asset exists.
    """
    previous = {entry['query_id']: entry['records'] for entry in saved['partial_queries']}
    planned = [dict(id=s['product_id'], kind='selected', identity=s) for s in scenes]
    planned += [dict(id=str(year), kind='seasonal', epoch=year) for year in (2020, 2022, 2024)]
    for scene in scenes:
        current = {row['system:index']: row for row in merged[scene['epoch']]}
        for row in previous[scene['product_id']]:
            raw = {k: v for k, v in row.items() if k in PROPERTIES}
            if current.get(row['system:index']) != raw:
                raise ValueError('Pinned selected positive differs from fresh catalog inventory')
    def evaluate_local(item):
        if item['kind'] == 'seasonal': return merged[item['epoch']]
        scene = item['identity']; prefix = scene['sensing_timestamp']+'_'
        return [r for r in merged[scene['epoch']] if r['system:index'].startswith(prefix)]
    selected, seasons, summary = collect(planned, evaluate_local, time_policy='catalog_window_v1')
    for item in selected:
        prior = previous[item['scene']['product_id']]
        item.update(candidate_basis='exact_sensing_token_and_tile_from_full_inventory',
            canonical_identity_verified=False,
            previous_narrow_query_state='missing' if not prior else 'unique' if len(prior) == 1 else 'ambiguous')
    summary.update(selected_queries_reused=24, fresh_selected_queries=0,
        monthly_queries_completed=9, cross_retrieval_catalog_snapshot_not_atomic=True,
        prior_positive_metadata_reconciled=True,
        newly_observed_token_candidates=sum(not previous[s['scene']['product_id']] and bool(s['candidates'])
            for s in selected),
        epochs_token_candidate_states=[dict(epoch=year,
            states={state: sum(s['scene']['epoch'] == year and s['match_state'] == state for s in selected)
                for state in ('unique', 'missing', 'ambiguous')}) for year in (2020, 2022, 2024)])
    return selected, seasons, summary
