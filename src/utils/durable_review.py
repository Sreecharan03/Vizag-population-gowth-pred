"""Create-only job submission receipts; no raster processing or credentials."""
import json
import os
from datetime import datetime, timezone


def submit_once(path, spawn, metadata):
    """Reserve before submission; an ambiguous interruption must never auto-retry."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # A separate immutable reservation prevents duplicate spending even if the
    # client disconnects between server acceptance and receiving the call ID.
    reservation = path.with_suffix('.reserved.json')
    with reservation.open('x', encoding='utf-8') as stream:
        json.dump(metadata, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    if path.exists():
        raise FileExistsError('Existing job receipt; collect it instead')
    call = spawn()
    record = {**metadata, 'function_call_id': call.object_id,
              'submitted_at_utc': datetime.now(timezone.utc).isoformat()}
    with path.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    return record
