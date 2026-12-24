"""Finite v6 source-pack recovery and language-name separation.

Usage: python scripts/newfinitev6.py <public it-terminology package directory>
The exact v5 archive is the only baseline; later bundles are never rewritten.
"""
import copy
import hashlib
import json
import pathlib
import sys

DATA = pathlib.Path(__file__).resolve().parents[1]
LANGUAGES = ('Rust', 'TypeScript', 'JavaScript', 'Python', 'Go', 'Java',
             'C++', 'C#', 'Kotlin', 'Swift', 'Bash', 'PowerShell')


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    source = pathlib.Path(sys.argv[1]).resolve()
    manifest_path = DATA / 'bundled-provenance.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8-sig'))
    assert manifest['bundleVersion'] in (5, 6), 'Finite updater refuses later bundles'
    if manifest['bundleVersion'] == 6:
        print('Bundle v6 already applied; no files changed')
        return
    files = sorted(DATA.glob('common.*.json'))
    assert len(files) == 22
    archive = DATA / 'baselines' / 'v5'
    archive.mkdir(parents=True, exist_ok=True)
    # Archive byte-for-byte before changing any current definitions.
    for file in [*files, manifest_path]:
        target = archive / file.name
        if target.exists():
            assert target.read_bytes() == file.read_bytes(), f'Unexpected v5 archive: {file.name}'
        else:
            target.write_bytes(file.read_bytes())
    documents = {file.stem: json.loads(file.read_text(encoding='utf-8-sig')) for file in files}
    originals = copy.deepcopy(documents)
    registry = {}
    for doc in documents.values():
        for term in doc['terms']:
            if term['id'] in registry:
                assert registry[term['id']] == term, f'Diverging v5 definition: {term["id"]}'
            registry[term['id']] = term
    source_documents = {}
    for row in manifest['sources']:
        path = source / row['file']
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row['sha256'], f'Unreviewed source: {row["file"]}'
        source_documents[row['dictionaryId']] = json.loads(raw.decode('utf-8-sig'))
    assert len(source_documents) == 10
    mapping = {(row['dictionaryId'], row['termId']): row['bundledTermId'] for row in manifest['mappings']}
    for ident in ('common.ai-agents', 'common.ai-general'):
        incoming = copy.deepcopy(source_documents[ident])
        incoming['projectId'] = None
        incoming['terms'] = [copy.deepcopy(registry[mapping[(ident, term['id'])]]) for term in incoming['terms']]
        assert len({term['id'] for term in incoming['terms']}) == len(incoming['terms'])
        documents[ident] = incoming
    language_terms = {}
    moved = []
    for ident in ('common.it-general', 'common.it-development'):
        doc = documents[ident]
        for term in doc['terms']:
            if term['canonical'] in LANGUAGES:
                language_terms[term['canonical']] = copy.deepcopy(term)
                moved.append({'fromDictionaryId': ident, 'termId': term['id'], 'canonical': term['canonical'],
                              'toDictionaryId': 'common.programming-languages'})
        doc['terms'] = [term for term in doc['terms'] if term['canonical'] not in LANGUAGES]
        doc['revision'] += 1
    assert set(language_terms) == set(LANGUAGES)
    documents['common.it-general']['name'] = source_documents['common.it-general']['name']
    documents['common.it-general']['description'] = source_documents['common.it-general']['description']
    documents['common.programming-languages'] = {
        'schemaVersion': '1', 'id': 'common.programming-languages', 'name': 'Языки программирования: названия',
        'description': 'Только названия языков из общих словарей IT. Подключите этот словарь отдельно, если нужны подсказки с названиями языков. Специализированные словари языков сохранены.',
        'scope': 'common', 'projectId': None, 'revision': 1,
        'terms': [language_terms[name] for name in LANGUAGES],
    }
    for ident, doc in documents.items():
        if originals.get(ident) != doc:
            write(DATA / f'{ident}.json', doc)
    for row in manifest['sources']:
        row['historicalDestinations'] = row['destinations']
        row['destinations'] = [row['dictionaryId']]
        row['title'] = source_documents[row['dictionaryId']]['name']
    for row in manifest['mappings']:
        row['bundledDictionaryId'] = row['dictionaryId']
        if any(item['fromDictionaryId'] == row['dictionaryId'] and item['termId'] == row['bundledTermId'] for item in moved):
            row['bundledDictionaryId'] = 'common.programming-languages'
    manifest['bundleVersion'] = 6
    manifest['policy'] += ' V6 restores one catalog identity per original public source pack, preserves historical AI aggregates and exact v5 REST aliases, and moves only twelve language names from general/development to a separate opt-in pack. Canonical deduplication applies only to provider terms, never catalog dictionaries. Bundled inventory permits explicit preview/import restoration; migrations do not resurrect deleted packs.'
    manifest['sourcePackRecovery'] = {'date': '2026-10-13', 'baselineCoreCommit': 'ff3d02e',
        'newPackIds': ['common.ai-agents', 'common.ai-general', 'common.programming-languages'],
        'languageMoves': moved, 'renamedPack': 'common.it-general', 'bindingsChanged': False,
        'migration': 'Only exact v5 definitions update in place; edited packs receive disconnected .bundle-v6 candidates, deleted packs stay absent.'}
    manifest['bundledDictionaries'] = [{'id': ident, 'revision': doc['revision'], 'terms': len(doc['terms'])}
                                       for ident, doc in sorted(documents.items())]
    for row in manifest['specialistDictionaries']:
        ident = row['dictionaryId']
        row['revision'] = documents[ident]['revision']
        row['sha256'] = hashlib.sha256((DATA / f'{ident}.json').read_bytes()).hexdigest()
    write(manifest_path, manifest)
    print(json.dumps({'bundleVersion': 6, 'dictionaries': len(documents),
        'termOccurrences': sum(len(doc['terms']) for doc in documents.values()), 'uniqueTerms': len(registry),
        'languageNames': len(language_terms)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
