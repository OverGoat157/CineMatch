"""CBV оценок: владелец назначается сервером, чужие записи недоступны."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.shortcuts import redirect
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from accounts.services import ensure_viewer
from cinematch.mixins import DataMixin
from cinematch.orm import rating_search
from .forms import RATING_SORTS, MyRatingFilterForm, RatingForm
from .models import Rating


class OwnerMixin(LoginRequiredMixin):
    model = Rating
    pk_url_kwarg = "rating_id"
    context_object_name = "rating"

    def get_queryset(self):
        return Rating.objects.with_related().filter(
            user__account=self.request.user)


class RatingListView(OwnerMixin, DataMixin, ListView):
    context_object_name = "ratings"
    title = "Мои оценки"
    ordering = ("-reviewed_on", "-id")

    def get_queryset(self):
        self.form = MyRatingFilterForm(self.request.GET)
        self.valid = self.form.is_valid()
        if not self.valid:
            return super().get_queryset().none()
        data = self.form.cleaned_data
        ratings = rating_search(data["q"], data["status"] or "all").filter(
            user__account=self.request.user)
        for field in ("movie",):
            if data[field]:
                ratings = ratings.filter(**{field: data[field]})
        if data["reviewed_on"]:
            ratings = ratings.for_date(data["reviewed_on"])
        return ratings.order_by(*RATING_SORTS[data["sort"] or "newest"])

    def get_context_data(self, **kwargs):
        return super().get_context_data(**kwargs, form=self.form)

    def render_to_response(self, context, **kwargs):
        return super().render_to_response(
            context, status=200 if self.valid else 400, **kwargs)


class RatingDetailView(OwnerMixin, DataMixin, DetailView):
    title = "Моя оценка"


class RatingFormMixin(OwnerMixin, DataMixin):
    form_class = RatingForm
    success_message = "Оценка сохранена."

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(),
                "viewer": ensure_viewer(self.request.user)}

    def form_valid(self, form):
        # Владелец уже назначен до валидации формы; POST user игнорируется.
        try:
            with transaction.atomic():
                response = super().form_valid(form)
        except IntegrityError:
            form.add_error(None, "У зрителя уже есть активная оценка фильма.")
            return self.form_invalid(form)
        messages.success(self.request, self.success_message)
        return response


class RatingCreateView(RatingFormMixin, CreateView):
    title = "Добавить оценку"
    success_message = "Оценка добавлена."


class RatingUpdateView(RatingFormMixin, UpdateView):
    title = "Изменить оценку"
    success_message = "Оценка изменена."

    def get_queryset(self):
        return super().get_queryset().active()


class RatingCancelView(OwnerMixin, DetailView, View):
    http_method_names = ["post", "options"]

    def post(self, request, *args, **kwargs):
        rating = self.get_object()
        if rating.status == Rating.Status.ACTIVE:
            rating.cancel()
            messages.success(request, "Оценка отменена. История сохранена.")
        return redirect(rating)
