# Skystore — интернет-магазин на Django

Учебный проект: каталог товаров с категориями, блог, административная панель,
медиафайлы, наполнение базы через фикстуры и собственную management-команду,
а также собственная модель пользователя с регистрацией и входом по e-mail.

## Стек

- Python 3.14, Django 6.1
- PostgreSQL 18 (драйвер `psycopg2-binary`)
- Pillow — работа с изображениями товаров и аватарами
- python-dotenv — чтение настроек из `.env`
- IPython — интерактивный `manage.py shell`
- Почта в разработке — консольный бэкенд (письма печатаются в терминал)

## Структура

```
manage.py
skystore/            # настройки проекта и корневые маршруты
catalog/             # приложение каталога
  models.py          # Category, Product, Contact
  admin.py           # настройки админки
  forms.py           # ProductForm: валидация и стилизация полей
  constants.py       # FORBIDDEN_WORDS, ограничения для изображений
  views.py           # CRUD товаров, главная страница и контакты
  urls.py            # маршруты каталога
  migrations/        # история миграций
  fixtures/          # categories.json, products.json
  management/commands/load_test_data.py
  templates/         # base.html, menu.html, home.html, product_*.html, contacts.html
blog/                # приложение блога (BlogPost, CRUD, счётчик просмотров)
users/               # приложение пользователей
  models.py          # User(AbstractUser), UserManager
  forms.py           # RegisterForm, EmailLoginForm, ProfileForm
  views.py           # регистрация, вход, выход, профиль
  urls.py            # маршруты /users/
  admin.py           # админка с e-mail вместо username
  migrations/        # 0001_initial
  templates/users/   # register.html, login.html, profile.html
screenshots/         # скриншоты работы в shell (задание 5)
.env.sample          # шаблон переменных окружения
```

## Запуск

1. Клонировать репозиторий и перейти в него:

   ```bash
   git clone https://github.com/AlexandrNihsemes/Online-store.git
   cd Online-store
   ```

2. Создать и активировать виртуальное окружение, установить зависимости:

   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # Linux/macOS
   pip install -r requirements.txt
   ```

3. Создать базу данных в PostgreSQL:

   ```sql
   CREATE DATABASE skystore_auth WITH ENCODING 'UTF8';
   ```

4. Скопировать `.env.sample` в `.env` и указать свои значения:

   ```
   DB_NAME=skystore_auth
   DB_USER=postgres
   DB_PASSWORD=your-password
   DB_HOST=127.0.0.1
   DB_PORT=5432
   ```

5. Применить миграции и создать суперпользователя:

   ```bash
   python manage.py migrate
   python manage.py create_groups
   python manage.py createsuperuser
   ```

   `createsuperuser` спрашивает **e-mail**, а не имя пользователя: в проекте
   `AUTH_USER_MODEL = "users.User"` и `USERNAME_FIELD = "email"`.
   `create_groups` создаёт группу «Модератор продуктов» с нужными правами
   (см. раздел «Модерация продуктов»).

6. Запустить сервер:

   ```bash
   python manage.py runserver
   ```

   Главная — http://127.0.0.1:8000/, контакты — http://127.0.0.1:8000/contacts/,
   регистрация — http://127.0.0.1:8000/users/register/, админка — http://127.0.0.1:8000/admin/.

> Если база создавалась до появления приложения `users`, миграции на ней не применятся:
> в старой схеме есть `auth_user`, а проект теперь использует `users_user`.
> Нужна новая база (или удаление старой).

## Пользователи и доступ

Модель `users.User` наследует `AbstractUser`; поля `username` нет, вход выполняется
по `email` (`USERNAME_FIELD`), адрес уникален. Дополнительные поля:

| Поле | Тип | Назначение |
|---|---|---|
| `email` | `EmailField(unique=True)` | логин и адрес для писем |
| `avatar` | `ImageField(upload_to="avatars/")` | аватар, необязательно |
| `phone` | `CharField(max_length=20)` | номер телефона |
| `country` | `CharField(max_length=100)` | страна |

Что реализовано:

- регистрация (`RegisterForm`): e-mail, аватар, телефон, страна, пароль и
  подтверждение пароля; проверка занятого адреса и совпадения паролей;
- приветственное письмо после регистрации через `send_mail`; сбой почты не отменяет
  создание аккаунта — пользователь увидит предупреждение;
- вход по e-mail и паролю (`EmailLoginForm`), ошибки входа выводятся на форме;
- выход — POST-запрос из меню;
- редактирование профиля авторизованным пользователем (`/users/profile/`);
- в админке пользователи создаются и редактируются по e-mail.

## Модерация продуктов

Новые товары создаются неопубликованными и попадают на проверку модератору.

Поля модели `Product`:

| Поле | Тип | Назначение |
|---|---|---|
| `is_published` | `BooleanField(default=False)` | публикация: по умолчанию товар не опубликован |
| `owner` | `ForeignKey(users.User, on_delete=SET_NULL)` | владелец, заполняется автоматически при создании |

Кастомное право модели: `can_unpublish_product` — «Может отменять публикацию продукта».

Роль «Модератор продуктов» создаётся командой:

```bash
python manage.py create_groups
```

Команда идемпотентна: создаёт группу (если её нет) и выдаёт ей права
`can_unpublish_product` и `delete_product`. Повторный запуск только обновляет набор прав.

Как работает доступ:

- владелец правит и удаляет свои товары, посторонний получает 403;
- модератор правит и удаляет любые товары, видит черновики в каталоге;
- черновик открывается только владельцу и модератору, остальным — 404;
- отмена публикации — `POST /products/<pk>/unpublish/`, только с правом
  `can_unpublish_product` (GET вернёт 405, без права — 403);
- в шаблонах кнопки «Редактировать» и «Удалить» видны владельцу и модератору,
  «Отменить публикацию» — только модератору;
- публикация обратно выполняется в админке: в списке товаров колонка `is_published`
  редактируется прямо в таблице, там же фильтр по статусу и владелец.

## Страницы и права доступа

| Адрес | Доступ | Описание |
|---|---|---|
| `/` и `/home/` | всем | список товаров с пагинацией; черновики видят только владелец и модератор |
| `/products/<pk>/` | только вход, владелец или модератор для черновика | карточка товара |
| `/products/add/` | только вход | добавление товара (создаётся черновиком, владелец — автор) |
| `/products/<pk>/edit/` | только вход, владелец или модератор | редактирование товара |
| `/products/<pk>/delete/` | только вход, владелец или модератор | удаление товара |
| `/products/<pk>/unpublish/` | модератор, POST | отмена публикации товара |
| `/contacts/` | всем | контакты и форма обратной связи |
| `/blogs/` | всем | блог |
| `/users/register/` | всем | регистрация |
| `/users/login/` | всем | вход |
| `/users/logout/` | только вход, POST | выход |
| `/users/profile/` | только вход | профиль |
| `/admin/` | персонал | админка |

Закрытие реализовано через `LoginRequiredMixin` в class-based views каталога;
анонимный пользователь перенаправляется на `/users/login/?next=...`.
Публичным остаётся только список товаров, а в нём — только опубликованные.
Проверка владельца и модератора — в `ProductOwnerOrModeratorMixin`: посторонний
получает 403, черновик постороннему недоступен (404).

## Наполнение базы

Данные хранятся в фикстурах `catalog/fixtures/categories.json` и `products.json`
(UTF-8). Загрузить их по отдельности:

```bash
python manage.py loaddata categories.json
python manage.py loaddata products.json
```

Или одной командой — она сначала очищает таблицы продуктов и категорий,
а затем загружает фикстуры:

```bash
python manage.py load_test_data
```

## Модели

| Модель   | Поля                                                                                                   |
|----------|--------------------------------------------------------------------------------------------------------|
| Category | `name`, `description`                                                                                  |
| Product  | `name`, `description`, `image`, `category` (FK → Category), `price`, `created_at`, `updated_at`, `is_published`, `owner` (FK → User) |
| Contact  | `country`, `inn`, `address`, `phone`, `email` — контактные данные на странице `/contacts/`             |
| BlogPost | `title`, `content`, `preview`, `created_at`, `is_published`, `views_count`                             |
| User     | `email` (логин, уникальный), `avatar`, `phone`, `country` + стандартные поля `AbstractUser`            |

## Карточки товаров

CRUD реализован на `django.forms` и class-based views:

| Действие       | URL                          | View                 |
|----------------|------------------------------|----------------------|
| Список         | `/`                          | `HomeView`           |
| Просмотр       | `/products/<pk>/`            | `ProductDetailView`  |
| Создание       | `/products/add/`             | `ProductCreateView`  |
| Редактирование | `/products/<pk>/edit/`       | `ProductUpdateView`  |
| Удаление       | `/products/<pk>/delete/`     | `ProductDeleteView`  |
| Отмена публикации | `/products/<pk>/unpublish/` | `unpublish_product` |

Валидация формы `ProductForm` (`catalog/forms.py`):

- список запрещённых слов вынесен в константу `FORBIDDEN_WORDS` (`catalog/constants.py`)
  и проверяется в `name` и `description` без учёта регистра;
- `clean_price` не пропускает отрицательную цену и возвращает понятное пользователю сообщение;
- `clean_image` принимает только JPEG и PNG размером до 5 МБ;
- стилизация всех полей (Bootstrap-классы `form-control`, `form-select`, `form-check-input`)
  выполняется в методе `__init__`.

## Тесты

```bash
python manage.py test
```

42 теста: страницы и CRUD каталога, валидация формы товара (запрещённые слова,
цена, изображения), контакты, блог (публикация, просмотры, письмо, CRUD),
модерация (`catalog/tests_moderation.py`): черновики не видны анониму, владелец
правит только свои товары, модератор — любые, отмена публикации по POST и только
с правом `can_unpublish_product`, работа команды `create_groups`.
Тесты создают отдельную базу и не затрагивают рабочие данные.

## Работа в shell

Скриншоты сессии лежат в папке [`screenshots/`](screenshots/): создание категорий и продуктов,
выборка всех категорий и продуктов, фильтрация продуктов по категории, обновление цены
и удаление продукта. Рядом с каждым `.png` лежит `.txt` с текстом этой же сессии.

## Правила работы с Git (GitFlow)

- `main` — стабильная ветка, только проверенный код;
- `develop` — основная ветка разработки;
- `feature/<название>` — ветки под отдельные задачи, вливаются в `develop` через pull request.
