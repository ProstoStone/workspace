<!-- ru -->
# Реестр файлов и связей
<!-- en -->
# File and relationship registry
<!-- both -->


<!-- ru -->
Воркспейс ведёт полный инвентарь файлов всех публичных репозиториев экосистемы и отдельный смысловой реестр произведений, статей и их представлений. Инвентарь не заменяет смысловой реестр.

Каждая запись инвентаря содержит репозиторий, ветку, путь, SHA, размер, ссылку на GitHub и дату сканирования. Публичный URL фиксируется отдельно и не считается проверенным только на основании пути. Смысловой реестр связывает постоянный идентификатор произведения или статьи с языком, форматом, версией, ролью файла и зависимостями.

Роли: canonical (авторитетный оригинал), rendition (представление), mirror (копия), derived (производный файл), reference (ссылка), commentary (самостоятельный материал). При обновлении оригинала заменить только соответствующие копии, пересобрать производные представления, проверить ссылки и комментарии; не переписывать их автоматически. Не считать совпадение имени файла доказательством идентичности содержания.

Обязательное правило: при добавлении, перемещении, удалении файлов или включении нового проекта обновить смысловой реестр и проверить инвентарь. Автоматический сканер должен обнаруживать новые репозитории и файлы, отмечать изменения и удалённые пути, сохранять статус непроверенных связей. Новые репозитории не считать частью экосистемы автоматически без подтверждения назначения. Не сканировать приватные репозитории и не публиковать секреты.

План автоматизации: GitHub Actions в Воркспейсе, запуск вручную и по расписанию каждый час; обнаружение публичных репозиториев ProstoStone, обход Git trees с проверкой truncated, сравнение SHA, запись JSON и отчёта. При ошибке сохранять последний успешный инвентарь и явно сообщать об ошибке. Автоматизация не должна изменять оригиналы. Межрепозиторные события — дополнительный этап, если настроены разрешения. GitHub Actions schedule не гарантирует точное время запуска.


<!-- en -->
The Workspace maintains a complete file inventory of public ecosystem repositories and a separate semantic registry of works, articles and their representations. The inventory does not replace the semantic registry.

Inventory entries include repository, branch, path, SHA, size, GitHub link and scan date. Public URLs are recorded separately and are not considered verified merely from paths. Semantic entries associate stable work or article identifiers with language, format, version, file role and dependencies.

Roles: canonical, rendition, mirror, derived, reference, commentary. When updating a primary work, replace corresponding copies, rebuild derived representations and review references and commentary; they are not rewritten automatically. Matching filenames do not prove content identity.

Adding, moving or deleting files or incorporating a project requires updating the semantic registry and verifying the inventory. Automated scanning discovers repositories and files, flags changes and removed paths, and preserves unverified relationship status. Newly discovered repositories require scope confirmation. Private repositories are excluded from scanning; secrets must not be published.

Automation plan: hourly scheduled and manual GitHub Actions in the Workspace; discover public ProstoStone repositories, traverse Git trees and check truncation, compare SHAs, write JSON and reports. On failure, the last successful inventory is preserved and errors are reported. Automation must not modify primary works. Cross-repository events are a later option subject to permissions. Scheduled runs are not guaranteed to execute at exact times.
