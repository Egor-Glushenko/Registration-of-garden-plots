"""Report of the practical work 15 (automated tests on pytest)."""
import pathlib

from report_kit import (
    appendix, code, fill_title_page, figure, heading, new_report,
    paragraph, reset_figures, save_report, subheading, table,
)

ROOT = pathlib.Path(r"C:\Users\samsu\Desktop\Registration-of-garden-plots-main")


def test_tree():
    """Build the test structure summary from the real files."""
    lines = ["conftest.py — общие фикстуры (9)"]
    for folder in ("registry/tests", "accounts/tests"):
        for path in sorted((ROOT / folder).glob("test_*.py")):
            count = path.read_text(encoding="utf-8").count("def test_")
            lines.append(f"{folder}/{path.name} — тестов: {count}")
    return "\n".join(lines)


def build():
    reset_figures("В")
    document = new_report()
    fill_title_page(document, 15, "Автоматизированное тестирование проекта на pytest")
    document.add_page_break()

    heading(document, "1. Тема и цель работы")
    paragraph(document, "Тема — автоматизированное тестирование Django-проекта.")
    paragraph(document, "Цель работы — настроить окружение pytest и pytest-django, организовать "
                        "структуру тестов, создать общие фикстуры и покрыть проверками модели, "
                        "менеджеры, маршруты, представления, формы, подсистему пользователей и "
                        "разграничение доступа проекта «Садовый реестр».")

    heading(document, "2. Постановка задачи")
    table(document, ["Задача", "Как выполнена"], [
        ["Настроить окружение тестирования",
         "pytest и pytest-django, pytest.ini с модулем настроек Django"],
        ["Организовать структуру тестов",
         "каталоги тестов в приложениях registry и accounts"],
        ["Создать общие фикстуры",
         "conftest.py: пользователи, участки, аренда, авторизованные клиенты"],
        ["Протестировать модели и менеджеры",
         "создание объектов и связей, методы QuerySet, агрегаты"],
        ["Протестировать маршруты, представления и формы",
         "тестовый клиент, статусы ответов, контекст шаблонов, валидация форм"],
        ["Протестировать пользователей и разграничение доступа",
         "регистрация, вход, профиль, пароли, два аккаунта и чужие записи"],
        ["Найти и исправить ошибки, зафиксировать результат",
         "полный прогон pytest, check, flake8 и коммит"],
    ], [6.4, 9.6], caption="Таблица 1 – Постановка задачи")

    heading(document, "3. Настройка окружения")
    paragraph(document, "Библиотеки pytest и pytest-django вынесены в requirements-dev.txt. "
                        "Файл pytest.ini задаёт модуль настроек Django, маски имён тестовых "
                        "файлов и каталоги поиска, поэтому достаточно выполнить pytest из "
                        "корня проекта.")
    code(document, """# requirements-dev.txt
-r requirements.txt
pytest>=8.0
pytest-django>=4.9
flake8>=7.0
django-debug-toolbar>=5.0

# pytest.ini
[pytest]
DJANGO_SETTINGS_MODULE = garden_site.settings
python_files = tests.py test_*.py *_tests.py
addopts = -ra
testpaths = registry accounts""")
    paragraph(document, "В настройках для тестов подключается быстрый хешер паролей — иначе "
                        "создание пользователей в каждом тесте замедляет прогон в десятки раз.")
    code(document, """TESTING = "pytest" in sys.modules or "test" in sys.argv
if TESTING:
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]""")

    heading(document, "4. Структура тестов")
    paragraph(document, "Тесты сгруппированы по приложениям: registry/tests для реестра и "
                        "accounts/tests для пользователей. Общие фикстуры вынесены в conftest.py "
                        "корня проекта.")
    code(document, test_tree())

    heading(document, "5. Общие фикстуры")
    paragraph(document, "В conftest.py девять фикстур: пользователи (владелец, второй "
                        "пользователь, сотрудник), участки (свободный и с владельцем), активная "
                        "аренда и авторизованные клиенты. Все они используют db из "
                        "pytest-django, поэтому работают в тестовой базе и не меняют основную.")
    code(document, """@pytest.fixture
def owner_user(db, password):
    user = _create_user("owner", password, display_name="Владелец Тестов")
    Owner.objects.create(user=user, full_name=user.display_name, phone=user.phone, email=user.email)
    return user

@pytest.fixture
def active_lease(db, plot, owner_user):
    today = timezone.localdate()
    return Lease.objects.create(
        plot=plot, owner=owner_user.get_owner(),
        start_date=today + timedelta(days=1), end_date=today + timedelta(days=30),
        status=LeaseStatus.ACTIVE,
    )

@pytest.fixture
def logged_client(client, owner_user):
    client.force_login(owner_user)
    return client""")
    paragraph(document, "Пример теста с фикстурами и параметризацией:")
    code(document, """pytestmark = pytest.mark.django_db

@pytest.mark.parametrize("url", [
    "/registry/leases/", "/registry/leases/add/", "/accounts/profile/",
])
def test_login_required_pages_redirect_anonymous(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert reverse("accounts:login") in response["Location"]""")

    heading(document, "6. Тестирование моделей и менеджеров")
    paragraph(document, "Проверяются создание объектов и связи (участок — владелец, аренда — "
                        "участок и арендатор), строковое представление, вычисляемое поле "
                        "membership_fee, методы менеджеров и QuerySet: active(), overlapping(), "
                        "posted(), free(), search(), with_totals().")
    code(document, """def test_lease_overlapping_finds_intersection(plot, owner_user):
    owner = owner_user.get_owner()
    today = timezone.localdate()
    Lease.objects.create(plot=plot, owner=owner, start_date=today,
                         end_date=today + timedelta(days=9), status=LeaseStatus.ACTIVE)

    assert Lease.objects.overlapping(plot, today + timedelta(days=5),
                                     today + timedelta(days=15)).exists()
    assert not Lease.objects.overlapping(plot, today + timedelta(days=20),
                                         today + timedelta(days=25)).exists()

def test_lease_overlapping_excludes_the_edited_record(active_lease):
    assert Lease.objects.overlapping(
        active_lease.plot, active_lease.start_date, active_lease.end_date,
        exclude_pk=active_lease.pk).exists() is False""")

    heading(document, "7. Тестирование маршрутов и представлений")
    paragraph(document, "Проверяются все именованные маршруты, адреса объектов, ответы 404 на "
                        "несуществующие адреса и доступ к страницам. Отдельный модуль "
                        "test_urls.py фиксирует соответствие reverse() и фактических адресов.")
    code(document, """@pytest.mark.parametrize("name, kwargs, expected", [
    ("registry:plots", {}, "/registry/plots/"),
    ("registry:lease_create", {}, "/registry/leases/add/"),
    ("accounts:login", {}, "/accounts/login/"),
    ("accounts:profile", {}, "/accounts/profile/"),
])
def test_static_routes(name, kwargs, expected):
    assert reverse(name, kwargs=kwargs) == expected

def test_unknown_address_returns_404(client):
    assert client.get("/registry/plots/no-such-plot/").status_code == 404""")

    heading(document, "8. Тестирование форм")
    paragraph(document, "Формы проверяются на корректные и некорректные данные: прошедшая дата "
                        "аренды, обратный период, занятость участка, конфликт при редактировании "
                        "(запись исключается из проверки), размер изображения, будущая дата "
                        "платежа и некорректные параметры фильтра.")
    code(document, """def test_overlapping_lease_is_reported_as_common_error(self):
    make_lease(self.plot, self.owner, start=today + timedelta(days=1),
               end=today + timedelta(days=9))
    form = LeaseForm(self._payload())
    self.assertFalse(form.is_valid())
    self.assertTrue(form.non_field_errors())

def test_cancelled_lease_does_not_block_the_plot(self):
    cancel = make_lease(self.plot, self.owner, ...)
    cancel.cancel()
    self.assertTrue(LeaseForm(self._payload()).is_valid())""")

    heading(document, "9. Тестирование подсистемы пользователей")
    paragraph(document, "Проверяются пользовательская модель и хеширование паролей, регистрация "
                        "(включая создание карточки владельца и отказ при занятой почте), вход и "
                        "выход, профиль, смена и восстановление пароля с письмом из mail.outbox.")
    code(document, """def test_password_reset_sends_email_and_sets_new_password(client, owner_user):
    response = client.post(reverse("accounts:password_reset"), {"email": owner_user.email})
    assert response.status_code == 302
    assert len(mail.outbox) == 1
    assert "password/reset/" in mail.outbox[0].body

def test_registration_creates_user_and_owner_profile(client):
    response = client.post(reverse("accounts:register"), register_payload())
    assert response.status_code == 302
    assert Owner.objects.get(user__username="newgardener").full_name == "Новый Садовод\"""")

    heading(document, "10. Тестирование разграничения доступа")
    paragraph(document, "Сценарии проверяются с двумя аккаунтами: каждый видит только свои аренды, "
                        "чужая запись открывается как 404, отменить чужую аренду нельзя, а "
                        "сотрудник видит все записи.")
    code(document, """def test_list_shows_only_own_leases(self):
    make_lease(make_plot(plot_number="92"), self.bob.get_owner(), ...)
    self.client.force_login(self.alice)
    response = self.client.get(reverse("registry:leases"))
    self.assertEqual([lease.pk for lease in response.context["leases"]], [self.lease.pk])

def test_foreign_lease_cancel_returns_404(self):
    self.client.force_login(self.bob)
    response = self.client.post(reverse("registry:lease_cancel", args=[self.lease.pk]))
    self.assertEqual(response.status_code, 404)
    self.lease.refresh_from_db()
    self.assertEqual(self.lease.status, LeaseStatus.ACTIVE)""")

    heading(document, "11. Запуск и отладка тестов")
    paragraph(document, "Использованы разные режимы запуска: весь набор, отдельное приложение, "
                        "выбор по имени и один конкретный тест.")
    code(document, """> pytest -q
230 passed in 2.37s

> pytest accounts/tests/test_views.py -v
16 passed in 0.49s

> pytest -k "password or access" -q
34 passed, 196 deselected in 0.80s

> pytest registry/tests/test_forms.py::LeaseFormTests::test_overlapping_lease_is_reported_as_common_error -v
registry/tests/test_forms.py::LeaseFormTests::test_overlapping_lease_is_reported_as_common_error PASSED
1 passed in 0.24s""")

    subheading(document, "11.1. Ошибка, найденная тестами")
    paragraph(document, "Тест регистрации со слабым паролем сначала падал: приложение принимало "
                        "пароль «123». Причина — в настройках не был задан AUTH_PASSWORD_VALIDATORS "
                        "(по умолчанию список валидаторов пуст), поэтому UserCreationForm не "
                        "проверял надёжность пароля. После добавления валидаторов тест проходит.")
    code(document, """> pytest accounts/tests/test_views.py::test_registration_rejects_weak_password -q
FAILED accounts/tests/test_views.py::test_registration_rejects_weak_password
1 failed in 0.42s

# после добавления AUTH_PASSWORD_VALIDATORS
> pytest accounts/tests/test_views.py::test_registration_rejects_weak_password -q
1 passed in 0.35s""")
    paragraph(document, "Вторая находка связана со статикой: при проверке страниц ошибок в "
                        "режиме DEBUG=0 выяснилось, что STATIC_URL без ведущей косой черты даёт "
                        "относительные адреса и стили не загружаются на вложенных страницах. "
                        "Исправлено на /static/, проверено на сервере с DEBUG=0.")
    figure(document, "pr14/10_foreign_lease_404.png",
           "Собственная страница 404 — проверяется тестом доступа к чужой аренде")

    heading(document, "12. Итоговая проверка проекта")
    code(document, """> python manage.py check
System check identified no issues (0 silenced).

> python manage.py makemigrations --check --dry-run
No changes detected

> pytest -v
====================== 230 passed, 99 warnings in 2.37s =======================

> flake8 .
(замечаний нет)""")
    paragraph(document, "Проверено, что тесты работают в отдельной тестовой базе: после прогона "
                        "количество записей в рабочей базе не меняется, а тестовые данные "
                        "создаются фикстурами заново для каждого теста.")

    heading(document, "13. Контрольная точка Git")
    table(document, ["Коммит", "Содержание"], [
        ["PR15: автоматизированные тесты на pytest",
         "pytest.ini, conftest.py с фикстурами, тесты пользователей и доступа, маршрутов и "
         "менеджеров, ускорение прогона, исправление политики паролей"],
    ], [7.0, 9.0], caption="Таблица 2 – Коммит ПР15")

    heading(document, "14. Выводы")
    paragraph(document, "Настроено автоматизированное тестирование проекта: 230 тестов покрывают "
                        "модели и менеджеры, маршруты и представления, формы, подсистему "
                        "пользователей и разграничение доступа. Тесты выполняются за несколько "
                        "секунд, изолированы в тестовой базе и уже нашли два дефекта — отсутствие "
                        "политики паролей и относительный STATIC_URL.")

    appendix(document, "Приложение В. Скриншоты и результаты", [
        ("pr13/05_leases_own.png",
         "Список аренды пользователя — проверяется тестом test_list_shows_only_own_leases"),
        ("pr14/11_staff_only_403.png",
         "Страница 403 — проверяется тестом доступа к формам реестра"),
    ])

    save_report(document, "PR15_Глущенко.docx")


if __name__ == "__main__":
    build()
