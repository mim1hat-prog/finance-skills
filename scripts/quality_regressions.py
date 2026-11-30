"""Deterministic checks for synthetic finance evidence; no enterprise access or writes."""
from collections import Counter
from decimal import Decimal, InvalidOperation


def approved_at_cutoff(records, *, period, entity, cutoff):
    """Only select an approved same-scope record available by the cutoff."""
    eligible = [r for r in records if r.get('period') == period
                and r.get('entity') == entity and r.get('status') == 'approved'
                and isinstance(r.get('available_at'), str) and r['available_at'] <= cutoff]
    if not eligible:
        raise ValueError('No approved same-scope record available by cutoff')
    eligible.sort(key=lambda r: (r['available_at'], str(r.get('revision', ''))))
    latest = eligible[-1]
    peers = [r for r in eligible if r['available_at'] == latest['available_at']
             and str(r.get('revision', '')) == str(latest.get('revision', ''))]
    if len(peers) != 1:
        raise ValueError('Ambiguous approved version')
    return latest


def duplicate_business_keys(rows, columns):
    """Detect repeated keys even when associated amounts cancel out."""
    counts = Counter(tuple(str(row.get(col, '')) for col in columns) for row in rows)
    return {key: count for key, count in counts.items() if count > 1}


def pc_variance(actual, approved):
    """Return an exact PC delta; refuse blanks and non-finite values."""
    if actual in (None, '') or approved in (None, ''):
        raise ValueError('Missing PC is not zero')
    try:
        actual_value = Decimal(str(actual))
        approved_value = Decimal(str(approved))
    except InvalidOperation as exc:
        raise ValueError('Invalid PC number') from exc
    if not actual_value.is_finite() or not approved_value.is_finite():
        raise ValueError('PC values must be finite')
    return actual_value - approved_value
