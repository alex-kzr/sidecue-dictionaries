"""Rebuild the public bundled corpus from an explicitly supplied common-only source.

Usage: python scripts/enrich-dictionaries.py <it-terminology package directory>
No project dictionaries or other files are copied into the repository.
"""
import copy
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = pathlib.Path(sys.argv[1]).resolve()
DATA = ROOT
provenance_path = DATA / 'bundled-provenance.json'
if provenance_path.exists():
    current_provenance = json.loads(provenance_path.read_text(encoding='utf-8-sig'))
    if current_provenance.get('bundleVersion', 0) > 2:
        raise SystemExit(
            'Historical v2 generator refused: the v3 corpus requires the new '
            'versioned workflow; current dictionaries and provenance were not changed.'
        )
BASE = DATA / 'baselines' / 'v1'
BASE.mkdir(parents=True, exist_ok=True)
OLD_IDS = ['common.it-general', 'common.ai-foundations', 'common.ai-llm', 'common.ai-engineering']
for key in OLD_IDS:
    baseline = BASE / f'{key}.json'
    if not baseline.exists():
        raw = (DATA / f'{key}.json').read_bytes()
        assert json.loads(raw)['revision'] == 1, 'Archive v1 before enriching'
        baseline.write_bytes(raw)
old = [json.loads((BASE / f'{key}.json').read_text(encoding='utf-8-sig')) for key in OLD_IDS]

def norm(value):
    # Typography only: do not equate Tokenizer/tokenization, inference/training, etc.
    return re.sub(r'[\s\-–—]+', '', value).casefold()

sources = []
for filename in sorted((SOURCE / 'common').glob('*.json')):
    raw = filename.read_bytes()
    dictionary = json.loads(raw.decode('utf-8-sig'))
    assert dictionary['scope'] == 'common' and dictionary.get('projectId') is None
    assert dictionary['schemaVersion'] == '1'
    for term in dictionary['terms']:
        assert term['canonical'].strip() == term['canonical']
        assert not re.search(r'[,;:\x00-\x1f]', term['canonical'])
        assert len(term['canonical'].encode()) <= 256
    sources.append((filename, dictionary, hashlib.sha256(raw).hexdigest()))
assert len(sources) == 10, 'Review changed input inventory before rebuilding'

registry = {}
id_canon = {}
origins = {}
memberships = {}
for dictionary in old:
    for term in dictionary['terms']:
        key = norm(term['canonical'])
        assert key not in registry and term['id'] not in id_canon
        registry[key] = copy.deepcopy(term)
        id_canon[term['id']] = key
        memberships[key] = dictionary['id']
        origins[key] = [{'package': 'SD bundled v1', 'dictionaryId': dictionary['id'], 'termId': term['id']}]

source_conflicts = {}
seen_definitions = {}
mapping = []
for filename, dictionary, sha in sources:
    for incoming in dictionary['terms']:
        key = norm(incoming['canonical'])
        previous_key = id_canon.get(incoming['id'])
        assert previous_key is None or previous_key == key, f"Ambiguous ID {incoming['id']}"
        definition = json.dumps(incoming, sort_keys=True, ensure_ascii=False)
        previous = seen_definitions.get(incoming['id'])
        if previous and previous != definition:
            source_conflicts.setdefault(incoming['id'], []).append(dictionary['id'])
        seen_definitions[incoming['id']] = definition
        id_canon[incoming['id']] = key
        if key not in registry:
            registry[key] = copy.deepcopy(incoming)
            registry[key]['description'] = incoming.get('description')
            origins[key] = []
        else:
            merged = registry[key]
            aliases = {re.sub(r'\s+', ' ', item).casefold(): item for item in merged['aliases']}
            for item in incoming['aliases']:
                aliases.setdefault(re.sub(r'\s+', ' ', item).casefold(), item)
            merged['aliases'] = list(aliases.values())
            merged['priority'] = max(merged['priority'], incoming['priority'])
            if not merged.get('description'):
                merged['description'] = incoming.get('description')
        origin = {'package': 'it-terminology', 'file': filename.relative_to(SOURCE).as_posix(), 'dictionaryId': dictionary['id'], 'termId': incoming['id']}
        origins[key].append(origin)
        mapping.append({**origin, 'bundledTermId': registry[key]['id'], 'canonical': registry[key]['canonical']})

output = {dictionary['id']: copy.deepcopy(dictionary) for dictionary in old}
for dictionary in output.values():
    dictionary['revision'] = 2
    dictionary['terms'] = [registry[norm(term['canonical'])] for term in dictionary['terms']]
    dictionary['description'] = (dictionary.get('description') or '') + ' Дополнен общими терминами пакета it-terminology; происхождение описано в bundled-provenance.json.'
speech = {'asr', 'stt', 'tts', 'deepgram', 'whisper'}
destinations = {}
for filename, dictionary, sha in sources:
    if dictionary['id'].startswith('common.it-'):
        destination = dictionary['id']
        if destination not in output:
            output[destination] = {**dictionary, 'projectId': None, 'terms': []}
    for incoming in dictionary['terms']:
        key = norm(incoming['canonical'])
        if dictionary['id'] == 'common.ai-agents':
            destination = 'common.ai-engineering'
        elif dictionary['id'] == 'common.ai-general':
            destination = memberships.get(key, 'common.ai-engineering' if key in speech else 'common.ai-llm')
        else:
            destination = dictionary['id']
        entries = output[destination]['terms']
        term = registry[key]
        if not any(entry['id'] == term['id'] for entry in entries):
            entries.append(term)
        destinations.setdefault(dictionary['id'], set()).add(destination)
for dictionary in output.values():
    assert len(dictionary['terms']) <= 1000
    assert len({term['id'] for term in dictionary['terms']}) == len(dictionary['terms'])
    (DATA / f"{dictionary['id']}.json").write_text(json.dumps(dictionary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
manifest = {
    'bundleVersion': 2,
    'sourcePackage': 'it-terminology (user supplied common terminology)',
    'licenseStatus': 'No LICENSE or attribution owner was supplied with the source package; no new license is assigned. Only user-authorized common terminology is included. Project/private files are excluded.',
    'policy': 'Existing SD term IDs and canonical spelling retained; typography-normalized equivalents reuse IDs. Aliases unioned by case/whitespace, priority=max, existing description preferred. All occurrences share identical definitions. Aliases never rewrite transcript or go to ASR.',
    'sources': [{'file': file.relative_to(SOURCE).as_posix(), 'sha256': sha, 'dictionaryId': dictionary['id'], 'revision': dictionary['revision'], 'terms': len(dictionary['terms']), 'destinations': sorted(destinations[dictionary['id']])} for file, dictionary, sha in sources],
    'sourceTerms': sum(len(dictionary['terms']) for _, dictionary, _ in sources),
    'resolvedSourceDefinitionConflicts': [{'termId': key, 'sourceDictionaries': sorted({dictionary['id'] for _, dictionary, _ in sources if any(term['id'] == key for term in dictionary['terms'])}), 'resolution': 'Shared canonical definition; union aliases, max priority, preferred existing/first description'} for key in sorted(source_conflicts)],
    'bundledDictionaries': [{'id': dictionary['id'], 'revision': dictionary['revision'], 'terms': len(dictionary['terms'])} for dictionary in output.values()],
    'uniqueTerms': len(registry),
    'mappings': mapping,
    'termOrigins': [{'termId': registry[key]['id'], 'origins': origins[key]} for key in sorted(registry)],
}
(DATA / 'bundled-provenance.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: manifest[key] for key in ['sourceTerms', 'uniqueTerms', 'bundledDictionaries']}, ensure_ascii=False))
