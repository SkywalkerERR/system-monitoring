# System Monitor

Терминальный системный монитор для **Windows** — практический аналог `htop`.

Показывает CPU, RAM, диск, температуру (если доступна), скорость сети по активному интерфейсу, аптайм и имя ПК. Интерфейс обновляется в консоли через [Rich](https://github.com/Textualize/rich).

## Возможности

- Интерактивное **меню** перед мониторингом
- **Общая статистика** — CPU / RAM / Disk / сеть / температура / аптайм
- Отдельные режимы: **CPU**, **RAM**, **Диск**, **Сеть**
- В режимах CPU / RAM / Диск — **топ процессов** по выбранной метрике (по убыванию)
- **Настройки**: диск, интервал обновления, размер топа
- Температура — `psutil` → WMI, иначе `N/A` (без падения) 
- Сеть — ↓/↑ только по активному интерфейсу

## Требования

- Windows
- Python **3.10+**

## Установка

```powershell
git clone https://github.com/USERNAME/system-monitor.git
cd system-monitor

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -e .
```

Если PowerShell блокирует активацию venv:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Установка через `pipx` (команда доступна глобально)

Не нужно активировать `.venv`: `pipx` ставит утилиту в отдельное окружение и добавляет команду `system-monitor` в PATH.

```powershell
pipx install -e E:\projects\pet-projects\system-monitor
```

После этого запуск из любого места:

```powershell
system-monitor
```

### Удаление установки `pipx` 

```powershell
pipx uninstall system-monitor
```

Удаляются команда и изолированное окружение со всеми зависимостями. Папка проекта на диске при этом остаётся.

## Запуск

```powershell
system-monitor
system-monitor --interval 1 --disk D:\ --top 15
python -m system_monitor
```

После запуска откроется меню:

1. Общая статистика  
2. CPU — загрузка и топ процессов  
3. RAM — память и топ процессов  
4. Диск — использование и топ по I/O  
5. Сеть — скорость активного интерфейса  
6. Настройки  
0. Выход  

| Аргумент | Короткий | По умолчанию | Описание |
|----------|----------|--------------|----------|
| `--interval` | `-i` | `2` | Интервал обновления (можно сменить в меню) |
| `--disk` | `-d` | `C:\` | Диск по умолчанию |
| `--top` | `-n` | `10` | Сколько процессов в топе (1–50) |

## Управление

- В **меню**: цифра пункта + Enter  
- В **мониторе**: **Ctrl+C** — назад в меню  
- Пункт **0** в меню — выход из программы

## Тесты

```powershell
pip install -e ".[dev]"
pytest
```

Покрыто unit-тестами (без живого UI): нормализация диска, скорость сети, CLI-аргументы, фильтр системных процессов.

## CI

На каждый push/PR в `main` GitHub Actions запускает `pytest` на Python 3.10 / 3.12 / 3.13  
(файл: `.github/workflows/ci.yml`).

Статус смотри во вкладке **Actions** репозитория.

## Как устроен проект (для изучения)

1. `cli.py` → `menu.py` — меню и настройки  
2. `collector.py` — сбор snapshot под выбранный режим  
3. `metrics.py` / `network.py` / `temperature.py` / `processes.py` — данные  
4. `ui.py` — экраны `overview` / `cpu` / `ram` / `disk` / `network`  

Ключевая идея: меню выбирает **режим**, collector собирает **данные**, ui только **рисует**.

## Замечания

- Температура на Windows часто недоступна без спец. драйверов/утилит — это нормально.
- Сеть считается по одному активному интерфейсу, не как сумма всех.
- Топ процессов по **сети** на Windows без спец. прав обычно недоступен — в сетевом режиме показывается только интерфейс.
- Первый тик CPU/сети/I/O может быть около нуля: нужен «прогрев» и дельта между замерами.

## Стек

| Библиотека | Зачем |
|------------|--------|
| [psutil](https://github.com/giampaolo/psutil) | CPU, RAM, диск, сеть, аптайм |
| [rich](https://github.com/Textualize/rich) | Live UI, полоски, панели |
| [WMI](https://pypi.org/project/WMI/) | Попытка прочитать температуру |

## Структура

```text
system-monitor/
├── .github/
│   └── workflows/
│       └── ci.yml              # GitHub Actions: pytest
├── pyproject.toml
├── README.md
├── .gitignore
├── tests/
│   ├── test_metrics.py
│   ├── test_network.py
│   ├── test_cli.py
│   └── test_processes.py
└── src/
    └── system_monitor/
        ├── __init__.py
        ├── __main__.py
        ├── cli.py
        ├── menu.py
        ├── config.py
        ├── collector.py
        ├── metrics.py
        ├── network.py
        ├── processes.py
        ├── temperature.py
        └── ui.py
```

## `pyproject.toml` в двух словах

Современный манифест Python-проекта: имя/версия, зависимости, точка входа `system-monitor = system_monitor.cli:main`, сборка через `hatchling`.

```powershell
pip install -e .     # editable-установка
system-monitor -h    # справка
```

## Планы

- [ ] Простой GUI
- [ ] LibreHardwareMonitor для температуры
- [ ] Выбор сетевого интерфейса в настройках
- [ ] Linux / macOS

## Лицензия

MIT
