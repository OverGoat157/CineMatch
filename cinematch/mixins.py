"""Общий контекст и совместимая с ПР9 пагинация CBV."""
from django.core.paginator import Paginator
from django.views.generic.base import ContextMixin


class DataMixin(ContextMixin):
    title = "CineMatch"
    paginate_by = 5
    allow_empty = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        context.update(title=self.title, pagination_query=params.urlencode())
        return context

    def paginate_queryset(self, queryset, page_size):
        paginator = Paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get("page"))
        return paginator, page, page.object_list, page.has_other_pages()
