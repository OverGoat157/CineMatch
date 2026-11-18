"""Форма фильма: разрешённые поля, виджеты и проверка постера."""
from django import forms
from django.utils import timezone

from .models import Movie


class MovieForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ("title", "genre", "year", "rating", "duration", "poster")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Название фильма"}),
            "rating": forms.NumberInput(attrs={"step": "0.1"}),
        }
        help_texts = {"poster": "JPEG, PNG или WebP, не более 2 МБ."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_year(self):
        year = self.cleaned_data["year"]
        if year > timezone.localdate().year:
            raise forms.ValidationError("Год выпуска не может быть в будущем.")
        return year

    def clean_poster(self):
        poster = self.cleaned_data.get("poster")
        # Существующий файл при редактировании не проверяем повторно.
        if poster and hasattr(poster, "content_type"):
            if poster.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Размер постера превышает 2 МБ.")
            if poster.image.format not in {"JPEG", "PNG", "WEBP"}:
                raise forms.ValidationError("Разрешены JPEG, PNG и WebP.")
        return poster
