"""Finite v4 corpus edit; archive v3 first and preserve every prior definition."""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TERM = {'id': 'tech.rest-api', 'canonical': 'REST API',
        'aliases': ['рест апи', 'рест эй пи ай'],
        'description': 'Программный интерфейс, построенный в стиле REST.',
        'enabled': True, 'priority': 100}
SOURCES = ['https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-design',
           'https://developers.deepgram.com/docs/keyterm']

def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def main():
    manifest_path = ROOT / 'bundled-provenance.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    pack_path = ROOT / 'common.it-integrations.json'
    pack = json.loads(pack_path.read_text(encoding='utf-8'))
    if manifest['bundleVersion'] == 4:
        assert pack['revision'] == 2 and TERM in pack['terms']
        print('REST API v4 already applied; no files changed')
        return
    assert manifest['bundleVersion'] == 3
    baseline = ROOT / 'baselines/v3'
    files = list(ROOT.glob('common.*.json'))
    assert len(files) == 22
    for path in files:
        assert path.read_bytes() == (baseline / path.name).read_bytes(), path.name
    assert manifest_path.read_bytes() == (baseline / manifest_path.name).read_bytes()
    assert pack['revision'] == 1 and len(pack['terms']) == 48
    assert all(term['id'] != TERM['id'] and term['canonical'].casefold() != 'rest api'
               for path in files for term in json.loads(path.read_text(encoding='utf-8'))['terms'])
    old_terms = copy.deepcopy(pack['terms'])
    pack['revision'] = 2
    pack['terms'].insert(2, copy.deepcopy(TERM))
    assert [term for term in pack['terms'] if term['id'] != TERM['id']] == old_terms
    write(pack_path, pack)
    research_path = ROOT / 'research-integrations-react.json'
    research = json.loads(research_path.read_text(encoding='utf-8'))
    row = next(row for row in research['dictionaries'] if row['dictionaryId'] == pack['id'])
    row.update(terms=49, revision=2, status='enriched')
    row['origins'].insert(2, {'termId': TERM['id'], 'canonical': TERM['canonical'], 'definition': 'curated-v4'})
    row['primarySources'] = list(dict.fromkeys([*row['primarySources'], *SOURCES]))
    write(research_path, research)
    manifest['bundleVersion'] = 4
    manifest['policy'] += ' V4 adds the exact REST API phrase to integrations at revision 2; all prior term objects remain unchanged, including Rust, REST and API. Aliases never rewrite raw transcript. Historical session prompts remain frozen.'
    manifest['uniqueTerms'] = 909
    row = next(row for row in manifest['bundledDictionaries'] if row['id'] == pack['id'])
    row.update(terms=49, revision=2)
    row = next(row for row in manifest['specialistDictionaries'] if row['dictionaryId'] == pack['id'])
    row.update(terms=49, revision=2, status='enriched', sha256=hashlib.sha256(pack_path.read_bytes()).hexdigest())
    row['origins'].insert(2, {'termId': TERM['id'], 'canonical': TERM['canonical'], 'definition': 'curated-v4'})
    row['primarySources'] = list(dict.fromkeys([*row['primarySources'], *SOURCES]))
    manifest['termOrigins'].append({'termId': TERM['id'], 'origins': [{
        'package': 'SD REST phrase correction v4', 'dictionaryId': pack['id'],
        'termId': TERM['id'], 'primarySources': SOURCES, 'reviewedDate': '2026-10-12'}]})
    manifest['termOrigins'].sort(key=lambda row: row['termId'])
    write(manifest_path, manifest)
    print(json.dumps({'bundleVersion': 4, 'packs': 22, 'termOccurrences': 987,
                      'uniqueTerms': 909, 'integrationRevision': 2, 'integrationTerms': 49}))

if __name__ == '__main__':
    main()
