# sfdpo_test-design_mcp OpenCode

MCP-сервер OpenCode с функцией тест-анализа Model-Based-Testing (MBT). Человек задает требования и/или область тестирования. Агент вычисляет: 
- все Функции (действия пользователя или автомата в системе), 
- все состояния системы, предшествующие действию,
- все наборы входных данных, 
- все возможные цели проверок.
После чего комбинирует "молекулы" в тесты, генерирует отчет о покрытии тестами "молекул", проверяет гипотезы человека на языке Lean4.

При постановке запроса агенту рекомендуется ограничивать область тест-дизайна: 
- по методу SFDPO: на уровне функций, механизмов реализации, окружения, бизнес-задач пользователя.
- по типу тестирования: функциональное, нагрузочное, стабильности, уязвимости. 
От описания границы куда заходить и куда нет существенно зависит конечный набор тестов, так что перед началом лучше составить исходный промпт для тест-анализа и дизайна.

## Содержание

- [Описание](#описание)
- [Установка](#установка)
- [Конфигурация](#конфигурация)
- [Функциональности (работа с инструментом)](#функциональности-работа-с-инструментом)
  - [Ручной запуск команд](#ручной-запуск-команд)
  - [Использование MCP агентом](#использование-mcp-агентом)
- [Структура](#структура)

---

## Описание

```text
Человек
  |                                   |
  | требования / границы              | гипотезы Lean
  v                                   v
+--------------------------------------------------------------+
| sfdpo_test-design_mcp                                        |
|                                                              |
|  +----------------------+      +--------------------------+  |
|  | 1. Тест-анализ       |----->| A/S/D/G CSV              |  |
|  | prompt + tool        |      | actions/states/...       |  |
|  +----------------------+      +------------+-------------+  |
|                                             |                |
|                                             v                |
|  +----------------------+      +--------------------------+  |
|  | 2. Тест-дизайн       |<-----| A/S/D/G CSV (чтение)     |  |
|  | prompt + tool        |----->| tests.csv                |  |
|  +----------------------+      | чек-лист тестов          |  |
|                                +------------+-------------+  |
|                                             |                |
|                                             v                |
|  +----------------------+      +--------------------------+  |
|  | 3. Трассировка       |<-----| tests.csv + A/S/D/G      |  |
|  | tool + CLI           |      +--------------------------+  |
|  +----------+-----------+                                    |
|             v                                                |
|   data/checks/cover_repo.csv                                 |
|                                                              |
|  +----------------------+      +--------------------------+  |
|  | 4. Тест-документация |<-----| tests.csv + A/S/D/G      |  |
|  | tool + CLI           |----->| data/test_cases_<ts>.csv |  |
|  +----------------------+      | Qase CSV v2              |  |
|                                +--------------------------+  |
|                                                              |
|  +----------------------+      +--------------------------+  |
|  | 5. Lean 4            |<-----| Hypotheses.lean          |  |
|  | tool + CLI           |      +--------------------------+  |
|  +----------+-----------+                                    |
|             v                                                |
|   data/checks/lean4.*                                        |
|                                                              |
|  +--------------------------------------------------------+  |
|  | 6. reset - сброс артефактов до шаблонов                |  |
|  +--------------------------------------------------------+  |
+--------------------------------------------------------------+
```

1. **Тест-анализ**  
   На вход агент получает запрос человека - требования и описание задачи. Вычисляет из них функции, состояния системы, датасеты, конкретные цели проверок и записывает их в `actions.csv`, `states.csv`, `datasets.csv`, `goals.csv`.

2. **Тест-дизайн**  
   На вход агент берет файлы `actions.csv`, `states.csv`, `datasets.csv`, `goals.csv`, комбинирует из них тесты, пишет тесты в `tests.csv`.

3. **Трассировка**  
   На вход агент берет "молекулы" `actions.csv`, `states.csv`, `datasets.csv`, `goals.csv` и трассирует их по отношению к `tests.csv`. В результате записывает сколько раз каждая "молекула" используется в тестах в самих файлах, и создает отчет `data/checks/cover_repo.csv` с метриками покрытия.

4. **Тест-документация**  
   На вход агент берет `tests.csv` и A/S/D/G, на которые он ссылается, собирает из них тест-кейсы в Qase TMS формате `data/test_cases_<timestamp>.csv`. Каждый запуск создаёт новый файл с таймстампом в имени.

5. **Lean 4**  
   На вход агент берет гипотезы из `data/lean/Hypotheses.lean`, проверяет каждую, результат записывает в `data/checks/lean4.*`

6. **Reset**  
   Агент приводит все артефакты к изначальному состоянию, включая `tests.csv` и все сгенерированные `test_cases_*.csv`.


## Установка

**Предусловия.** Python 3.11+; OpenCode; Linux.
```bash
python3 --version
git --version
curl --version
opencode --version
```

1. **Клонировать репозиторий и установить пакет.**
   ```bash
   git clone <URL-репозитория-sfdpo_test-design_mcp>
   cd sfdpo_test-design_mcp
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e .
   ```
   **Проверка:**
   ```bash
   sfdpo-test-design --help
   command -v sfdpo-test-design-mcp
   ```
   Обе команды должны завершиться успешно; `--help` печатает справку CLI.

2. **Подключить MCP к OpenCode.**
   В конфиге `opencode.json`:
   ```jsonc
   {
     "$schema": "https://opencode.ai/config.json",
     "mcp": {
       "servers": {
         "sfdpo_test-design_mcp": {
           "type": "local",
           "command": [
             "../sfdpo_test-design_mcp/.venv/bin/sfdpo-test-design-mcp"
           ],
           "protocol": "2026-07-28",
           "timeout": 300000
         }
       }
     }
   }
   ```
   **Проверка:**
   ```bash
   opencode mcp list
   ```


3. **Установить Lean 4 + Lake для `check_lean4`.**
   ```bash
   curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
   source $HOME/.elan/env
   ```
   **Проверка:**
   ```bash
   lean --version
   lake --version
   ```

## Конфигурация
Подготовить рабочие артефакты для тест-анализа и тест-дизайна. 

```bash
cd ./sfdpo_test-design_mcp/data
cp actions.csv.template actions.csv
cp states.csv.template states.csv
cp datasets.csv.template datasets.csv
cp goals.csv.template goals.csv
cp tests.csv.template tests.csv
cp lean/Hypotheses.lean.template lean/Hypotheses.lean
```

## Функциональности (работа с инструментом)

Все команды доступны агенту через MCP tools и человеку через slash-команды и CLI. 

### Ручной запуск команд
Терминальные команды выполняются в активированном venv из раздела «Установка».

1. **Тест-анализ.**  
   В OpenCode:
   ```text
   /sfdpo_test-design_mcp:gen_molecule <task>
   ```
   `<task>` — текст требований или область тестирования.

2. **Тест-дизайн.**  
   В OpenCode:
   ```text
   /sfdpo_test-design_mcp:gen_check_list <rules>
   ```
   `<rules>` — правила совместимости и ограничения. Аргумент необязательный:
   ```text
   /sfdpo_test-design_mcp:gen_check_list
   ```

3. **Трассировка.**  
   В терминале:
   ```bash
   sfdpo-test-design check-trace-matrix
   ```
   Заполняет `mс` в `actions.csv`, `states.csv`, `datasets.csv`, `goals.csv` и пишет отчёт:
   ```text
   data/checks/cover_repo.csv
   ```

4. **Тест-документация (Qase CSV).**  
   В терминале:
   ```bash
   sfdpo-test-design gen-test-cases
   ```
   Генерирует тест-кейсы из данных чек-листа:
   ```text
   data/test_cases_<timestamp>.csv
   ```
   Например, `test_cases_2026-12-15_113305.csv`. Шаблон `test_cases.csv.template` остаётся эталоном заголовка, а `reset` удаляет сгенерированные файлы.

5. **Lean 4.**  
   Сначала человек заполняет:
   ```text
   data/lean/Hypotheses.lean
   ```
   Затем в терминале:
   ```bash
   sfdpo-test-design check-lean4
   ```
   Для другого файла:
   ```bash
   sfdpo-test-design check-lean4 --file MyHypotheses.lean
   ```

6. **Reset.**  
   В терминале:
   ```bash
   sfdpo-test-design reset --confirm
   ```
   Без `--confirm` команда только показывает, что будет удалено.

`gen-test-cases`, `check-trace-matrix` и `check-lean4` возвращают exit code `1` при ошибке. Для Lean нужен установленный `lake`.

### Использование MCP агентом

Отправить агенту промпт с требованиями и описанием границ тест-анализа и дизайна. Примеры запросов:

**Полный цикл: тест-анализ + тест-дизайн**
```text
Проведи тест-анализ и тест-дизайн:  
- Требования/описание запроса: <описание ЧТО требуется проверить или ссылка на текст требований>
- Границы тест-дизайна: <описание целевых тестов - типа, уровня. За раз рекомендуется одна группа> 
Коротко емко и по делу резюмируй результат, спорные моменты, покажи ссылки на заполненные артефакты. 
Используй MCP gen_molecule, gen_check_list и gen_test_cases
```

**Только тест-документация**
```text
Сгенерируй тест-документацию с помощью MCP `gen_test_cases`.
Покажи путь к файлу и количество кейсов.
```

**Только трассировка**
```text
Посчитай вхождения молекул в tests.csv с помощью MCP `check_trace_matrix`.
Заполни колонку `mс` в actions.csv, states.csv, datasets.csv и goals.csv.
Построй cover_repo.csv и покажи метрики по actions, states, datasets и goals.
```

**Только Lean 4**
```text
Проверь Lean-гипотезы с помощью MCP `check_lean4`.
Покажи ошибки и проблемные места.
```

**Только reset**
```text
Сбрось рабочие артефакты к шаблонам с помощью MCP `reset`.
Сначала покажи, что будет удалено. Выполняй после подтверждения человеком.
```

## Структура  

```text
sfdpo_test-design_mcp/
├── README.md                     # описание, установка, сценарии и структура
├── pyproject.toml                # пакет, зависимости и entry points
├── .gitignore                    # игнорирование рабочих CSV, Hypotheses.lean, .venv и кэшей
│
├── prompts/
│   ├── gen_molecule.md           # prompt тест-анализа: создаёт A/S/D/G
│   └── gen_check_list.md         # prompt тест-дизайна: создаёт tests.csv
│
├── data/
│   ├── actions.csv.template      # шаблон действий A + колонка mс
│   ├── states.csv.template       # шаблон состояний S + колонка mс
│   ├── datasets.csv.template     # шаблон датасетов D + колонка mс
│   ├── goals.csv.template        # шаблон целей G + колонка mс
│   ├── tests.csv.template        # шаблон чек-листа тестов
│   ├── test_cases.csv.template   # эталон заголовка Qase CSV v2 для тест-документации
│   │
│   ├── checks/                   # создаётся автоматически; сюда пишется cover_repo.csv
│   │
│   └── lean/
│       ├── lakefile.toml         # конфигурация Lake-проекта
│       ├── lean-toolchain        # закреплённая версия Lean 4.36.0
│       ├── Hypotheses.lean.template # пустой шаблон гипотез человека
│       └── lake-manifest.json    # генерируется Lake, в git не входит
│
├── src/
│   └── sfdpo_test_design_mcp/
│       ├── server.py             # MCP-сервер: prompts, tools, instructions
│       ├── cli.py                # ручной CLI: prompt, test cases, trace, lean, reset
│       ├── prompts.py            # общий рендер prompt-шаблонов
│       ├── csv_io.py             # чтение CSV и разбор списков ID
│       ├── test_cases.py         # генерация data/test_cases_<timestamp>.csv в формате Qase CSV v2
│       ├── trace_matrix.py       # подсчёт mс и генерация cover_repo.csv
│       ├── lean4.py              # запуск lake env lean и отчёт lean4.*
│       ├── reset.py              # сброс артефактов к шаблонам
│       └── paths.py              # фиксированный путь data/ и безопасные пути
│
└── tests/
    ├── test_prompts.py           # тесты prompt-рендера и CLI
    ├── test_test_cases.py        # тесты генерации Qase CSV
    ├── test_reset.py             # тест сброса tests.csv и test_cases_*.csv
    └── test_trace_matrix.py      # тесты mс и cover_repo.csv
```

`data/checks/cover_repo.csv`, `data/lean/Hypotheses.lean`, `data/lean/.lake/`, `data/*.csv`, `.venv/` и `*.egg-info/` генерируются локально и в git не входят.

