"""Report of the practical work 13 (class-based views and pagination)."""
from report_kit import (
    appendix, code, fill_title_page, figure, heading, new_report,
    paragraph, reset_figures, save_report, subheading, table,
)


def build():
    reset_figures("А")
    document = new_report()
    fill_title_page(document, 13, "Работа с классами представлений CBV")
    document.add_page_break()

    heading(document, "1. Тема и цель работы")
    paragraph(document, "Тема — работа с классами представлений Django (Class-Based Views, CBV).")
    paragraph(document, "Цель работы — изучить представления Django на основе классов, освоить "
                        "TemplateView, ListView, DetailView, CreateView и UpdateView, настроить "
                        "постраничный вывод и дополнительный контекст, переопределить методы "
                        "классовых представлений и выделить повторяющиеся операции в примесь "
                        "DataMixin, сохранив ранее реализованную функциональность проекта "
                        "«Садовый реестр».")

    heading(document, "2. Постановка задачи")
    table(document, ["Задача", "Как выполнена"], [
        ["Перевести страницы на представления-классы",
         "TemplateView для главной и статистики, ListView для списков, DetailView для карточек"],
        ["Настроить постраничный вывод",
         "paginate_by = 10, page_obj в шаблоне, {% querystring %} сохраняет фильтры"],
        ["Реализовать создание и редактирование",
         "CreateView и UpdateView с form_valid(), сообщениями и редиректом"],
        ["Добавить дополнительный контекст",
         "get_queryset() и get_context_data() в карточке участка и списках"],
        ["Выделить рутинные операции",
         "примеси DataMixin и FormPageMixin: заголовки, пагинация, фильтры, подписи кнопок"],
        ["Сохранить прежнюю функциональность",
         "все ранее написанные тесты и пользовательские сценарии проходят"],
    ], [6.2, 9.8], caption="Таблица 1 – Постановка задачи")

    heading(document, "3. Представления на основе классов")
    paragraph(document, "Все страницы проекта переведены на классы. Бизнес-правила остались в "
                        "моделях, формах и сервисах, поэтому переход на CBV не изменил поведение "
                        "приложения — это подтверждают ранее написанные тесты.")
    table(document, ["Страница", "Класс", "Настройки и переопределения"], [
        ["Главная", "TemplateView", "get_context_data() добавляет счётчики реестра"],
        ["Участки", "ListView", "filter_form_class, paginate_by = 10, get_queryset(), "
                                "get_context_data()"],
        ["Карточка участка", "DetailView", "выборка по slug, дополнительный контекст"],
        ["Владельцы, платежи", "ListView", "своя форма фильтра, пагинация, get_queryset()"],
        ["Аренда участков", "ListView", "фильтры и пагинация, ограничение своими записями"],
        ["Создание и редактирование", "CreateView, UpdateView", "form_valid() с сообщением и "
                                                                "редиректом, success_url"],
        ["Отмена аренды и платежа", "View", "http_method_names = [\"post\"], GET → 405"],
        ["Статистика", "TemplateView", "контекст из queries.statistics()"],
        ["Старый адрес участка", "RedirectView", "permanent = True, get_redirect_url()"],
    ], [3.6, 3.6, 8.8], caption="Таблица 2 – Классы представлений проекта")

    subheading(document, "3.1. Список участков на ListView")
    code(document, """class PlotListView(DataMixin, ListView):
    model = Plot
    template_name = "registry/plots.html"
    context_object_name = "plots"
    filter_form_class = PlotFilterForm
    page_title = "Садовые участки"
    page_intro = "Площадь, статус, владелец и финансовая дисциплина."

    def get_queryset(self):
        return queries.plot_queryset(
            status=self.filter_value("status", ""),
            query=self.filter_value("q", ""),
            ordering=self.filter_value("ordering", queries.DEFAULT_PLOT_ORDERING),
            area_min=self.filter_value("area_min"),
        )""")
    paragraph(document, "Атрибуты model, template_name и context_object_name задают данные и "
                        "шаблон, get_queryset() подключает фильтры и сортировку, paginate_by "
                        "включает пагинатор. Переопределять get() не потребовалось.")

    subheading(document, "3.2. Создание и редактирование")
    code(document, """class LeaseCreateView(OwnerScopeMixin, CreateView):
    model = Lease
    form_class = LeaseForm
    template_name = "registry/form_page.html"
    submit_label = "Оформить аренду"

    def form_valid(self, form):
        form.instance.owner = services.get_or_create_owner(self.request.user)
        with transaction.atomic():
            self.object = services.save_lease(form.save())
        messages.success(self.request, "...")
        return redirect(self.get_success_url())


class LeaseCancelView(OwnerScopeMixin, View):
    http_method_names = ["post"]        # GET -> 405 Method Not Allowed

    def post(self, request, *args, **kwargs):
        lease = get_object_or_404(self.scoped(Lease.objects.with_related()), pk=kwargs["pk"])
        ...""")

    heading(document, "4. Постраничный вывод")
    paragraph(document, "Пагинация настроена атрибутом paginate_by = 10 в DataMixin. В шаблоне "
                        "используются page_obj и page_obj.paginator, навигация строится "
                        "встроенным тегом {% querystring %}, который сохраняет текущие "
                        "GET-параметры. Поэтому фильтр и сортировка не теряются при переходе "
                        "между страницами.")
    code(document, """{% if page_obj.has_previous %}
  <a class="pager-link" href="{% querystring page=page_obj.previous_page_number %}">← Назад</a>
{% endif %}
{% for number in page_obj.paginator.page_range %}
  <a class="pager-link" href="{% querystring page=number %}">{{ number }}</a>
{% endfor %}""")
    paragraph(document, "Проверка: страница /registry/plots/?ordering=debt содержит ссылки вида "
                        "?ordering=debt&page=2 — сортировка сохраняется автоматически.")
    figure(document, "pr13/02_plots_pagination.png",
           "Список участков с сортировкой по задолженности и постраничной навигацией")
    figure(document, "pr13/03_plots_page2.png",
           "Вторая страница списка: параметр ordering=debt сохранён в адресе")

    heading(document, "5. Примесь DataMixin")
    paragraph(document, "В DataMixin вынесены рутинные операции всех страниц: заголовок и "
                        "подзаголовок (они же попадают в <title> вкладки), размер страницы, "
                        "проверка GET-формы фильтра и безопасная обработка некорректного номера "
                        "страницы.")
    code(document, """class DataMixin:
    page_title = ""
    page_intro = ""
    paginate_by = queries.PER_PAGE
    filter_form_class = None

    def dispatch(self, request, *args, **kwargs):
        self.filter_form = self._build_filter_form()      # один раз за запрос
        return super().dispatch(request, *args, **kwargs)

    def paginate_queryset(self, queryset, page_size):
        ...                                               # ?page=abc -> первая страница

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("page_title", self.page_title)
        context.setdefault("page_intro", self.page_intro)
        return context""")
    paragraph(document, "Рядом добавлен FormPageMixin: он задаёт подписи кнопок и ссылку отмены "
                        "для страниц создания и редактирования, поэтому шаблон формы один.")
    table(document, ["Адрес", "Заголовок вкладки (document.title)"], [
        ["/", "Сводка — Садовый реестр"],
        ["/registry/plots/", "Садовые участки — Садовый реестр"],
        ["/registry/plots/17/", "Участок № 17 — Садовый реестр"],
        ["/registry/leases/", "Аренда участков — Садовый реестр"],
        ["/registry/leases/5/", "Аренда участка № 22-В — Садовый реестр"],
        ["/registry/statistics/", "Статистика реестра — Садовый реестр"],
    ], [5.6, 10.4], caption="Таблица 3 – Заголовки страниц, сформированные DataMixin")

    heading(document, "6. Результаты проверки пользовательских сценариев")
    table(document, ["Сценарий", "Ожидаемый результат", "Факт"], [
        ["Открытие главной страницы", "TemplateView отдаёт сводку", "Выполнено"],
        ["Список участков, сортировка по долгу", "список отсортирован, есть пагинация", "Выполнено"],
        ["Переход на вторую страницу с фильтром", "фильтр и сортировка сохранены", "Выполнено"],
        ["Карточка участка", "DetailView отдаёт объект и связанные записи", "Выполнено"],
        ["Создание и редактирование участка", "CreateView/UpdateView сохраняют форму", "Выполнено"],
        ["Карточка своей аренды", "DetailView, данные владельца", "Выполнено"],
        ["Отмена аренды GET-запросом", "405 Method Not Allowed", "Выполнено"],
        ["Некорректный номер страницы", "показывается первая страница, а не 404", "Выполнено"],
    ], [6.0, 7.4, 2.6], caption="Таблица 4 – Проверенные сценарии")

    heading(document, "7. Проверка проекта и тестов")
    code(document, """> python manage.py check
System check identified no issues (0 silenced).

> python manage.py makemigrations --check --dry-run
No changes detected

> pytest -q
230 passed

> flake8 .
(замечаний нет)""")
    paragraph(document, "Ранее написанные тесты (модели, запросы, формы, административная панель, "
                        "права доступа) прошли без изменений: перевод представлений на классы не "
                        "нарушил поведение приложения.")

    heading(document, "8. Контрольная точка Git")
    table(document, ["Коммит", "Содержание"], [
        ["PR13: представления на основе классов и пагинация",
         "CBV для всех страниц, примесь DataMixin и FormPageMixin, пагинация с {% querystring %}, "
         "разделение слоя запросов, страницы ошибок 403 и 500"],
    ], [7.0, 9.0], caption="Таблица 5 – Коммит ПР13")

    heading(document, "9. Выводы")
    paragraph(document, "Представления на основе классов сделали код страниц компактнее: "
                        "шаблонные операции собраны в DataMixin и FormPageMixin, а различия "
                        "описаны атрибутами и точечными переопределениями get_queryset(), "
                        "get_context_data() и form_valid(). Пагинация с {% querystring %} "
                        "сохраняет фильтры, функциональность предыдущих работ не изменилась.")

    appendix(document, "Приложение А. Скриншоты работы приложения", [
        ("pr13/01_home.png", "Главная страница (TemplateView)"),
        ("pr13/04_plot_detail.png", "Карточка участка (DetailView)"),
        ("pr13/05_leases_own.png", "Список аренды (ListView с ограничением доступа)"),
        ("pr13/06_lease_detail.png", "Карточка аренды (DetailView)"),
        ("pr13/07_statistics.png", "Страница статистики (TemplateView)"),
    ])

    save_report(document, "PR13_Глущенко.docx")


if __name__ == "__main__":
    build()
