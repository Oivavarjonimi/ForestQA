"""Independent, input-bound REQ-01 reference examples; never call ERP calculations."""
from decimal import Decimal, InvalidOperation

from .validation import validate_identifiers, validate_stands

ORACLE_VERSION = 'req01-examples-v1'
# Literal expectations: user accepted the baseline oracle contract on 2026-12-07.
# Retain the already accepted Decimal demonstration without a new rounding policy.
REFERENCE_CASES = (
    {'id': 'F-001', 'area': '12', 'protected': '2', 'density': '100', 'expected': '1000'},
    {'id': 'F-002', 'area': '8', 'protected': '0', 'density': '120', 'expected': '960'},
    {'id': 'F-003', 'area': '5', 'protected': '5', 'density': '80', 'expected': '0'},
    {'id': 'F-DEC', 'area': '0.3', 'protected': '0.1', 'density': '3', 'expected': '0.6'},
)


def _decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError('Invalid oracle numeric value') from None
    if not number.is_finite():
        raise ValueError('Non-finite oracle numeric value')
    return number


def _number(value):
    return int(value) if value == value.to_integral_value() else str(value)


def _display(value):
    try:
        return _number(_decimal(value))
    except ValueError:
        return None if value is None else str(value)


def _finding(code, message, **details):
    return {'code': code, 'message': message, 'requirement_id': 'REQ-01',
            'oracle_version': ORACLE_VERSION, **details}


def _failure(status, code, message):
    return {'version': ORACLE_VERSION, 'status': status, 'rows': [],
            'findings': [_finding(code, message)]}


def verify_results(dataset, comparison, *, cases=None):
    """Require every source row and both ERP values to match an applicable example.

    IDs are exact. Calculation inputs compare as Decimal values; descriptive names
    do not affect applicability. No interpolation, tolerance or expected-value
    calculation is performed. Extra reference cases do not require extra source rows.
    """
    try:
        validate_stands(dataset)
        if not isinstance(comparison, (list, tuple)) or any(not isinstance(row, dict) for row in comparison):
            raise ValueError('Invalid comparison rows')
        validate_identifiers(row.get('id') for row in comparison)
        if {row[0] for row in dataset} != {row['id'] for row in comparison}:
            raise ValueError('Source and comparison identifiers do not match')
    except ValueError as error:
        return _failure('FAIL', 'INVALID_COVERAGE', 'Independent verification: ' + str(error))

    references = REFERENCE_CASES if cases is None else cases
    try:
        if not isinstance(references, (list, tuple)) or any(not isinstance(row, dict) for row in references):
            raise ValueError('Invalid reference rows')
        validate_identifiers(row.get('id') for row in references)
        for case in references:
            for field in ('area', 'protected', 'density', 'expected'):
                _decimal(case[field])
    except (ValueError, KeyError) as error:
        return _failure('UNAVAILABLE', 'REFERENCE_UNAVAILABLE',
                        'Independent verification unavailable: ' + str(error))

    # Validate all identifier sets before building indexes; never lose duplicates.
    indexed_cases = {case['id']: case for case in references}
    indexed_results = {row['id']: row for row in comparison}
    rows, findings = [], []
    for identifier, name, area, protected, density in sorted(dataset):
        actual = indexed_results[identifier]
        row = {'id': identifier, 'expected': None,
               'legacy': _display(actual.get('legacy')), 'modern': _display(actual.get('modern')),
               'legacy_status': 'NOT_RUN', 'modern_status': 'NOT_RUN', 'status': 'FAIL'}
        case = indexed_cases.get(identifier)
        if case is None:
            code, message = 'MISSING_EXPECTATION', 'No approved expectation for ' + identifier
        elif tuple(_decimal(value) for value in (area, protected, density)) != tuple(
                _decimal(case[field]) for field in ('area', 'protected', 'density')):
            code, message = 'INPUT_MISMATCH', 'Oracle input mismatch for ' + identifier
        else:
            expected = _decimal(case['expected'])
            row['expected'] = _number(expected)
            for system in ('legacy', 'modern'):
                try:
                    matches = _decimal(actual.get(system)) == expected
                except ValueError:
                    matches = False
                row[system + '_status'] = 'PASS' if matches else 'FAIL'
            if row['legacy_status'] == row['modern_status'] == 'PASS':
                row['status'] = 'PASS'
                code, message = 'VERIFIED', 'Independent verification passed for ' + identifier
            else:
                code, message = 'VALUE_MISMATCH', 'Independent verification failed for ' + identifier
                message += ': expected ' + str(row['expected']) + ', legacy ' + str(row['legacy']) + ', modern ' + str(row['modern'])
        row.update(code=code, reason=message)
        rows.append(row)
        if row['status'] != 'PASS':
            findings.append(_finding(code, message, id=identifier, expected=row['expected'],
                                     legacy=row['legacy'], modern=row['modern']))
    passed = bool(rows) and all(row['status'] == 'PASS' for row in rows)
    if passed:
        findings.append(_finding('VERIFIED', 'Independent verification passed (' + ORACLE_VERSION + ')'))
    return {'version': ORACLE_VERSION, 'status': 'PASS' if passed else 'FAIL',
            'rows': rows, 'findings': findings}
