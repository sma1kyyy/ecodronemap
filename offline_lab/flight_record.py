"""Summarize archived evidence. A completed file transfer is not a completed mission."""
import hashlib
import json
from pathlib import Path


def validate_weights(root):
    index = Path(__file__).with_name('weights.sha256')
    for line in index.read_text().splitlines():
        digest, name = line.split()
        path = root / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Missing or modified model: {name}')


def audit(directory):
    def read(name):
        path = directory / name
        return json.loads(path.read_text()) if path.is_file() else {}

    run = read('run.json')
    status = read('explore_status.json')
    final = read('drone_status_postflight.json')
    meta = run.get('meta') or {}
    if status.get('last_run_id') and status['last_run_id'] != directory.name:
        status = {}
    done, total = status.get('legs_done'), status.get('max_legs')
    counts = type(done) is int and type(total) is int and total > 0 and done >= 0
    phases = [status.get('stage'), meta.get('final_stage')]
    failed = any(s in ('error', 'aborted', 'cancelled') for s in phases)
    failed |= bool(status.get('last_error') or meta.get('last_error') or final.get('last_error'))
    state = 'unknown'
    if failed or (counts and done < total):
        state = 'incomplete'
    elif counts and done == total and 'complete' in phases:
        state = 'reported_complete'
    return dict(capture_complete=run.get('capture_complete') is True, mission=state,
                legs=[done, total] if counts else None,
                landed=final.get('fly_state') == 'ON_LAND' or None,
                home_verified=None, avoidance_verified=None, untethered_verified=None)


if __name__ == '__main__':
    import sys
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
