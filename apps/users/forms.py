from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

User = get_user_model()


class CustomerLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Логин или email",
        widget=forms.TextInput(
            attrs={"autofocus": True, "placeholder": "Введите логин или email"}
        ),
    )
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs={"placeholder": "Введите пароль"}),
    )


class CustomerRegisterForm(UserCreationForm):
    email = forms.EmailField(
        label="Email",
        required=True,
        widget=forms.EmailInput(attrs={"placeholder": "example@mail.ru"}),
    )

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Имя пользователя"
        self.fields["username"].widget.attrs.update({"placeholder": "Ваш логин"})
        self.fields["password1"].label = "Пароль"
        self.fields["password1"].widget.attrs.update({"placeholder": "Придумайте пароль"})
        self.fields["password2"].label = "Подтверждение пароля"
        self.fields["password2"].widget.attrs.update({"placeholder": "Повторите пароль"})


class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")
        labels = {
            "first_name": "Имя",
            "last_name": "Фамилия",
            "email": "Email",
        }
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "Ваше имя"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Ваша фамилия"}),
            "email": forms.EmailInput(attrs={"placeholder": "example@mail.ru"}),
        }