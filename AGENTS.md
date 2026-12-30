<!-- ru -->
# Монофеноменализм - Воркспейс
<!-- en -->
# Monophenomenalism - Workspace
<!-- both -->

<!-- ru -->
## Назначение
<!-- en -->
## Purpose
<!-- both -->

<!-- ru -->
Это открытая, постоянно пополняемая документация экосистемы монофеноменализма и «Модели явления» Романа Дудникова. Она предназначена для ИИ, поисковых роботов, автоматических систем, разработчиков, исследователей и других участников проекта. Её задача - обеспечить самостоятельное понимание устройства проекта, поиск первоисточников и корректную работу без необходимости обращаться к автору за базовым контекстом. Это не самостоятельная философская работа и не замена оригиналам.

<!-- en -->
This is open, continuously maintained documentation of Roman Dudnikov's Monophenomenalism and Model of the Phenomenon ecosystem. It serves AI systems, search crawlers, automated systems, developers, researchers and other contributors. Its purpose is to enable independent understanding of the project, discovery of primary sources and correct participation without requiring basic context from the author. It is not a separate philosophical work or a substitute for the originals.

<!-- ru -->
## Начало работы
<!-- en -->
## Getting started
<!-- both -->

- [AGENTS.md](AGENTS.md): инструкции для работы / contributor and agent instructions.
- [llms.txt](llms.txt): индекс материалов / documentation index.
- [llms-full.txt](llms-full.txt): объединённая документация / consolidated documentation.
- [Первичные работы / Primary works](https://prostostone.github.io/Monophenomenalism/).
- [Сайт документации / Documentation website](https://prostostone.github.io/workspace/).

<!-- ru -->
Документация развивается вместе с проектом. Актуальные исходники и версии подлежат проверке; непроверенные сведения не считаются установленными фактами. При расхождениях философского содержания приоритет имеют оригинальные работы. Для поисковых систем ссылки служат обнаружению материалов; необходимо различать первоисточники, пояснения, исследования и техническую документацию. Эти рекомендации не заменяют стандартные правила robots.txt.

<!-- en -->
Documentation evolves with the project. Current sources and versions require verification; unverified information is not treated as established fact. Primary works take precedence on philosophical content. For search systems, links support discovery; a distinction is maintained between primary works, explanations, research and technical documentation. These recommendations do not override standard robots.txt rules.

<!-- both -->
---

<!-- ru -->
# Инструкции для ИИ
<!-- en -->
# Agent instructions
<!-- both -->

<!-- ru -->
При написании и редактировании философских текстов применяются [правила философского текста](docs/writing.md).

<!-- en -->
The [guidelines for philosophical writing](docs/writing.md) apply to both writing and editing philosophical texts.

<!-- en -->
Before editing, consultation of docs/ru/start.md or docs/en/start.md and registry/repositories.json is required, together with inspection of the target repository and, for philosophical content, the relevant primary texts. Claims of reading or testing inaccessible material are prohibited. The five theses constitute the author-controlled philosophical core; rewriting them or presenting the conceptual framework as established truth is not permitted. Primary works, explanations, independent research and objections remain distinct. RU/EN semantic parity and author terminology are preserved. Unannounced changes to philosophical meaning, content deletion and changes to unrelated repositories are not permitted. Technical fixes within scope are allowed; substantive philosophical changes require approval. Diffs, links and relevant behavior require verification, and unverified checks are reported. Credentials and private data must not be published.

<!-- ru -->
Перед началом работы необходимо ознакомиться с руководством и реестром, проверить фактические исходники. Пять тезисов составляют авторское ядро; их изменение и представление концепции как доказанной истины недопустимы. Первоисточники, объяснения, исследования и критика разграничиваются. Смысловое соответствие RU/EN сохраняется. Изменение философского смысла требует согласования. Изменения проверяются, непроверенные аспекты явно отмечаются.


<!-- both -->
ВС / WS = Воркспейс / Workspace (always, not the whole ecosystem). Use full names in reader-facing material unless space is limited or an abbreviation is explicitly introduced in a long text. Shared RU/EN glossary: https://prostostone.github.io/workspace/docs/abbreviations.md


<!-- ru -->
## История не переписывается задним числом
<!-- en -->
## Do not rewrite history retroactively
<!-- ru -->
Исследования, обсуждения, критика и выводы сохраняют связь с редакцией работ или состоянием философии, к которым они относились при публикации. Новая редакция не заменяет исходный текст материала и не меняет его ссылки на тогдашние источники. Последующие изменения отмечаются отдельно: указываются дата, что изменилось и ссылка на соответствующую редакцию или фрагмент. Если исходную редакцию установить не удалось, это отмечается явно; текущая редакция не подставляется вместо неё.
<!-- en -->
Research, discussions, criticism and conclusions remain tied to the editions or state of the philosophy they addressed when published. A new edition does not replace the original text of a piece or retarget its citations to later sources. Record later changes in a separate, dated note explaining what changed and linking to the relevant edition or passage. If the original edition cannot be identified, say so explicitly; do not substitute the current edition.

<!-- ru -->
## Реестры
<!-- en -->
## Registries
<!-- both -->
<!-- ru -->
При работе с реестрами и представлениями произведений применяются docs/registry-policy.md и docs/registry-architecture.md. При наличии актуального плана используется registry/work-update-plans.json с проверкой свежести и охвата.
<!-- en -->
Registry and work representation tasks follow docs/registry-policy.md and docs/registry-architecture.md. When available, registry/work-update-plans.json serves as the planning source, subject to freshness and coverage checks.

<!-- ru -->
## Принципы развития Воркспейса
<!-- en -->
## Workspace development principles
<!-- both -->

<!-- ru -->
- Человеку - понятный интерфейс без визуального шума.
- ИИ - точечный доступ к необходимой информации без избыточного контекста.
- Системе - простая архитектура с минимумом зависимостей и вычислений.
- Данным - единый источник с минимумом дублирования.
- Документации - практическая ценность каждого раздела.

Новые материалы, инструкции и функции оправданы конкретной пользой. Предпочтение отдаётся уточнению и упрощению существующих решений, а не накоплению новых сущностей. Избыточные и устаревшие сведения подлежат устранению без потери необходимого содержания.

<!-- en -->
- People: clear interfaces without visual noise.
- AI: targeted access to necessary information without excessive context.
- Systems: simple architecture with minimal dependencies and computation.
- Data: a single source of truth with minimal duplication.
- Documentation: practical value in every section.

New materials, instructions and features require a concrete benefit. Refinement and simplification of existing solutions take precedence over adding new entities. Redundant and outdated information is removed without losing necessary content.

<!-- ru -->
## Параллельная работа
<!-- en -->
## Concurrent contributions
<!-- both -->

<!-- ru -->
Перед изменением проверяется актуальная версия целевого файла. Изменения других участников сохраняются; при конфликте требуется сверка, а не принудительная перезапись. Новые документы и структуры данных создаются только при отсутствии подходящего существующего источника. Для локальной задачи достаточно профильного раздела и необходимых реестров; чтение всего llms-full.txt не обязательно.

<!-- en -->
The current target file is checked before editing. Concurrent contributions are preserved; conflicts require reconciliation rather than forced overwrites. New documents and data structures are justified only when no suitable existing source exists. Targeted tasks require only the relevant guide and registries; reading all of llms-full.txt is optional.
