# Реестр файлов и связей / File and relationship registry

## RU

ВС ведёт полный инвентарь файлов всех публичных репозиториев экосистемы и отдельный смысловой реестр произведений, статей и их представлений. Инвентарь не заменяет смысловой реестр.

Каждая запись инвентаря содержит репозиторий, ветку, путь, SHA, размер, ссылку на GitHub и дату сканирования. Публичный URL фиксируется отдельно и не считается проверенным только на основании пути. Смысловой реестр связывает постоянный идентификатор произведения или статьи с языком, форматом, версией, ролью файла и зависимостями.

Роли: canonical (авторитетный оригинал), rendition (представление), mirror (копия), derived (производный файл), reference (ссылка), commentary (самостоятельный материал). При обновлении оригинала заменить только соответствующие копии, пересобрать производные представления, проверить ссылки и комментарии; не переписывать их автоматически. Не считать совпадение имени файла доказательством идентичности содержания.

Обязательное правило: при добавлении, перемещении, удалении файлов или включении нового проекта обновить смысловой реестр и проверить инвентарь. Автоматический сканер должен обнаруживать новые репозитории и файлы, отмечать изменения и удалённые пути, сохранять статус непроверенных связей. Новые репозитории не считать частью экосистемы автоматически без подтверждения назначения. Не сканировать приватные репозитории и не публиковать секреты.

План автоматизации: GitHub Actions в ВС, запуск вручную и по расписанию каждый час; обнаружение публичных репозиториев ProstoStone, обход Git trees с проверкой truncated, сравнение SHA, запись JSON и отчёта. При ошибке сохранять последний успешный инвентарь и явно сообщать об ошибке. Автоматизация не должна изменять оригиналы. Межрепозиторные события — дополнительный этап, если настроены разрешения. GitHub Actions schedule не гарантирует точное время запуска.

## EN

WS maintains a complete file inventory of public ecosystem repositories and a separate semantic registry of works, articles and their representations. The inventory does not replace the semantic registry.

Inventory entries include repository, branch, path, SHA, size, GitHub link and scan date. Public URLs are recorded separately and are not considered verified merely from paths. Semantic entries associate stable work or article identifiers with language, format, version, file role and dependencies.

Roles: canonical, rendition, mirror, derived, reference, commentary. When updating a primary work, replace corresponding copies, rebuild derived representations and review references and commentary; we do not rewrite them automatically. Matching filenames do not prove content identity.

When adding, moving or deleting files or incorporating a project, we update the semantic registry and verify the inventory. Automated scanning discovers repositories and files, flags changes and removed paths, and preserves unverified relationship status. Newly discovered repositories require scope confirmation. We never scan private repositories or publish secrets.

Automation plan: hourly scheduled and manual GitHub Actions in WS; discover public ProstoStone repositories, traverse Git trees and check truncation, compare SHAs, write JSON and reports. We preserve the last successful inventory on failure and report errors. Automation must not modify primary works. Cross-repository events are a later option subject to permissions. Scheduled runs are not guaranteed to execute at exact times.
