# Навыки Matt Pocock в минимальном шаблоне Ageroot

Для минимального шаблона достаточно одного интервью: `grill-me` и его зависимость `grilling`. Для репозиториев, где важно фиксировать термины и архитектурные решения прямо во время обсуждения, стоит добавить `grill-with-docs` вместе с `domain-modeling`. `handoff` полезен при переносе работы в другую сессию или среду, если следующему агенту доступен файл передачи. Из остальных навыков первые кандидаты для общего инженерного профиля — `diagnosing-bugs` и `codebase-design`. [Каталог продуктивности][productivity] · [Каталог инженерных навыков][engineering]

Сейчас оба APM-манифеста подключают репозиторий целиком. Lock-файл рабочего репозитория фиксирует версию 1.3.2, коммит `4ae2317ddb22b046e26455e4f9c9b3aaaf62212d` и 27 развёрнутых `SKILL.md` в `.agents/skills/`. Справочник Ageroot относит навыки Matt Pocock к опциональным, хотя шаблон уже включает пакет. Срез upstream от 14 декабря 2026 года проверен на коммите `dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf`. [Манифест шаблона](../../templates/core/apm.yml) · [Манифест репозитория](../../apm.yml) · [Lock-файл](../../apm.lock.yaml#L200) · [Справочник Ageroot](../../.agents/skills/ageroot/references/SKILLS.md) · [Срез upstream][head]

## Что требуется четырём навыкам

| Навык | Что делает | Что нужно в Ageroot |
| --- | --- | --- |
| `grill-me` | Запускает интервью по дереву решений. Агент предлагает ответы на доступные вопросы, ждёт решений человека и уточняет следующие вопросы. | Установить `grilling` рядом с командой. Для поиска фактов `grilling` вызывает субагента со свежим контекстом. На хосте без делегирования для сохранения сценария понадобится явный способ прочитать факты средствами основного агента. [Команда][grill-me] · [Интервью][grilling] |
| `grill-with-docs` | Добавляет к интервью сверку терминов с кодом и запись согласованных определений и архитектурных решений. | Установить `grilling` и полный каталог `domain-modeling`. Нужна рабочая папка с доступом на чтение и запись. Навык использует обычные Markdown-файлы и создаёт их по мере появления принятых терминов и решений. [Команда][grill-docs] · [Моделирование][domain] |
| `domain-modeling` | Уточняет язык предметной области по конкретным сценариям. Обновляет `GLOSSARY.md` после согласования термина и предлагает ADR для труднообратимого, неожиданного решения с реальным компромиссом. | Поставлять `GLOSSARY-FORMAT.md` и `ADR-FORMAT.md` вместе с `SKILL.md`. При наличии `GLOSSARY-MAP.md` использовать указанный контекст. Для этих операций трекер задач и предварительный запуск `setup-matt-pocock-skills` не требуются. [Навык][domain] · [Формат глоссария][glossary] · [Формат ADR][adr] |
| `handoff` | Сохраняет Markdown-резюме во временный каталог ОС, с путями и ссылками на существующие материалы, предложенными навыками и удалёнными секретами и персональными данными. | Навыку достаточно записи во временный каталог. Для переноса между машинами нужно доставить файл следующему агенту. Само владение задачей передаётся по протоколу Ageroot, а для продолжения многоэтапной работы в том же репозитории документ может сослаться на `.planning/<plan-id>/`. [Навык][handoff] · [Границы сессий][phase] · [Протокол Ageroot](../../.agents/protocols/delegation.md) |

`grill-me`, `grill-with-docs` и `handoff` задуманы как команды пользователя. Upstream отключает неявный вызов через frontmatter в Claude Code и через `agents/openai.yaml` в Codex. Обе команды интервью буквально ссылаются на инструмент `Skill`. Перед выборочной поставкой проверьте на целевых хостах, что явная команда доступна и загружает нужные инструкции. Упаковка каталога целиком сохраняет сопутствующие шаблоны и метаданные вызова. [Каталог продуктивности][productivity] · [Каталог инженерных навыков][engineering] · [Маршрутизация навыков][mechanics]

Слово `handoff` также запускает полную передачу владения через `orca-cli` по правилам Ageroot. Если в шаблоне доступны оба маршрута, явную команду `/handoff` стоит закрепить за созданием файла, а просьбу передать задачу другому агенту направлять в `orca-cli`. Файл сам по себе владельца задачи не меняет. [Навык][handoff] · [Протокол Ageroot](../../.agents/protocols/delegation.md)

## Другие кандидаты

- **`diagnosing-bugs`** применим к дефектам и регрессиям производительности на разных языках. Сначала строит воспроизводимую проверку, затем требует гипотезу, измерение и регрессионный тест. Поставлять с `scripts/hitl-loop.template.sh` для ручного воспроизведения. [Инструкция][diagnosing] · [Шаблон цикла][hitl]
- **`codebase-design`** подходит репозиториям, где агент проектирует интерфейсы модулей. Он даёт критерии для оценки того, сколько поведения доступно через интерфейс и насколько локальны изменения. Сохраните оба справочника. Сравнение нескольких вариантов интерфейса в `DESIGN-IT-TWICE.md` требует параллельных субагентов. [Инструкция][codebase] · [Варианты дизайна][design-twice]
- **`writing-for-agents`** подходит тем, кто регулярно поддерживает `AGENTS.md`, `CLAUDE.md` и собственные навыки. Полезен вместе с `SKILL-MECHANICS.md`. В проектах, где эти файлы редко меняются, достаточно отдельного подключения. [Инструкция][writing] · [Механика навыков][mechanics]
- **`tdd`** и **`prototype`** стоит подключать по запросу. Первый задаёт порядок разработки и поэтому меняет рабочий процесс команды. Второй строит одноразовый эксперимент для проверки логики или интерфейса. [TDD][tdd] · [Прототипирование][prototype]
- **`to-questionnaire`** и **`wait-what`** подходят разным проектам и почти не требуют интеграции. Первый готовит Markdown-опросник для человека с недостающими сведениями. Второй переформулирует объяснение и использует словарь проекта при его наличии. Их ценность определяется частотой таких запросов. [Опросник][questionnaire] · [Переформулировка][wait]
- Полный инженерный маршрут с **`ask-matt`**, **`setup-matt-pocock-skills`**, **`triage`**, **`wayfinder`** и публикацией спецификаций или задач стоит выбирать при явной потребности в процессах трекера. Настройка пишет документы в `docs/agents/`, меняет файл инструкций агента и в отдельных сценариях создаёт внешние метки. Она затрагивает те же рабочие соглашения, которыми управляют шаблон и протоколы Ageroot. [Маршрутизатор][ask] · [Настройка][setup] · [Протокол Ageroot](../../.agents/protocols/delegation.md)

## Что проверить при смене состава

Для шаблона вне разработки приоритетнее `research` и `to-questionnaire`: первый проверяет вопрос по первичным источникам, второй собирает недостающие сведения асинхронно. `wayfinder` подходит для любой предметной области, если решения блокируют друг друга и работа займёт несколько сессий. Он использует `grilling` и `domain-modeling`, подключает `research` для исследовательских веток и хранит карту в трекере или в локальных Markdown-тикетах. Стандартный исследовательский сценарий предполагает подагентов и отправку Git-веток, поэтому `wayfinder` подходит как отдельный скилл по запросу. [Wayfinder](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/wayfinder/SKILL.md) · [Research](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/research/SKILL.md) · [Опросник][questionnaire]

В проверенном upstream обе команды интервью сохранили прежние зависимости. `grilling` теперь явно требует проверить все факты до завершения и больше не описывает параллельный показ вопросов, которые не ждут результата поиска. `handoff` добавляет дату и время и требует перепроверить состояние веток, PR и задач перед действиями. `domain-modeling` уточняет понятие ограниченного контекста DDD, а формат глоссария выделяет связанные термины жирным. Новый шаблон ADR предлагает удалить старую запись, когда решение заменено. В Ageroot удаление файлов требует согласования, а существующая конвенция репозитория определяет, как хранить историю ADR. [Изменения upstream][compare] · [Шаблон ADR][adr] · [Разрешения Ageroot](../../.agents/protocols/permissions.md)

При выборочной поставке следует сохранить один источник навыков на хост, закрепить точный коммит в APM и проверить состав развёртывания в тестовом проекте. Для проверки достаточно вызвать обе команды интервью, прочитать два формата `domain-modeling` из установленного каталога и создать тестовый handoff с безвредными данными. Установку и вызовы на целевых хостах в рамках исследования не выполняли. При копировании существенной части upstream-файлов лицензия MIT требует сохранить уведомления об авторском праве и разрешении. [Установка upstream][readme] · [Правила APM](../../.agents/skills/ageroot/references/SKILLS.md) · [Лицензия MIT][license]

[productivity]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/README.md
[engineering]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/README.md
[grill-me]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/grill-me/SKILL.md
[grilling]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/grilling/SKILL.md
[grill-docs]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/grill-with-docs/SKILL.md
[domain]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/domain-modeling/SKILL.md
[glossary]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/domain-modeling/GLOSSARY-FORMAT.md
[adr]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/domain-modeling/ADR-FORMAT.md
[handoff]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/handoff/SKILL.md
[phase]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/ask-matt/PHASE-BOUNDARIES.md
[mechanics]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/writing-for-agents/SKILL-MECHANICS.md
[diagnosing]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/diagnosing-bugs/SKILL.md
[hitl]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/diagnosing-bugs/scripts/hitl-loop.template.sh
[codebase]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/codebase-design/SKILL.md
[design-twice]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/codebase-design/DESIGN-IT-TWICE.md
[writing]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/writing-for-agents/SKILL.md
[tdd]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/tdd/SKILL.md
[prototype]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/prototype/SKILL.md
[questionnaire]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/to-questionnaire/SKILL.md
[wait]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/wait-what/SKILL.md
[ask]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/ask-matt/SKILL.md
[setup]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/setup-matt-pocock-skills/SKILL.md
[readme]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/README.md
[license]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/LICENSE
[head]: https://github.com/mattpocock/skills/tree/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf
[compare]: https://github.com/mattpocock/skills/compare/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d...dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf
