"""Synthetic developer scenarios; expectations are literal REQ-01/02 examples."""
from copy import deepcopy
from decimal import Decimal

FIXTURE_VERSION = 'developer-scenarios-v2'

_BASE = [('F-001', 'Koivula', 12, 2, 100), ('F-002', 'Mäntylä', 8, 0, 120),
         ('F-003', 'Suojametsä', 5, 5, 80)]
_VALUES = [{'id': 'F-001', 'value': '1000'}, {'id': 'F-002', 'value': '960'},
           {'id': 'F-003', 'value': '0'}]
_SCENARIOS = {
    'seeded': {
        'title': 'BUG-001 · Suojelu unohtuu', 'fixed': False, 'dataset': _BASE,
        'description': 'Uusi ERP jättää suojellun pinta-alan vähentämättä. Vertaa tulosta korjattuun skenaarioon.',
        'source': 'REQ-01 · REQ-02',
        'expected': {'approval': False, 'comparison_status': 'FAILED', 'values': _VALUES,
                     'reason': '(12 − 2) × 100 = 1000; (8 − 0) × 120 = 960; (5 − 5) × 80 = 0. '
                               'BUG-001 tuottaa uudessa ERP:ssä 1200 ja 400: poikkeamat 200 ja 400 estävät hyväksynnän.'},
    },
    'fixed': {
        'title': 'Korjattu laskenta', 'fixed': True, 'dataset': _BASE,
        'description': 'Molemmat ERP-versiot vähentävät suojellun pinta-alan ennen tilavuuden laskentaa.',
        'source': 'REQ-01 · REQ-02',
        'expected': {'approval': True, 'comparison_status': 'PASSED', 'values': _VALUES,
                     'reason': '(pinta-ala − suojeltu pinta-ala) × tiheys. Odotukset ovat 1000, 960 ja 0. '
                               'Poikkeamia ei ole, joten palvelin voi hyväksyä vertailun.'},
    },
    'missing-id': {
        'title': 'Puuttuva tunniste', 'fixed': True,
        'dataset': [('', 'Tunnisteeton testikuvio', 12, 2, 100)],
        'description': 'Yhdeltä kuviolta puuttuu tunniste. Laskentaa ei saa jatkaa virheellisellä aineistolla.',
        'source': 'AGENTS.md · Tunnistevalidointi · REQ-02',
        'expected': {'approval': False, 'comparison_status': 'FAILED', 'values': [],
                     'reason': 'Tyhjä tunniste hylätään ennen tietueiden yhdistämistä. '
                               'Odotus: Missing ID, vertailu keskeytyy ja hyväksyntä hylätään.'},
    },
    'duplicate-id': {
        'title': 'Duplikaattitunniste', 'fixed': True,
        'dataset': [('F-001', 'Ensimmäinen testikuvio', 12, 2, 100),
                    ('F-001', 'Toinen testikuvio', 8, 0, 120)],
        'description': 'Kahdella kuviolla on sama tunniste. Kumpikaan tietue ei saa kadota yhdistämisessä.',
        'source': 'AGENTS.md · Tunnistevalidointi · REQ-02',
        'expected': {'approval': False, 'comparison_status': 'FAILED', 'values': [],
                     'reason': 'Tunnisteet tarkistetaan ennen sanakirjamuunnosta. '
                               'Odotus: Duplicate ID F-001, vertailu keskeytyy ja hyväksyntä hylätään.'},
    },
    'nan': {
        'title': 'NaN · Virheellinen numero', 'fixed': True,
        'dataset': [('F-001', 'NaN-testikuvio', float('nan'), 2, 100)],
        'description': 'Pinta-ala on aito numeerinen NaN-arvo. Myös tämän hylkäyksen pitää jäädä audit-lokiin.',
        'source': 'AGENTS.md · Numeerinen validointi ja SQLite-loki · REQ-02',
        'expected': {'approval': False, 'comparison_status': 'FAILED', 'values': [],
                     'reason': 'NaN ei ole äärellinen luku. Odotus: Non-finite numeric value for F-001. '
                               'Vertailu keskeytyy, hyväksyntä hylätään ja tapahtuma tallennetaan.'},
    },
    'decimal': {
        'title': 'Decimal · Tarkka desimaalilaskenta', 'fixed': True,
        'dataset': [('F-DEC', 'Desimaalitestikuvio', Decimal('0.3'), Decimal('0.1'), Decimal('3'))],
        'description': 'Lähtöarvot käsitellään palvelimella Decimal-lukuina. Tulos esitetään täsmällisesti.',
        'source': 'REQ-01 · REQ-02 · AGENTS.md Decimal',
        'expected': {'approval': True, 'comparison_status': 'PASSED',
                     'values': [{'id': 'F-DEC', 'value': '0.6'}],
                     'reason': '(0.3 − 0.1) × 3 = 0.6. Odotus on täsmälleen 0.6 molemmissa versioissa. '
                               'Esimerkki ei määritä yleistä pyöristyspolitiikkaa.'},
    },
    'both-wrong': {
        'title': 'Molemmat väärässä · Yhteinen laskentavirhe', 'fixed': False,
        'shared_defect': True, 'dataset': _BASE,
        'description': 'Molemmat ERP-versiot jättävät suojelun vähentämättä. Tulokset ovat samat, mutta väärät.',
        'source': 'REQ-01 · REQ-02 · Hyväksytty riippumattoman tarkistuksen sopimus',
        'expected': {'approval': False, 'comparison_status': 'FAILED', 'values': _VALUES,
                     'reason': 'ERP-vertailu antaa PASS: molemmat tuottavat 1200, 960 ja 400. '
                               'Riippumattomat odotukset ovat 1000, 960 ja 0. '
                               'Kaksi väärää tulosta havaitaan ja palvelinhyväksyntä hylätään.'},
    },
}


def get_scenario(identifier):
    if identifier not in _SCENARIOS:
        raise ValueError('Unknown developer scenario')
    return deepcopy({'id': identifier, 'fixture_version': FIXTURE_VERSION, **_SCENARIOS[identifier]})


def list_scenarios():
    result = []
    for identifier in _SCENARIOS:
        scenario = get_scenario(identifier)
        rows = scenario.pop('dataset')
        # Display text is not fed back into the validator or calculator.
        scenario['inputs'] = [dict(zip(('id', 'name', 'area', 'protected', 'density'),
                                      [str(value) for value in row])) for row in rows]
        if identifier == 'nan':
            scenario['inputs'][0]['area'] = 'NaN (float)'
        result.append(scenario)
    return result
