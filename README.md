# Conway's Game of Life / Игра «Жизнь» Конвея

An interactive, terminal-based implementation of Conway's Game of Life in Python using standard library curses.

Интерактивная консольная реализация игры «Жизнь» Джона Конвея на языке Python с использованием библиотеки curses.

---

## English

### Features
- Interactive console rendering using Unicode-like or standard ASCII elements.
- Preset pattern configurations loaded directly from the menu:
  - Glider
  - Pulsar
  - Gosper Glider Gun
  - Toad
  - Beacon
- Controls to pause/resume, clear the board, manually step frame-by-frame, and control generation speed.

### Installation & How to Run
Ensure you have Python 3 installed. No external dependencies are required.

To run:
```bash
python -m game_of_life
```

To run unit tests:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

### Controls
- **[Space]** - Pause / Resume
- **[S]** - Next generation (only when paused)
- **[C]** - Clear grid
- **[+] / [-]** - Increase / decrease speed (adjust refresh delay)
- **[1-5]** - Load pre-defined configurations
- **[Q]** - Quit game

---

## Русский

### Возможности
- Интерактивный консольный рендеринг на основе стандартных символов терминала.
- Быстрая загрузка предустановленных шаблонов прямо из меню:
  - Глайдер (Glider)
  - Пульсар (Pulsar)
  - Планерное ружье Госпера (Gosper Glider Gun)
  - Жаба (Toad)
  - Маяк (Beacon)
- Управление симуляцией: пауза/старт, очистка поля, пошаговый режим и регулировка скорости поколений.

### Установка и Запуск
Убедитесь, что у вас установлен Python 3. Дополнительных зависимостей не требуется.

Запуск симулятора:
```bash
python -m game_of_life
```

Запуск юнит-тестов:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

### Управление
- **[Пробел]** - Пауза / Старт симуляции
- **[S]** - Следующий шаг (только на паузе)
- **[C]** - Очистить поле
- **[+] / [-]** - Увеличить / уменьшить скорость (изменение задержки)
- **[1-5]** - Загрузить предустановленные конфигурации шаблонов
- **[Q]** - Выход из игры
