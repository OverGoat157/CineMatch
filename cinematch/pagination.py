from django.core.paginator import Paginator


def paginate(request, objects, per_page=5):
    """Невалидная страница → первая, выход за границы → последняя."""
    page = Paginator(objects, per_page).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return {"page_obj": page, "pagination_query": params.urlencode()}
