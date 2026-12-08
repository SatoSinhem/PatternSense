# PatternSense

Learn design patterns by example: clear explanations, code samples and exercises.

## Структура проекта

- `index.html` - разметка страниц и точка подключения ресурсов
- `css/style.css` - точка входа для стилей
- `css/modules/` - базовые стили, карточки, профиль и посадочная страница
- `js/modules/patterns.js` - база паттернов
- `js/modules/categories.js` - конфигурация категорий
- `js/modules/progress.js` - локальный прогресс и хранилище
- `js/modules/ui.js` - карточки, поиск, фильтры и анимации
- `js/modules/auth-landing.js` - аккаунты, страницы и посадочный контент
- `js/modules/app.js` - стартовая инициализация

## Запуск

Откройте проект через локальный сервер:

```powershell
python -m http.server 4173
```

Затем перейдите на `http://127.0.0.1:4173`.
