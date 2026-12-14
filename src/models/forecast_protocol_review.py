"""Data-free review of forecast contracts and input timing; never trains.

This is a review guard, not a new training executor or a declaration that
historical products were available at their nominal acquisition dates.
"""
from datetime import datetime, timezone

DECISIONS = {'claim_scope','confirmatory_evaluation','reference_feasibility',
             'operating_requirement','image_context_and_tuning'}


def review_protocol(spec):
    if spec['contract_version'] != 'forecast-review-2.0.0':
        raise ValueError('Unknown evaluation contract')
    if spec['modal'] != dict(profile='sankar132095',environment='main',python='3.12'):
        raise ValueError('Only the sankar132095/main Python3.12 scope is permitted')
    if set(spec['execution']) != {'b2_read','b2_write','weights_download','model_fit','publish'} or any(
            value is not False for value in spec['execution'].values()):
        raise PermissionError('Review does not grant execution permissions')
    target = spec['target']; timing = spec['timing']; cohort = spec['cohort']
    if (target['construct'] != 'dynamic_world_seasonal_modal_built_class_fraction_change'
            or target['built_class'] != 6 or target['threshold_numerator'] != 1
            or target['threshold_denominator'] != 10 or target['horizon_years'] != 2
            or target['physical_truth_validated'] is not False
            or target['negative_changes_retained'] is not True or target['replace_existing_labels'] is not False):
        raise ValueError('Proxy target/threshold/preservation contract changed')
    if (timing['cutoff_exclusive_month_day'] != '04-01' or timing['timezone'] != 'UTC'
            or timing['claim'] != 'retrospective_acquisition_time_only'
            or timing['endpoint_predictors_allowed'] is not False
            or timing['historical_publication_time_verified'] is not False):
        raise ValueError('Cutoff or historical-availability claim changed')
    if (cohort['issued_uses_start_evidence_only'] is not True
            or cohort['endpoint_support_used_for_scoring_only'] is not True
            or cohort['all_epoch_intersection_allowed'] is not False
            or cohort['unscorable_is_negative'] is not False):
        raise ValueError('Future-conditioned issuance or missing-as-negative rule')
    expected = [(2018,2020,'training_internal_spatial_validation'),
                (2020,2022,'forward_development_stress_test'),(2022,2024,'exposed_diagnostic_archive')]
    if [(p['start'],p['end'],p['role']) for p in spec['periods']] != expected or any(
            p['unexposed'] is not False for p in spec['periods']):
        raise ValueError('Existing evidence cannot be reset to untouched evaluation')
    if spec['selection']['benchmark_tuning_allowed'] is not False:
        raise ValueError('Exposed benchmark tuning forbidden')
    if spec['selection']['primary_metric'] != 'average_precision':
        raise ValueError('Primary metric is not majority accuracy or threshold precision')
    if (spec['spatial']['strict_patch_footprint_nonoverlap_required'] is not True
            or spec['spatial']['prediction_bootstrap_is_heldout_fitting'] is not False):
        raise ValueError('Spatial validation claim invalid')
    decisions = spec['open_decisions']
    if len(decisions) != len(DECISIONS) or {d['id'] for d in decisions} != DECISIONS:
        raise ValueError('Missing or duplicate scientific decisions')
    if any(d['status'] != 'unresolved' for d in decisions) or spec['status'] != 'draft_requires_scientific_decisions':
        raise PermissionError('This review cannot approve or freeze unresolved choices')
    if (spec['joint_support_evidence']['decoded_records'] != 276
            or spec['joint_support_evidence']['count_determined_validity_records'] != 12
            or spec['joint_support_evidence']['count_determined_is_redecoded'] is not False
            or spec['reference_validation']['diagnostic_cases_are_probability_sample'] is not False
            or spec['reference_validation']['llm_is_independent_reference'] is not False):
        raise ValueError('Evidence provenance/independence overstated')
    return dict(status='draft_reviewed_not_approved',unresolved_decisions=sorted(DECISIONS),
        training_authorized=False,b2_requests_authorized=0,weights_authorized=False,
        confirmatory_improvement_claim_authorized=False)


def _utc(value):
    parsed = datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.tzinfo is None: raise ValueError('Explicit timezone required')
    return parsed.astimezone(timezone.utc)


def check_feature_timing(records,issue_epoch,*,strict_publication=False):
    """Check a future manifest, not project imagery. Endpoints stay outcome-only."""
    if type(issue_epoch) is not int or issue_epoch not in (2018,2020,2022):
        raise ValueError('Unsupported historical issue epoch')
    cutoff = datetime(issue_epoch,4,1,tzinfo=timezone.utc)
    seen = set(); issued_inputs = 0
    if not records: raise ValueError('Empty feature provenance manifest')
    for row in records:
        name = row['name']
        if not isinstance(name,str) or not name or name in seen:
            raise ValueError('Duplicate or missing feature identity')
        seen.add(name)
        if row['role'] not in ('predictor','eligibility','outcome'):
            raise ValueError('Unknown feature provenance role')
        if row['role'] == 'outcome': continue
        issued_inputs += 1
        if row.get('uses_endpoint') is not False:
            raise ValueError('Predictor/issuance evidence must explicitly exclude endpoint data')
        if row.get('pretraining_audit') not in ('not_applicable','qualified_retrospective'):
            raise ValueError('Encoder pretraining provenance unresolved')
        if row.get('release_qualification') not in ('acquisition_time_only','historical_availability_verified'):
            raise ValueError('Missing product-release qualification')
        if _utc(row['max_acquisition_time']) >= cutoff:
            raise ValueError('Acquisition at/after the exclusive issue cutoff')
        if strict_publication:
            if row['release_qualification'] != 'historical_availability_verified':
                raise ValueError('Retrospective products cannot imply historical availability')
            if row['pretraining_audit'] != 'not_applicable':
                raise ValueError('Retrospective encoder is not strict historical training evidence')
            if not row.get('available_at') or _utc(row['available_at']) >= cutoff:
                raise ValueError('Publication/processing availability missing or after cutoff')
    if not issued_inputs: raise ValueError('Manifest has no issuance-time inputs')
    return dict(checked=len(seen),issuance_inputs_checked=issued_inputs,cutoff_exclusive=cutoff.isoformat(),
        claim='historical_availability_checked' if strict_publication else 'retrospective_acquisition_time_only')


def assert_disjoint_contexts(training_boxes,validation_boxes,minimum_gap_m=500):
    """Exact EPSG32644 axis-aligned full footprint separation, not centre distance.

    Accepts tiny planned/synthetic scopes; not a citywide spatial-index executor.
    A gap exactly at the minimum is accepted; touching contexts are rejected.
    """
    import math
    if not math.isfinite(minimum_gap_m) or minimum_gap_m < 0 or not training_boxes or not validation_boxes:
        raise ValueError('Nonempty footprints and nonnegative gap required')
    for box in [*training_boxes,*validation_boxes]:
        if (len(box) != 4 or not all(math.isfinite(x) for x in box)
                or box[0] >= box[2] or box[1] >= box[3]):
            raise ValueError('Invalid full patch footprint')
    for a in training_boxes:
        for b in validation_boxes:
            dx=max(a[0]-b[2],b[0]-a[2],0)
            dy=max(a[1]-b[3],b[1]-a[3],0)
            gap=math.hypot(dx,dy)
            if gap == 0 or gap < minimum_gap_m:
                raise ValueError('Full image contexts overlap/touch or violate spatial gap')
    return True
