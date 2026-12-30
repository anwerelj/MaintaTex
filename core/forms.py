from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Breakdown, Intervention, Machine, Profile

UserModel = get_user_model()


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Email or username'
        self.fields['username'].widget.attrs['autocomplete'] = 'username'

    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        if username and password:
            if '@' in username:
                matching_users = UserModel.objects.filter(email__iexact=username)
                if matching_users.count() > 1:
                    raise forms.ValidationError(
                        self.error_messages['invalid_login'],
                        code='invalid_login',
                        params={'username': self.username_field.verbose_name},
                    )
                user = matching_users.first()
                username = user.get_username() if user else username
            self.user_cache = authenticate(
                self.request, username=username, password=password
            )
            if self.user_cache is None:
                raise forms.ValidationError(
                    self.error_messages['invalid_login'],
                    code='invalid_login',
                    params={'username': self.username_field.verbose_name},
                )
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label='First name')
    last_name = forms.CharField(max_length=150, label='Last name')
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=30, label='Phone number')
    role = forms.ChoiceField(choices=Profile.SIGNUP_ROLE_CHOICES)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if UserModel.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        if UserModel.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('This email is already used as a username.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                role=self.cleaned_data['role'],
                phone_number=self.cleaned_data['phone_number'],
            )
        return user


class UserForm(forms.ModelForm):
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    phone_number = forms.CharField(max_length=30, required=False, label='Phone number')
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        help_text='Enter a password for a new account.',
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Confirm password',
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['password'].help_text = 'Leave empty to keep the current password.'
            try:
                profile = self.instance.profile
                self.fields['role'].initial = profile.role
                self.fields['phone_number'].initial = profile.phone_number
            except Profile.DoesNotExist:
                pass
        else:
            self.fields['password'].required = True
            self.fields['password_confirm'].required = True
            self.fields['is_active'].initial = True

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        queryset = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        if password or password_confirm:
            if not password:
                self.add_error('password', 'Password cannot be empty.')
            elif password != password_confirm:
                self.add_error('password_confirm', 'The two passwords do not match.')
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email = self.cleaned_data['email']
        user.is_staff = False
        user.is_superuser = False

        password = self.cleaned_data.get('password')
        if password:
            user.set_password(password)

        if commit:
            user.save()
            user.groups.clear()
            user.user_permissions.clear()
            Profile.objects.update_or_create(
                user=user,
                defaults={
                    'role': self.cleaned_data['role'],
                    'phone_number': self.cleaned_data.get('phone_number', ''),
                },
            )
        return user


class MachineForm(forms.ModelForm):
    class Meta:
        model = Machine
        fields = ['name', 'code', 'machine_type', 'location', 'status']

    def clean_code(self):
        return self.cleaned_data['code'].strip().upper()


class BreakdownForm(forms.ModelForm):
    class Meta:
        model = Breakdown
        fields = ['machine', 'category', 'description', 'priority', 'status']


class ReportBreakdownForm(forms.ModelForm):
    class Meta:
        model = Breakdown
        fields = ['machine', 'category', 'description', 'priority']


class InterventionForm(forms.ModelForm):
    class Meta:
        model = Intervention
        fields = ['breakdown', 'technician', 'description', 'status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['technician'].queryset = User.objects.filter(
            profile__role='technician',
            is_active=True,
        ).order_by('username')


class TechnicianInterventionForm(forms.ModelForm):
    class Meta:
        model = Intervention
        fields = ['failure_mode', 'replaceable_part', 'diagnosis', 'repair_description', 'status']
