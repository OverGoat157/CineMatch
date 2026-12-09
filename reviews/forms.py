"""Form для GET-фильтров и ModelForm для создания/изменения оценки."""
from django import forms
from django.utils import timezone

from catalog.models import Movie, Viewer
from .models import Rating

RATING_SORTS = {
    "newest": ("-reviewed_on", "-id"),
    "score": ("-score", "-id"),
    "movie": ("movie__title", "-id"),
    "viewer": ("user__name", "-id"),
}


class RatingFilterForm(forms.Form):
    q = forms.CharField(label="Фильм или зритель",
                        required=False, max_length=200)
    status = forms.ChoiceField(
        label="Статус", required=False,
        choices=[("all", "Все оценки"), *Rating.Status.choices],
    )
    movie = forms.ModelChoiceField(
        label="Фильм", queryset=Movie.objects.all(), required=False,
        empty_label="Все фильмы",
    )
    user = forms.ModelChoiceField(
        label="Зритель", queryset=Viewer.objects.all(), required=False,
        empty_label="Все зрители",
    )
    reviewed_on = forms.DateField(
        label="Дата просмотра", required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    sort = forms.ChoiceField(
        label="Сортировка", required=False,
        choices=[("newest", "Сначала новые"), ("score", "По оценке"),
                 ("movie", "По фильму"), ("viewer", "По зрителю")],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class MyRatingFilterForm(RatingFilterForm):
    user = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["q"].label = "Название фильма"
        self.fields["sort"].choices = [
            choice for choice in self.fields["sort"].choices
            if choice[0] != "viewer"
        ]


class RatingForm(forms.ModelForm):
    class Meta:
        model = Rating
        # Статус меняется отдельным POST-действием, а не вводом пользователя.
        fields = ("movie", "user", "score", "reviewed_on")
        widgets = {
            "reviewed_on": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d",
            ),
            "score": forms.NumberInput(attrs={"min": 1, "max": 10}),
        }

    def __init__(self, *args, viewer=None, **kwargs):
        super().__init__(*args, **kwargs)
        if viewer is not None:
            self.instance.user = viewer
            self.fields.pop("user")
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_reviewed_on(self):
        date = self.cleaned_data["reviewed_on"]
        if date > timezone.localdate():
            raise forms.ValidationError(
                "Дата просмотра не может быть в будущем.")
        return date

    def clean(self):
        data = super().clean()
        movie = data.get("movie")
        user = data.get("user") or (
            self.instance.user if self.instance.user_id else None
        )
        if movie and user:
            duplicates = Rating.objects.active().filter(movie=movie, user=user)
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise forms.ValidationError(
                    "У зрителя уже есть активная оценка этого фильма. "
                    "Измените или отмените существующую оценку.",
                )
        return data
