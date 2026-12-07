"""Report of the practical work 14 (users and access control)."""
from report_kit import (
    appendix, code, fill_title_page, figure, heading, new_report,
    paragraph, reset_figures, save_report, table,
)


def build():
    reset_figures("Б")
    document = new_report()
    fill_title_page(document, 14, "Пользователи в Django: регистрация и разграничение доступа")
    document.add_page_break()

    heading(document, "1. Тема и цель работы")
    paragraph(document, "Тема — работа с пользователями в Django.")
    paragraph(document, "Цель работы — освоить пользовательскую модель на основе AbstractUser, "
                        "регистрацию, вход и выход, работу с профилем, смену и восстановление "
                        "пароля с отправкой письма, а также разграничение доступа к данным "
                        "индивидуального проекта «Садовый реестр».")

    heading(document, "2. Постановка задачи")
    table(document, ["Задача", "Как выполнена"], [
        ["Создать пользовательскую модель",
         "User на основе AbstractUser с именем для отображения и телефоном, AUTH_USER_MODEL"],
        ["Реализовать регистрацию",
         "UserCreationForm и CreateView, проверка почты, создание карточки владельца"],
        ["Настроить вход и выход",
         "LoginView и LogoutView, навигация зависит от состояния входа"],
        ["Реализовать профиль",
         "UpdateView для текущего пользователя, логин только для чтения"],
        ["Настроить смену и восстановление пароля",
         "представления Django, письмо с токеном, файловый почтовый бэкенд"],
        ["Разграничить доступ",
         "аренда только для вошедших и только свои записи, изменение реестра — сотрудникам"],
        ["Настроить группы и разрешения",
         "группа «Реестр», пользовательское разрешение can_release_plot"],
    ], [6.0, 10.0], caption="Таблица 1 – Постановка задачи")

    heading(document, "3. Пользовательская модель")
    paragraph(document, "Создано приложение accounts с моделью User на основе AbstractUser: "
                        "добавлены имя для отображения (вместо технического логина в интерфейсе) "
                        "и телефон. Модель подключена через AUTH_USER_MODEL, поэтому Django "
                        "использует её для аутентификации, сессий и административной панели.")
    code(document, """class User(AbstractUser):
    display_name = models.CharField("Имя для отображения", max_length=150, blank=True)
    phone = models.CharField("Телефон", max_length=40, blank=True, validators=[validate_phone])

    class Meta:
        verbose_name = "Пользователь"

    def __str__(self):
        return self.display_name or self.get_full_name() or self.username

    def get_owner(self):
        return getattr(self, "owner_profile", None)


# garden_site/settings.py
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "home:index"
LOGOUT_REDIRECT_URL = "home:index\"""")
    paragraph(document, "Карточка владельца реестра связана с учётной записью полем Owner.user "
                        "(OneToOneField, on_delete=SET_NULL, related_name=\"owner_profile\"). "
                        "Административная панель расширена: в списке пользователей видны имя, "
                        "почта, телефон и признаки staff, добавлены поиск и фильтры.")

    heading(document, "4. Регистрация пользователей")
    paragraph(document, "Регистрация построена на UserCreationForm и CreateView. Форма проверяет "
                        "уникальность почты (она нужна для восстановления пароля), пароль проходит "
                        "настроенные валидаторы, а после сохранения автоматически создаётся "
                        "карточка владельца — пользователь сразу может оформлять аренду.")
    code(document, """class RegisterForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(label="Электронная почта", required=True)
    display_name = forms.CharField(label="Имя для отображения", max_length=150)
    phone = forms.CharField(label="Телефон", max_length=40)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "display_name", "email", "phone")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с такой почтой уже зарегистрирован.")
        return email


class RegisterView(CreateView):
    model = User
    form_class = RegisterForm
    success_url = reverse_lazy("accounts:register_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        services.get_or_create_owner(self.object)     # профиль владельца
        return response""")
    figure(document, "pr14/01_register_form.png", "Форма регистрации пользователя")
    figure(document, "pr14/02_register_done.png", "Страница успешной регистрации")

    heading(document, "5. Вход и выход")
    paragraph(document, "Вход и выход выполняются стандартными представлениями LoginView и "
                        "LogoutView с собственными шаблонами. Навигация зависит от состояния "
                        "пользователя: анонимный видит «Вход» и «Регистрация», авторизованный — "
                        "своё имя, профиль и кнопку «Выход». Выход выполняется POST-запросом: "
                        "так требует Django 5 и это защищает от случайного выхода по ссылке.")
    code(document, """path("login/", views.SiteLoginView.as_view(), name="login"),
path("logout/", LogoutView.as_view(next_page="home:index"), name="logout"),

# шаблон навигации
{% if user.is_authenticated %}
  <a class="nav-link" href="{% url 'accounts:profile' %}">{{ user.title }}</a>
  <form method="post" action="{% url 'accounts:logout' %}">
    {% csrf_token %}<button class="nav-link-button" type="submit">Выход</button>
  </form>
{% else %}
  <a class="nav-link" href="{% url 'accounts:login' %}">Вход</a>
  <a class="nav-link" href="{% url 'accounts:register' %}">Регистрация</a>
{% endif %}""")
    figure(document, "pr14/12_nav_anonymous.png", "Навигация для неавторизованного пользователя", width=16)
    figure(document, "pr14/04_nav_authorised.png", "Навигация для авторизованного пользователя", width=16)

    heading(document, "6. Профиль пользователя")
    paragraph(document, "Профиль редактируется через UpdateView: объектом служит текущий "
                        "пользователь. Логин показан, но недоступен для изменения (disabled), а "
                        "после сохранения имя, почта и телефон синхронизируются с карточкой "
                        "владельца сервисом sync_owner_profile().")
    figure(document, "pr14/06_profile_form.png", "Форма профиля: логин только для чтения")
    figure(document, "pr14/07_profile_saved.png", "Профиль обновлён: сообщение и новые данные")

    heading(document, "7. Смена и восстановление пароля")
    paragraph(document, "Смена пароля реализована PasswordChangeView и PasswordChangeDoneView. "
                        "Для забытого пароля используются четыре представления Django: запрос "
                        "почты, страница «письмо отправлено», установка нового пароля по ссылке с "
                        "токеном и итоговая страница. Письма отправляются файловым бэкендом в "
                        "каталог sent_emails/, поэтому процесс можно проверить локально.")
    code(document, """EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = BASE_DIR / "sent_emails"
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24 * 3

# accounts/templates/accounts/emails/password_reset_email.txt
Здравствуйте, {{ user.get_username }}!
Чтобы задать новый пароль, откройте ссылку:
{{ protocol }}://{{ domain }}{% url 'accounts:password_reset_confirm' uidb64=uid token=token %}""")
    paragraph(document, "Письмо в каталоге sent_emails/ (фрагмент, тема и ссылка с токеном):")
    code(document, """Content-Type: text/plain; charset="utf-8"
Subject: =?utf-8?b?0JLQvtGB0YHRgtCw0L3QvtCy0LvQtdC90LjQtSDQv9Cw0YDQvtC70Y8=?=
To: maria@example.org
From: registry@example.org

Здравствуйте, maria!
Вы запросили восстановление пароля на сайте «Садовый реестр».
Чтобы задать новый пароль, откройте ссылку:
http://127.0.0.1:8123/accounts/password/reset/MQ/c1ab-7f3d9e2b4a6c/
С уважением, Садовый реестр""")
    figure(document, "pr14/08_password_change.png", "Смена пароля авторизованным пользователем")
    figure(document, "pr14/09_password_reset.png", "Запрос восстановления пароля")

    heading(document, "8. Разграничение доступа")
    paragraph(document, "Правила доступа описаны двумя примесями: OwnerScopeMixin ограничивает "
                        "аренды владельцем записи (сотрудник видит все), StaffRequiredMixin "
                        "закрывает изменение реестра — анонимного пользователя отправляет на "
                        "вход, остальным возвращает 403. Арендатор новой записи назначается на "
                        "сервере из учётной записи, поэтому подменить его через форму нельзя.")
    table(document, ["Раздел", "Анонимный", "Обычный пользователь", "Сотрудник"], [
        ["Участки, владельцы, платежи, статистика", "чтение", "чтение", "чтение"],
        ["Изменение участков, владельцев, платежей", "→ вход", "403", "разрешено"],
        ["Список и карточки аренды", "→ вход", "только свои", "все"],
        ["Чужая аренда", "→ вход", "404", "200"],
        ["Создание и отмена аренды", "→ вход", "своя", "любая"],
        ["Освобождение участка в админке", "—", "нет действия", "с can_release_plot"],
    ], [5.8, 3.0, 4.0, 3.2], caption="Таблица 2 – Правила доступа")
    code(document, """class OwnerScopeMixin(LoginRequiredMixin):
    def scoped(self, queryset):
        if self.request.user.is_staff:
            return queryset
        owner = self.request.user.get_owner()
        return queryset.filter(owner=owner) if owner else queryset.none()


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied
        return super().handle_no_permission()""")
    figure(document, "pr14/10_foreign_lease_404.png", "Чужая аренда: страница 404")
    figure(document, "pr14/11_staff_only_403.png", "Обычный пользователь на форме участка: 403")
    figure(document, "pr14/05_leases_own.png", "Список аренды: только записи текущего пользователя")

    heading(document, "9. Группы и разрешения")
    paragraph(document, "Создана группа «Реестр» с разрешениями на просмотр и изменение участков, "
                        "просмотр владельцев, аренд и платежей. Дополнительно объявлено "
                        "пользовательское разрешение registry.can_release_plot: действие "
                        "«Освободить участки» в административной панели показывается только при "
                        "наличии этого разрешения, а сам обработчик повторно проверяет право.")
    code(document, """# registry/models.py
class Plot(TimeStampedModel):
    class Meta:
        permissions = [("can_release_plot", "Может освобождать участки")]

# registry/admin.py
def get_actions(self, request):
    actions = super().get_actions(request)
    if not request.user.has_perm("registry.can_release_plot"):
        actions.pop("mark_as_free", None)
    return actions

@admin.action(description="Отметить выбранные участки свободными")
def mark_as_free(self, request, queryset):
    if not request.user.has_perm("registry.can_release_plot"):
        self.message_user(request, "Недостаточно прав...", messages.ERROR)
        return
    ...""")
    paragraph(document, "Команда python manage.py setup_demo_users создаёт демонстрационные "
                        "учётные записи: владельцы maria и petr (привязаны к карточкам владельцев "
                        "реестра) и сотрудник manager в группе «Реестр».")
    figure(document, "pr14/13_admin_user_list.png", "Пользователи в административной панели")
    figure(document, "pr14/14_admin_user_change.png", "Карточка пользователя: профиль и группы")
    figure(document, "pr14/15_admin_group_list.png", "Группа «Реестр» с назначенными разрешениями")
    figure(document, "pr14/16_manager_actions.png", "Действия доступны сотруднику с разрешением")

    heading(document, "10. Корректировка фильтрации списка аренды")
    paragraph(document, "После введения разграничения доступа фильтр и сортировка по арендатору "
                        "потеряли смысл: пользователь видит только свои записи. Поле «Арендатор» "
                        "и вариант сортировки по нему удалены из LeaseFilterForm и слоя запросов, "
                        "остальные фильтры (участок, статус, период) и сортировка работают.")

    heading(document, "11. Результаты проверки пользовательских сценариев")
    table(document, ["Сценарий", "Ожидаемый результат", "Факт"], [
        ["Регистрация нового пользователя", "учётная запись и карточка владельца созданы",
         "Выполнено"],
        ["Повторная регистрация на ту же почту", "ошибка формы, запись не создана", "Выполнено"],
        ["Вход с верным и неверным паролем", "успех / сообщение об ошибке", "Выполнено"],
        ["Переход после входа на запрошенную страницу", "возврат на next-адрес", "Выполнено"],
        ["Изменение профиля", "данные сохранены и синхронизированы с владельцем", "Выполнено"],
        ["Смена пароля", "новый пароль действует", "Выполнено"],
        ["Восстановление пароля", "письмо со ссылкой, установка нового пароля", "Выполнено"],
        ["Два аккаунта: списки аренды", "каждый видит только свои записи", "Выполнено"],
        ["Чужая аренда по прямому адресу", "404", "Выполнено"],
        ["Обычный пользователь на форме участка", "403", "Выполнено"],
        ["Сотрудник без разрешения can_release_plot", "действие скрыто", "Выполнено"],
    ], [6.4, 7.0, 2.6], caption="Таблица 3 – Проверенные сценарии")

    heading(document, "12. Проверка проекта и тестов")
    code(document, """> python manage.py check
System check identified no issues (0 silenced).

> python manage.py makemigrations --check --dry-run
No changes detected

> pytest -q
230 passed

> flake8 .
(замечаний нет)""")

    heading(document, "13. Контрольная точка Git")
    table(document, ["Коммит", "Содержание"], [
        ["PR14: пользователи, регистрация и разграничение доступа",
         "приложение accounts, модель User, регистрация и профиль, вход и выход, смена и "
         "восстановление пароля, файловый почтовый бэкенд, ограничение доступа к арендам, "
         "группа «Реестр» и разрешение can_release_plot, страницы ошибок"],
        ["Исправление: статика и страницы ошибок без DEBUG",
         "STATIC_URL получил ведущую косую черту, иначе при DEBUG=0 стили не загружались "
         "на вложенных страницах"],
    ], [6.6, 9.4], caption="Таблица 4 – Коммиты ПР14")

    heading(document, "14. Выводы")
    paragraph(document, "В проекте появилась полноценная подсистема пользователей: собственная "
                        "модель, регистрация, вход и выход, профиль, смена и восстановление "
                        "пароля с письмом. Разграничение доступа реализовано на уровне "
                        "представлений и выборок: аренда видна только её владельцу, изменение "
                        "реестра — только сотрудникам, а пользовательское разрешение управляет "
                        "опасным действием в административной панели.")

    appendix(document, "Приложение Б. Скриншоты работы приложения", [
        ("pr14/03_login_form.png", "Страница входа"),
        ("pr14/01_register_form.png", "Форма регистрации"),
        ("pr14/02_register_done.png", "Успешная регистрация"),
        ("pr14/04_nav_authorised.png", "Навигация авторизованного пользователя"),
        ("pr14/12_nav_anonymous.png", "Навигация неавторизованного пользователя"),
        ("pr14/06_profile_form.png", "Профиль: логин только для чтения"),
        ("pr14/07_profile_saved.png", "Профиль сохранён"),
        ("pr14/08_password_change.png", "Смена пароля"),
        ("pr14/09_password_reset.png", "Восстановление пароля"),
        ("pr14/05_leases_own.png", "Только свои аренды"),
        ("pr14/10_foreign_lease_404.png", "Чужая аренда: 404"),
        ("pr14/11_staff_only_403.png", "Изменение реестра: 403"),
        ("pr14/13_admin_user_list.png", "Пользователи в админке"),
        ("pr14/14_admin_user_change.png", "Карточка пользователя"),
        ("pr14/15_admin_group_list.png", "Группа «Реестр»"),
        ("pr14/16_manager_actions.png", "Действия сотрудника с разрешением"),
    ])

    save_report(document, "PR14_Глущенко.docx")


if __name__ == "__main__":
    build()
