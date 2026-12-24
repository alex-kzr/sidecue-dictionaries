"""Finite v5 update for user-authored repository REST aliases; never rewrite later bundles."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVISIONS = {'common.it-general': 3, 'common.it-integrations': 3, 'common.it-architecture': 2}
REST_ALIASES = ['рест', 'рэст']
REST_API_ALIASES = ['рест апи', 'рест эй пи ай', 'рэст апи', 'рэст  эй пи ай']


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    manifest_path = ROOT / 'bundled-provenance.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    assert manifest['bundleVersion'] in (4, 5), 'Historical updater refuses later bundles'
    files = sorted(ROOT.glob('common.*.json'))
    assert len(files) == 22
    documents = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in files}
    old = {p.stem: json.loads((ROOT/'baselines/v4'/p.name).read_text(encoding='utf-8')) for p in files}
    if manifest['bundleVersion'] == 5:
        for ident, revision in REVISIONS.items():
            assert documents[ident]['revision'] == revision
            assert next(t for t in documents[ident]['terms'] if t['id'] == 'tech.rest')['aliases'] == REST_ALIASES
        assert next(t for t in documents['common.it-integrations']['terms'] if t['id'] == 'tech.rest-api')['aliases'] == REST_API_ALIASES
        print('Repository aliases v5 already applied; no files changed')
        return
    assert json.loads((ROOT/'baselines/v4/bundled-provenance.json').read_text(encoding='utf-8'))['bundleVersion'] == 4
    # Guard exact source edits. No unrelated field/term/revision is silently replaced.
    for ident, doc in documents.items():
        expected = json.loads(json.dumps(old[ident]))
        if ident in ('common.it-general', 'common.it-integrations'):
            next(t for t in expected['terms'] if t['id'] == 'tech.rest')['aliases'] = REST_ALIASES
        if ident == 'common.it-integrations':
            next(t for t in expected['terms'] if t['id'] == 'tech.rest-api')['aliases'] = REST_API_ALIASES
        assert doc == expected, f'Preserve unexpected repository edits: {ident}'
    for ident, revision in REVISIONS.items():
        doc = documents[ident]
        next(t for t in doc['terms'] if t['id'] == 'tech.rest')['aliases'] = REST_ALIASES
        doc['revision'] = revision
        write(ROOT/f'{ident}.json', doc)
    for row in manifest['bundledDictionaries']:
        if row['id'] in REVISIONS:
            row['revision'] = REVISIONS[row['id']]
    for row in manifest['specialistDictionaries']:
        ident = row['dictionaryId']
        if ident in REVISIONS:
            row['revision'] = REVISIONS[ident]
            row['sha256'] = hashlib.sha256((ROOT/f'{ident}.json').read_bytes()).hexdigest()
    manifest['bundleVersion'] = 5
    manifest['policy'] += ' V5 incorporates user-authored repository REST/REST API aliases, retaining exact alias whitespace. The shared REST definition is synchronized in general, integrations and architecture; only their revisions advance. Canonical hints and all other terms/packs stay unchanged. Safe v4 baseline comparison preserves database edits/deletions, bindings and frozen session receipts.'
    manifest['repositoryAliasUpdate'] = {
        'date': '2026-10-13', 'baselineCommit': '4960faa324db9c82a4e28b396691e9f9edee6611',
        'sourceFiles': ['common.it-general.json', 'common.it-integrations.json'],
        'sharedDefinitionPropagation': ['common.it-architecture.json'],
        'revisions': REVISIONS, 'aliases': {'tech.rest': REST_ALIASES, 'tech.rest-api': REST_API_ALIASES},
        'canonicalHintsChanged': False, 'source': 'Explicit user repository edits; no transcript substitution',
    }
    for row in manifest['termOrigins']:
        if row['termId'] in ('tech.rest','tech.rest-api'):
            row['origins'].append({'package': 'User repository alias corrections v5', 'termId': row['termId'], 'reviewedDate': '2026-10-13', 'repositoryFiles': manifest['repositoryAliasUpdate']['sourceFiles']})
    write(manifest_path, manifest)
    for name in ('research-specialists.json', 'research-integrations-react.json'):
        p = ROOT/name
        if not p.exists():
            continue
        research = json.loads(p.read_text(encoding='utf-8'))
        changed = False
        for row in research.get('dictionaries', []):
            ident = row['dictionaryId']
            if ident in REVISIONS:
                row['revision'] = REVISIONS[ident]
                changed = True
        if changed:
            write(p, research)
    print(json.dumps({'bundleVersion': 5, 'dictionaries': 22, 'termOccurrences': 987, 'uniqueTerms': 909, 'revisions': REVISIONS}, ensure_ascii=False))


if __name__ == '__main__':
    main()
