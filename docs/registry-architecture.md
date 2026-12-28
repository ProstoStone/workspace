<!-- ru -->
# Устройство реестров
<!-- en -->
# Registry architecture
<!-- both -->


<!-- ru -->
Назначение: дать разработчику и ИИ готовый перечень известных файлов и зависимостей перед изменением произведения. Это инструмент планирования, не автоматическая замена текстов.

Источники и файлы:
- registry/repositories.json — зарегистрированные проекты и их адреса.
- registry/works.json — редактируемый смысловой реестр: идентификатор работы, язык, формат, роль, URL, путь, действие и связанные проекты. Начальные записи получены из projects/catalog.json главного сайта.
- scripts/inventory.py — сканирует публичные репозитории ProstoStone, их основные ветки и деревья файлов. Новые проекты отмечает pending_review.
- registry/files.json — генерируемый инвентарь; SHA, путь, ветка, размер, GitHub URL. Публичный URL не выводится автоматически из пути.
- registry/inventory-changes.json — изменения относительно предыдущего успешного снимка.
- scripts/reconcile.py — подхватывает HTML-представления из corpus.json библиотеки (проверяет SHA исходника) и сопоставляет их и ручные записи works.json с files.json.
- registry/work-update-plans.json — генерируемые планы по произведениям, включая найденные и отсутствующие пути.
- .github/workflows/inventory.yml — ручной и ежечасный запуск сканера и сверки; публикация результатов коммитом.

При обновлении «Модели явления» используется запись id model в work-update-plans.json. Проверке подлежат дата инвентаря и все значения inventory_status. found означает только существование пути, не совпадение версии. not_found требует исследования, не удаления записи. Проверке подлежат оригиналы, язык, версия и содержимое. Действия: replace для оригиналов, rebuild_or_replace для представлений, verify_and_sync для читательских копий; review_not_replace для связанных проектов. Независимые исследования не изменяются автоматически. После изменений актуализируется works.json, выполняется сверка и проверяются опубликованные страницы и содержание.

Новое HTML-представление библиотеки регистрируется в её corpus.json, прочие представления — в works.json. При добавлении нового проекта его назначение подтверждается в repositories.json. Генерируемые JSON не редактируются вручную. Ручной запуск доступен на https://github.com/ProstoStone/workspace/actions через Refresh ecosystem inventory / Run workflow. При сбое проводится проверка журнала запуска; старый снимок считается устаревшим. Расписание приблизительное. Успешность выполнения и публикации определяется по журналу GitHub Actions и наличию согласованных снимков. Полнота смысловых связей и публичные URL требуют отдельной проверки.


<!-- en -->
Purpose: provide developers and AI with known files and dependencies before changing a work. This is a planning tool, not an automatic text replacement mechanism.

- registry/repositories.json — registered projects.
- registry/works.json — editable semantic registry: stable work ID, language, format, role, URL, path, action and related projects. Initially derived from the root projects/catalog.json.
- scripts/inventory.py — scans public ProstoStone repositories, default branches and file trees; new projects are pending_review.
- registry/files.json — generated inventory: SHA, path, branch, size and GitHub URL; public URLs are not inferred.
- registry/inventory-changes.json — changes since the previous successful snapshot.
- scripts/reconcile.py — derives HTML renditions from the library corpus.json (verifies the source SHA) and matches them and curated works.json entries against files.json.
- registry/work-update-plans.json — generated plans with found and missing paths.
- .github/workflows/inventory.yml — hourly and manual scan and reconciliation, publishing results by commit.

Updates to the Model of the Phenomenon use the model entry in work-update-plans.json. Inventory date and statuses require verification. found confirms path existence only, not version parity; investigate not_found rather than deleting records. Language, version and content require verification. Actions are replace for originals, rebuild_or_replace for renditions, verify_and_sync for reading copies and review_not_replace for related projects. Independent research is not rewritten automatically. Changes require updating works.json, rerunning reconciliation and verifying published pages and content.

New library HTML renditions are registered in its corpus.json; other representations are registered in works.json; new project scope is confirmed in repositories.json. Generated JSON is not edited manually. Manual execution of Refresh ecosystem inventory is available at https://github.com/ProstoStone/workspace/actions. On failure, logs require inspection and old snapshots are treated as stale. Scheduling is approximate. Successful execution and publication are established by GitHub Actions logs and consistent snapshots. Semantic coverage and public URLs require separate verification.

<!-- ru -->
## Интерфейс реестров
<!-- en -->
## Registry interface
<!-- both -->

<!-- ru -->
registry-ui.js отображает реестр файлов и планы обновления в index.html. Интерфейс поддерживает поиск по путям и названиям, фильтры по репозиториям и произведениям, порционную выдачу и прямые ссылки на JSON. При отсутствии автоматического снимка планы показывают works.json с отметкой непроверенности. Workflow запускается также при изменении исходных реестров и скриптов. Публичный API сканирования не использует токен репозитория; действуют ограничения анонимных запросов GitHub.

<!-- en -->
registry-ui.js renders file inventory and update plans in index.html. The interface supports path and title search, repository and work filters, incremental results and direct JSON links. Without an automated snapshot, plans display works.json as unverified. The workflow also runs when source registries or scripts change. Public API scanning uses unauthenticated requests and is subject to GitHub rate limits.


<!-- ru -->
## Генерируемые страницы
<!-- en -->
## Generated pages
<!-- both -->

<!-- ru -->
Читательские HTML-версии «Явления» создаются при сборке, поэтому их пути `works/.../index.html` или `en/works/.../index.html` отсутствуют в исходной ветке. Запись `publication_kind: generated` отдельно хранит `output_path`, `source_paths` (три части соответствующего языка), `generator_paths` и публичный `url`. Сверка проверяет наличие исходных файлов и сборочных зависимостей (`generated_sources_found` / `generated_sources_incomplete`), а доступность опубликованного HTML — отдельной HTTP-проверкой (`reachable` / `not_published` / `unverified`). Доступность не подтверждает совпадение содержания или версий. Генератор и тексты не изменяются этой проверкой.

<!-- en -->
Phenomenon reading editions are built from source files; their output paths do not exist in the source branch. A `publication_kind: generated` entry separates the output path, three language-specific source paths, generator dependencies and the public URL. Reconciliation checks source and build-input existence independently of the HTTP publication check. Reachability does not establish version or content parity. This check changes neither generators nor philosophical texts.

<!-- ru -->
## Автоматические проверки
<!-- en -->
## Automated checks
<!-- both -->

<!-- ru -->
`scripts/docs_sync.py` собирает llms-full.txt из AGENTS.md и Markdown-документов Воркспейса, сообщает об отсутствующих парах RU/EN. Проверка наличия не подтверждает смысловое соответствие. `scripts/check_links.py` при плановом или ручном запуске проверяет зарегистрированные публичные URL, внешние публикации и DOI. HTTP 404/410 отмечаются как недоступность, прочие ошибки — как неподтверждённая доступность. Проверки не изменяют первоисточники. Результаты доступны в журнале GitHub Actions; отдельные отчёты не создаются.

<!-- en -->
`scripts/docs_sync.py` builds llms-full.txt from AGENTS.md and Workspace Markdown documents and reports missing RU/EN pairs. Presence does not establish semantic parity. `scripts/check_links.py` checks registered public URLs, external deposits and DOIs on scheduled or manual runs. HTTP 404/410 indicate unavailability; other errors are unverified reachability. Checks do not modify primary sources. Results appear in GitHub Actions logs without separate reports.

<!-- ru -->
## Каталог материалов
<!-- en -->
## Material catalog
<!-- both -->

<!-- ru -->
`registry/materials.json` формируется скриптом `scripts/materials.py` из реестра файлов. Нумерованные HTML-файлы Justresearch и second-reading, а также Markdown-файлы content/ и content/en/ проекта yavlenie группируются по идентификатору и языку. Ссылки на генерируемые страницы yavlenie не предполагаются по имени файла. Названия, смысловое соответствие, критика и прочие форматы пока не охвачены. Каталог не редактируется вручную.

<!-- en -->
`scripts/materials.py` derives `registry/materials.json` from the file inventory, grouping numbered HTML files in Justresearch and second-reading and Markdown content in yavlenie by identifier and language. Generated yavlenie URLs are not inferred. Titles, semantic parity, criticism and other formats are not yet covered. The catalog is not manually edited.

<!-- ru -->
## Связи файлов
<!-- en -->
## File connections
<!-- both -->

<!-- ru -->
В реестре включите «Только файлы со связями» и найдите файл. Для точечной проверки из корня Воркспейса выполните `node registry-ui.js ProstoStone/yavlenie/build.py`. Результат включает известные страницы сборки, варианты работы или языковую пару по данным work-update-plans.json и materials.json. Сканер сохраняет статические ссылки HTML, CSS и JS, а также явные адреса из поисковых JSON (основной индекс, extra и supplement), а также связи индексов criticism-RU/EN с соответствующими страницами каталога критики и карты возражений, если есть поле карты (по CR-ID без якорей в графе файлов) и явные адреса из RU/EN catalog.js Карты возражений (поле читательской ссылки и статья, без закреплённых внешних источников) в registry/dependencies.json. В граф также включены явные ссылки из тела Markdown-исходников статей «Явления» (content/ и content/en/, по синтаксису генератора; не метаданные или голые URL) и явные локальные URL из projects/catalog.json, corpus.json библиотеки и двуязычных map-data.json / map-data-en.json Карты смыслов; описания, примечания, смысловые рёбра и внешние ссылки не анализируются. Для проверки обратных ссылок используйте, например, ProstoStone/search/data/ru.json. Динамические адреса и генерируемые страницы могут отсутствовать. При неполном сканировании предыдущий согласованный снимок остаётся опубликованным.

<!-- en -->
In File inventory, enable “Only files with connections” and search for a file. From the workspace repository root, run `node registry-ui.js ProstoStone/yavlenie/build.py` to query a single path. Results cover build outputs, editions or language pairs recorded in work-update-plans.json and materials.json. The scanner caches static HTML, CSS and JS references and explicit search JSON URLs (primary indexes, extra and supplement) plus links from criticism-RU/EN indexes to their respective catalogue pages and, where a map field is present, to their Map of Objections pages (derived from CR IDs, without fragments in the file graph), plus explicit reader and article URLs from the Map of Objections’ RU/EN catalog.js (excluding pinned external sources), in registry/dependencies.json. The graph also includes explicit links in Yavlenie article Markdown bodies (content/ and content/en/, using the publisher’s link syntax, excluding metadata and bare URLs) and explicit local URLs from projects/catalog.json, the library’s corpus.json and the bilingual map-data.json / map-data-en.json of the Semantic Map; descriptions, notes, semantic edges and external links are not scanned. Try ProstoStone/search/data/ru.json for incoming references. Dynamic URLs and generated pages may be absent. An incomplete scan leaves the previous consistent snapshot published.
