from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .services import ensure_viewer

User = get_user_model()


class SignupForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта", required=True)
    first_name = forms.CharField(label="Имя для отображения", max_length=100)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Этот логин уже занят.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Этот адрес уже используется.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        account = super().save(commit=False)
        if commit:
            account.save()
            ensure_viewer(account)
        return account


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(label="Имя для отображения", max_length=100)
    favorite_genre = forms.CharField(
        label="Любимый жанр", max_length=100, required=False
    )
    min_rating = forms.FloatField(
        label="Минимальный рейтинг", min_value=0, max_value=10
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        viewer = ensure_viewer(self.instance)
        self.initial.update(
            favorite_genre=viewer.favorite_genre, min_rating=viewer.min_rating
        )
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if (
            User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("Этот адрес уже используется.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        account = super().save(commit=commit)
        if commit:
            viewer = ensure_viewer(account)
            viewer.name = (account.get_full_name() or account.username)[:100]
            viewer.favorite_genre = self.cleaned_data["favorite_genre"]
            viewer.min_rating = self.cleaned_data["min_rating"]
            viewer.save()
        return account
