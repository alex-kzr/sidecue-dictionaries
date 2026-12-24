"""Generate the integration/React packs and audit the finite v3 specialist corpus.

Other specialist files are curated alongside this script. Existing v2 documents are
never rewritten: shared canonical terms reuse the complete shipped definition.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INTEGRATIONS = [
    ('api', 'API', 'эй пи ай', 'Контракт программного взаимодействия.', 100),
    ('rest', 'REST', 'рест', 'Архитектурный стиль доступа к ресурсам.', 96),
    ('grpc', 'gRPC', 'джи ар пи си', 'RPC с описанием сервисов и типизированными сообщениями.', 96),
    ('http', 'HTTP', 'эйч ти ти пи', 'Протокол запросов и ответов веба.', 94),
    ('https', 'HTTPS', 'эйч ти ти пи эс', 'HTTP поверх защищённого транспорта TLS.', 91),
    ('websocket', 'WebSocket', 'веб сокет', 'Двунаправленный обмен по постоянному соединению.', 94),
    ('openapi', 'OpenAPI', 'оупен эй пи ай', 'Машиночитаемое описание HTTP API.', 98),
    ('json-schema', 'JSON Schema', 'джейсон схема', 'Схема структуры и ограничений JSON.', 92),
    ('protobuf', 'Protocol Buffers', 'протокол баферс', 'Схемы и бинарная сериализация сообщений.', 92),
    ('asyncapi', 'AsyncAPI', 'асинк эй пи ай', 'Описание API обмена сообщениями и событий.', 88),
    ('synchronous', 'Synchronous Call', 'синхронный вызов', 'Вызов с ожиданием результата операции.', 77),
    ('asynchronous', 'Asynchronous Message', 'асинхронное сообщение', 'Передача сообщения без ожидания обработки получателем.', 77),
    ('request-reply', 'Request-Reply', 'реквест реплай', 'Обмен запросом и коррелированным ответом.', 85),
    ('pubsub', 'Publish-Subscribe', 'паблиш сабскрайб', 'Доставка публикаций подписчикам по темам.', 88),
    ('event-driven', 'Event-driven Architecture', 'ивент дривен архитектура', 'Взаимодействие компонентов через события.', 87),
    ('message-broker', 'Message Broker', 'месседж брокер', 'Посредник маршрутизации и хранения сообщений.', 87),
    ('kafka', 'Kafka', 'кафка', 'Платформа распределённых потоков событий.', 97),
    ('rabbitmq', 'RabbitMQ', 'рэббит эм кью', 'Брокер сообщений с очередями и маршрутизацией.', 97),
    ('amqp', 'AMQP', 'эй эм кью пи', 'Протокол взаимодействия с брокером сообщений.', 89),
    ('consumer-group', 'Consumer Group', 'консьюмер груп', 'Группа потребителей с распределением партиций Kafka.', 85),
    ('acknowledgement', 'Acknowledgement', 'экноледжмент', 'Подтверждение получения или обработки доставки.', 86),
    ('publisher-confirms', 'Publisher Confirms', 'паблишер конфёрмс', 'Подтверждение брокером публикации RabbitMQ.', 83),
    ('dead-letter', 'Dead Letter Queue', 'дэд леттер кью', 'Очередь сообщений, требующих отдельной обработки ошибок.', 86),
    ('at-least-once', 'At-least-once', 'эт лист уанс', 'Семантика доставки с возможными повторами.', 88),
    ('at-most-once', 'At-most-once', 'эт моуст уанс', 'Семантика доставки с возможными потерями.', 78),
    ('idempotency', 'Idempotency', 'идемпотенси', 'Повтор операции не добавляет нового эффекта.', 97),
    ('idempotency-key', 'Idempotency Key', 'идемпотенси ки', 'Ключ распознавания повторного логического запроса.', 96),
    ('deduplication', 'Deduplication', 'дедупликация', 'Обнаружение повторных сообщений или операций.', 84),
    ('retry', 'Retry', 'ретрай', 'Повтор временно неудавшейся операции.', 96),
    ('backoff', 'Exponential Backoff', 'экспоненшал бэкоф', 'Увеличение задержки между повторными попытками.', 90),
    ('jitter', 'Jitter', 'джиттер', 'Случайная добавка к задержке повторов.', 80),
    ('timeout', 'Timeout', 'таймаут', 'Ограничение времени ожидания операции.', 96),
    ('deadline', 'Deadline', 'дедлайн', 'Предельный срок выполнения RPC.', 83),
    ('circuit-breaker', 'Circuit Breaker', 'сёркит брейкер', 'Временная блокировка вызовов при устойчивых сбоях.', 96),
    ('backpressure', 'Backpressure', 'бэкпрешер', 'Ограничение входящего потока скоростью потребителя.', 86),
    ('outbox', 'Transactional Outbox', 'транзакционный аутбокс', 'Запись изменения и исходящего сообщения одной транзакцией.', 93),
    ('webhook', 'Webhook', 'веб хук', 'HTTP уведомление о событии на адрес подписчика.', 96),
    ('oauth', 'OAuth', 'оу аут', 'Делегирование доступа через выдачу токенов.', 95),
    ('client-credentials', 'Client Credentials', 'клиент креденшелс', 'OAuth поток для доступа от имени клиента.', 85),
    ('jwt', 'JWT', 'джей дабл ю ти', 'Формат токена с набором утверждений.', 91),
    ('mtls', 'mTLS', 'эм ти эл эс', 'Взаимная аутентификация участников TLS.', 87),
    ('hmac', 'HMAC', 'эйч мак', 'Аутентификатор сообщения с общим секретом.', 83),
    ('correlation-id', 'Correlation ID', 'коррелейшн ай ди', 'Идентификатор связи запросов и сообщений.', 84),
    ('schema-evolution', 'Schema Evolution', 'схема эволюшн', 'Изменение схемы с учётом читателей и писателей.', 86),
    ('backward-compatibility', 'Backward Compatibility', 'бэквард компатибилити', 'Сохранение работы прежних клиентов или схем.', 86),
    ('contract-test', 'Contract Test', 'контракт тест', 'Проверка соглашения между участниками интеграции.', 83),
    ('pagination', 'Pagination', 'пэджинация', 'Получение больших результатов отдельными страницами.', 75),
    ('rate-limiting', 'Rate Limiting', 'рейт лимитинг', 'Ограничение частоты запросов клиента.', 85),
]

REACT = [
    ('react', 'React', 'реакт', 'Библиотека построения пользовательских интерфейсов.', 100),
    ('jsx', 'JSX', 'джей эс икс', 'Синтаксис записи разметки внутри JavaScript.', 98),
    ('component', 'React Component', 'реакт компонент', 'Компонент, возвращающий представление интерфейса.', 88),
    ('props', 'Props', 'пропс', 'Данные, передаваемые компоненту родителем.', 96),
    ('state', 'React State', 'реакт стейт', 'Память компонента между рендерами.', 89),
    ('hook', 'React Hook', 'реакт хук', 'API подключения возможностей React к компоненту.', 90),
    ('use-state', 'useState', 'юз стейт', 'Хук состояния компонента.', 100),
    ('use-effect', 'useEffect', 'юз эффект', 'Синхронизация компонента с внешней системой.', 100),
    ('use-ref', 'useRef', 'юз реф', 'Хранилище изменяемой ссылки между рендерами.', 97),
    ('use-context', 'useContext', 'юз контекст', 'Чтение контекста ближайшего провайдера.', 95),
    ('use-reducer', 'useReducer', 'юз редьюсер', 'Управление состоянием через функцию редьюсера.', 93),
    ('use-memo', 'useMemo', 'юз мемо', 'Кэширование результата вычисления между рендерами.', 96),
    ('use-callback', 'useCallback', 'юз колбэк', 'Кэширование определения функции между рендерами.', 95),
    ('use-id', 'useId', 'юз ай ди', 'Создание уникальных идентификаторов доступности.', 84),
    ('use-layout-effect', 'useLayoutEffect', 'юз лейаут эффект', 'Эффект, выполняемый до перерисовки браузером.', 90),
    ('use-transition', 'useTransition', 'юз транзишн', 'Пометка обновления состояния как перехода.', 91),
    ('use-deferred-value', 'useDeferredValue', 'юз диферд вэлью', 'Отложенное обновление части интерфейса.', 86),
    ('use-sync-external-store', 'useSyncExternalStore', 'юз синк экстернал стор', 'Подписка на снимок внешнего хранилища.', 89),
    ('use-imperative-handle', 'useImperativeHandle', 'юз императив хэндл', 'Настройка интерфейса, доступного через ref.', 83),
    ('use-action-state', 'useActionState', 'юз экшен стейт', 'Состояние, связанное с результатом действия.', 88),
    ('use-optimistic', 'useOptimistic', 'юз оптимистик', 'Оптимистическое представление во время действия.', 86),
    ('use-form-status', 'useFormStatus', 'юз форм статус', 'Чтение статуса отправки родительской формы.', 83),
    ('context', 'React Context', 'реакт контекст', 'Передача данных через дерево компонентов.', 90),
    ('create-context', 'createContext', 'криэйт контекст', 'Создание объекта контекста.', 89),
    ('memo', 'React.memo', 'реакт мемо', 'Пропуск рендера при неизменившихся props.', 92),
    ('lazy', 'React.lazy', 'реакт лейзи', 'Отложенная загрузка определения компонента.', 88),
    ('suspense', 'Suspense', 'саспенс', 'Резервный интерфейс на время ожидания потомков.', 94),
    ('strict-mode', 'StrictMode', 'стрикт мод', 'Дополнительные проверки компонентов в разработке.', 88),
    ('fragment', 'Fragment', 'фрагмент', 'Группировка элементов без дополнительного DOM узла.', 84),
    ('profiler', 'Profiler', 'профайлер', 'Измерение времени рендера дерева компонентов.', 82),
    ('create-root', 'createRoot', 'криэйт рут', 'Создание клиентского корня React в DOM.', 93),
    ('hydrate-root', 'hydrateRoot', 'хайдрейт рут', 'Подключение React к серверной HTML разметке.', 91),
    ('create-portal', 'createPortal', 'криэйт портал', 'Рендер потомков в другую часть DOM.', 87),
    ('flush-sync', 'flushSync', 'флаш синк', 'Принудительное синхронное завершение обновлений.', 76),
    ('controlled', 'Controlled Component', 'контролд компонент', 'Компонент ввода со значением из состояния React.', 87),
    ('uncontrolled', 'Uncontrolled Component', 'анконтролд компонент', 'Компонент ввода со значением, хранимым в DOM.', 82),
    ('lifting-state', 'Lifting State Up', 'лифтинг стейт ап', 'Перенос общего состояния в общего родителя.', 82),
    ('effect-cleanup', 'Effect Cleanup', 'эффект клинап', 'Освобождение ресурсов предыдущего эффекта.', 90),
    ('dependency-array', 'Dependency Array', 'дипенденси эррей', 'Список зависимостей для повторного выполнения хука.', 88),
    ('key', 'React Key', 'реакт ки', 'Стабильная идентичность элемента среди соседей.', 87),
    ('hydration', 'Hydration', 'хайдрация', 'Присоединение поведения к серверной разметке.', 85),
    ('server-component', 'Server Component', 'сервер компонент', 'Компонент, исполняемый в серверной среде.', 88),
    ('client-component', 'Client Component', 'клиент компонент', 'Компонент в клиентской части приложения.', 85),
    ('error-boundary', 'Error Boundary', 'эррор баундари', 'Граница обработки ошибок рендера потомков.', 89),
]

def normalize(value):
    return ' '.join(value.split()).casefold()

def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def create_pack(identifier, name, description, prefix, rows, shipped):
    terms, origins = [], []
    for suffix, canonical, alias, meaning, priority in rows:
        shared = shipped.get(normalize(canonical))
        term = copy.deepcopy(shared) if shared else {
            'id': f'{prefix}.{suffix}', 'canonical': canonical, 'aliases': [alias],
            'description': meaning, 'enabled': True, 'priority': priority,
        }
        terms.append(term)
        origins.append({'termId': term['id'], 'canonical': term['canonical'],
                        'definition': 'reused-v2' if shared else 'curated-v3'})
    pack = {'schemaVersion': '1', 'id': identifier, 'name': name,
            'description': description, 'scope': 'common', 'projectId': None,
            'revision': 1, 'terms': terms}
    write_json(ROOT / f'{identifier}.json', pack)
    return origins

def main():
    old_names = ['common.it-general', 'common.ai-foundations', 'common.ai-llm',
                 'common.ai-engineering', 'common.it-architecture', 'common.it-databases',
                 'common.it-development', 'common.it-devops', 'common.it-git',
                 'common.it-security', 'common.it-slang-ru']
    shipped = {}
    for name in old_names:
        document = json.loads((ROOT / f'{name}.json').read_text(encoding='utf-8'))
        for term in document['terms']:
            key = normalize(term['canonical'])
            if key in shipped and shipped[key] != term:
                raise ValueError(f'Pre-existing differing canonical definition: {key}')
            shipped[key] = term
    integrations = create_pack('common.it-integrations', 'IT: интеграции',
        'API, протоколы, контракты, события, доставка, устойчивость и аутентификация интеграций.',
        'integration', INTEGRATIONS, shipped)
    react = create_pack('common.frontend-react', 'Frontend: React',
        'React как библиотека интерфейсов: компоненты, хуки, эффекты, DOM и серверный рендеринг.',
        'react', REACT, shipped)
    write_json(ROOT / 'research-integrations-react.json', {
        'reviewedDate': '2026-10-12',
        'authorship': 'New concise definitions curated for SD; primary sources verify names and meaning. No documentation prose copied.',
        'dictionaries': [
            {'dictionaryId': 'common.it-integrations', 'terms': len(integrations), 'origins': integrations,
             'primarySources': [
                 'https://spec.openapis.org/oas/v3.2.0.html',
                 'https://www.asyncapi.com/docs/reference/specification/v3.0.0',
                 'https://grpc.io/docs/what-is-grpc/core-concepts/',
                 'https://www.rabbitmq.com/docs/confirms',
                 'https://www.rabbitmq.com/docs/dlx',
                 'https://kafka.apache.org/43/design/design/',
                 'https://learn.microsoft.com/en-us/azure/architecture/patterns/retry',
                 'https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker',
                 'https://www.rfc-editor.org/rfc/rfc6749',
                 'https://www.rfc-editor.org/rfc/rfc7519',
                 'https://www.rfc-editor.org/rfc/rfc8446',
                 'https://datatracker.ietf.org/doc/html/rfc9110',
                 'https://datatracker.ietf.org/doc/html/rfc8446',
                 'https://datatracker.ietf.org/doc/html/rfc2104',
                 'https://protobuf.dev/overview/',
                 'https://json-schema.org/overview/what-is-jsonschema',
                 'https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos']},
            {'dictionaryId': 'common.frontend-react', 'terms': len(react), 'origins': react,
             'primarySources': [
                 'https://react.dev/reference/react',
                 'https://react.dev/reference/react-dom',
                 'https://react.dev/reference/react-dom/client',
                 'https://react.dev/learn/sharing-state-between-components',
                 'https://react.dev/learn/synchronizing-with-effects',
                 'https://react.dev/reference/react/Component',
                 'https://react.dev/reference/rsc/server-components']},
        ],
    })
    print(json.dumps({'packs': 2, 'integrations': len(integrations), 'react': len(react)}))

def finalize():
    """Audit all shipped documents, retaining v2 provenance and per-pack origins."""
    old = json.loads((ROOT / 'baselines/v2/bundled-provenance.json').read_text(encoding='utf-8'))
    old_ids = {row['id'] for row in old['bundledDictionaries']}
    packs = [json.loads(path.read_text(encoding='utf-8')) for path in sorted(ROOT.glob('common.*.json'))]
    assert len(packs) == 22 and len({pack['id'] for pack in packs}) == 22
    old_definitions = {}
    for identifier in old_ids:
        path = ROOT / f'{identifier}.json'
        baseline = ROOT / 'baselines/v2' / path.name
        assert path.read_bytes() == baseline.read_bytes(), f'Unexpected v2 change: {identifier}'
        for term in json.loads(path.read_text(encoding='utf-8'))['terms']:
            old_definitions[normalize(term['canonical'])] = term
    mappings = []
    shared = dict(old_definitions)
    for pack in packs:
        if pack['id'] in old_ids:
            continue
        seen = set()
        for index, term in enumerate(pack['terms']):
            key = normalize(term['canonical'])
            assert key not in seen, f'Duplicate canonical inside {pack["id"]}: {key}'
            seen.add(key)
            assert not any(mark in term['canonical'] for mark in [',', ';', ':'])
            assert len(term['canonical'].encode('utf-8')) <= 256
            assert term['description'] and term['aliases'], f'Missing metadata: {term["id"]}'
            assert len({normalize(alias) for alias in term['aliases']}) == len(term['aliases'])
            original = term['id']
            existing = shared.get(key)
            if existing and existing != term:
                # Semantic canonical reuse is explicitly recorded rather than
                # silently retaining conflicting ID definitions across packs.
                mappings.append({'dictionaryId': pack['id'], 'originalTermId': original,
                                 'canonical': term['canonical'], 'termId': existing['id'],
                                 'reason': 'Identical semantic canonical reuses the complete prior shipped definition.'})
                pack['terms'][index] = copy.deepcopy(existing)
            else:
                shared[key] = term
        write_json(ROOT / f'{pack["id"]}.json', pack)
    definitions = {}
    for pack in packs:
        for term in pack['terms']:
            previous = definitions.setdefault(term['id'], term)
            assert previous == term, f'Diverging term ID: {term["id"]}'
    research = [json.loads((ROOT / name).read_text(encoding='utf-8'))
                for name in ['research-integrations-react.json', 'research-languages.json', 'research-databases.json']]
    specialty = [row for group in research for row in group['dictionaries']]
    by_id = {row['dictionaryId']: row for row in specialty}
    assert set(by_id) == {pack['id'] for pack in packs} - old_ids
    origins = {row['termId']: row['origins'] for row in old['termOrigins']}
    for pack in packs:
        if pack['id'] in old_ids:
            continue
        row = by_id[pack['id']]
        assert row['primarySources'] and all(url.startswith('https://') for url in row['primarySources'])
        row['terms'] = len(pack['terms'])
        row['revision'] = pack['revision']
        row['status'] = 'new'
        row['sha256'] = hashlib.sha256((ROOT / f'{pack["id"]}.json').read_bytes()).hexdigest()
        row['origins'] = [{'termId': term['id'], 'canonical': term['canonical'],
                          'definition': 'reused-v2' if normalize(term['canonical']) in old_definitions else 'curated-v3'}
                         for term in pack['terms']]
        for term in pack['terms']:
            origins.setdefault(term['id'], []).append({'package': 'SD specialist corpus v3',
                'dictionaryId': pack['id'], 'termId': term['id'],
                'primarySources': row['primarySources'], 'reviewedDate': '2026-10-12'})
    provenance = {**old, 'bundleVersion': 3,
        'policy': old['policy'] + ' V3 adds eleven specialist packs with stable new dictionary IDs; all v2 definitions remain exact. Unchanged shipped packs never produce candidates or resurrect deletions. New packs remain disconnected.',
        'specialistReviewDate': '2026-10-12',
        'specialistAuthorship': 'Concise original SD descriptions; official sources verify technical names and meaning, no documentation prose copied. Prior user-supplied package license status is unchanged.',
        'specialistDictionaries': specialty,
        'specialistCanonicalReuses': mappings,
        'bundledDictionaries': [{'id': pack['id'], 'revision': pack['revision'], 'terms': len(pack['terms'])} for pack in packs],
        'uniqueTerms': len(definitions),
        'termOrigins': [{'termId': identifier, 'origins': origin} for identifier, origin in sorted(origins.items())],
    }
    write_json(ROOT / 'bundled-provenance.json', provenance)
    print(json.dumps({'packs': len(packs), 'uniqueTerms': len(definitions),
        'termOccurrences': sum(len(pack['terms']) for pack in packs),
        'specialists': [{'id': row['dictionaryId'], 'terms': row['terms']} for row in specialty],
        'canonicalReuses': mappings}, ensure_ascii=False))

if __name__ == '__main__':
    manifest_path = ROOT / 'bundled-provenance.json'
    if manifest_path.exists() and json.loads(manifest_path.read_text(encoding='utf-8')).get('bundleVersion', 0) > 3:
        raise SystemExit('Historical v3 generator cannot overwrite a later corpus; use its versioned edit script.')
    if '--finalize' in sys.argv:
        finalize()
    else:
        main()
