from datetime import datetime, date
from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from mongoengine.errors import DoesNotExist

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
                self.request, username=username, password=password)
            if self.user_cache is None:
                raise forms.ValidationError(
                    self.error_messages['invalid_login'],
                    code='invalid_login',
                    params={'username': self.username_field.verbose_name},
                )
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class SignUpForm(forms.Form):
    first_name = forms.CharField(max_length=150, label='First name')
    last_name = forms.CharField(max_length=150, label='Last name')
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=30, label='Phone number')
    role = forms.ChoiceField(choices=Profile.SIGNUP_ROLE_CHOICES)
    password = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    password_confirm = forms.CharField(
        label='Confirm password',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if UserModel.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        if UserModel.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('This email is already used as a username.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            self.add_error('password_confirm', 'The passwords do not match.')
        return cleaned_data

    def save(self):
        user = UserModel.objects.create_user(
            username=self.cleaned_data['email'],
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            password=self.cleaned_data['password'],
        )
        Profile(
            user_id=user.username,
            role=self.cleaned_data['role'],
            phone_number=self.cleaned_data['phone_number'],
        ).save()
        return user


class UserForm(forms.Form):
    """Create or update a Django auth user and its MongoDB role profile."""

    first_name = forms.CharField(max_length=150, label='First name')
    last_name = forms.CharField(max_length=150, label='Last name')
    email = forms.EmailField()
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
    is_active = forms.BooleanField(required=False, label='Account active')

    def __init__(self, *args, **kwargs):
        self.user_instance = kwargs.pop('instance', None)
        super().__init__(*args, **kwargs)

        if self.user_instance:
            self.fields['first_name'].initial = self.user_instance.first_name
            self.fields['last_name'].initial = self.user_instance.last_name
            self.fields['email'].initial = self.user_instance.email
            self.fields['password'].help_text = 'Leave empty to keep the current password.'
            self.fields['is_active'].initial = self.user_instance.is_active
            try:
                profile = Profile.objects.get(user_id=self.user_instance.username)
                self.fields['role'].initial = profile.role
                self.fields['phone_number'].initial = profile.phone_number
            except DoesNotExist:
                pass
        else:
            self.fields['password'].required = True
            self.fields['password_confirm'].required = True
            self.fields['is_active'].initial = True

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        queryset = User.objects.filter(email__iexact=email)
        if self.user_instance:
            queryset = queryset.exclude(pk=self.user_instance.pk)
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

    def save(self):
        user = self.user_instance or User()
        old_username = user.username
        new_username = self.cleaned_data['email']

        user.username = new_username
        user.email = new_username
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.is_active = self.cleaned_data['is_active']

        # Application users never receive Django staff or superuser access.
        user.is_staff = False
        user.is_superuser = False

        password = self.cleaned_data.get('password')
        if password:
            user.set_password(password)
        user.save()
        user.groups.clear()
        user.user_permissions.clear()

        if old_username and old_username != new_username:
            Profile.objects(user_id=old_username).delete()
        profile = Profile.objects(user_id=new_username).first()
        if profile:
            profile.role = self.cleaned_data['role']
            profile.phone_number = self.cleaned_data.get('phone_number', '')
            profile.save()
        else:
            Profile(
                user_id=new_username,
                role=self.cleaned_data['role'],
                phone_number=self.cleaned_data.get('phone_number', ''),
            ).save()
        return user


class MachineForm(forms.Form):
    name = forms.CharField(max_length=100)
    code = forms.CharField(max_length=30, label='Machine code')
    machine_type = forms.CharField(max_length=100, label='Machine type')
    location = forms.CharField(max_length=100)
    status = forms.ChoiceField(choices=Machine.STATUS_CHOICES)

    def clean_code(self):
        return self.cleaned_data['code'].strip().upper()

    def save(self):
        machine = Machine(
            name=self.cleaned_data['name'],
            code=self.cleaned_data['code'].strip().upper(),
            machine_type=self.cleaned_data['machine_type'],
            location=self.cleaned_data['location'],
            status=self.cleaned_data['status'],
        )
        machine.save()
        return machine


class ReportBreakdownForm(forms.Form):
    """Form used by the production manager (no status field)."""

    machine = forms.ChoiceField()
    category = forms.ChoiceField(choices=Breakdown.CATEGORY_CHOICES, initial='other')
    description = forms.CharField(widget=forms.Textarea(attrs={'rows': 4}))
    breakdown_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'), initial=date.today)
    priority = forms.ChoiceField(choices=Breakdown.PRIORITY_CHOICES, initial='medium')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['machine'].choices = [(str(m.id), f"{m.name} ({m.code})") for m in Machine.objects]
        self.fields['description'].widget.attrs['rows'] = 4

    def clean_breakdown_date(self):
        breakdown_date = self.cleaned_data['breakdown_date']
        if breakdown_date > date.today():
            raise forms.ValidationError('The breakdown date cannot be in the future.')
        return breakdown_date

    def clean_description(self):
        description = self.cleaned_data['description'].strip()
        if len(description) < 10:
            raise forms.ValidationError('Please describe the breakdown in at least 10 characters.')
        return description

    def save(self, commit=True):
        breakdown = Breakdown(
            machine=Machine.objects.get(id=self.cleaned_data['machine']),
            category=self.cleaned_data['category'],
            description=self.cleaned_data['description'].strip(),
            breakdown_date=datetime.combine(self.cleaned_data['breakdown_date'], datetime.min.time()),
            priority=self.cleaned_data['priority'],
        )
        if commit:
            breakdown.save()
        return breakdown


class BreakdownForm(ReportBreakdownForm):
    """Administrator form with status control."""

    status = forms.ChoiceField(choices=Breakdown.STATUS_CHOICES, initial='reported')

    def save(self, commit=True):
        breakdown = Breakdown(
            machine=Machine.objects.get(id=self.cleaned_data['machine']),
            category=self.cleaned_data['category'],
            description=self.cleaned_data['description'].strip(),
            breakdown_date=datetime.combine(self.cleaned_data['breakdown_date'], datetime.min.time()),
            priority=self.cleaned_data['priority'],
            status=self.cleaned_data['status'],
        )
        if commit:
            breakdown.save()
        return breakdown


class TechnicianInterventionForm(forms.Form):
    """Form used by technicians to record intervention work."""

    status = forms.ChoiceField(choices=Intervention.STATUS_CHOICES)
    description = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        label='Intervention description',
        required=False,
    )
    failure_mode = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        label='Failure mode',
        required=False,
    )
    replaceable_part = forms.CharField(
        max_length=150,
        required=False,
        label='Replaceable part',
    )
    diagnosis = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)
    repair_description = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].widget.attrs['rows'] = 3
        self.fields['failure_mode'].widget.attrs['rows'] = 3
        self.fields['diagnosis'].widget.attrs['rows'] = 3
        self.fields['repair_description'].widget.attrs['rows'] = 3

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('status') == 'completed':
            if not cleaned_data.get('diagnosis'):
                self.add_error('diagnosis', 'A diagnosis is required to complete the intervention.')
            if not cleaned_data.get('repair_description'):
                self.add_error('repair_description',
                               'A repair description is required to complete the intervention.')
        return cleaned_data

    def save(self, intervention, commit=True):
        intervention.status = self.cleaned_data['status']
        intervention.description = self.cleaned_data['description']
        intervention.failure_mode = self.cleaned_data['failure_mode']
        intervention.replaceable_part = self.cleaned_data['replaceable_part']
        intervention.diagnosis = self.cleaned_data['diagnosis']
        intervention.repair_description = self.cleaned_data['repair_description']
        if commit:
            intervention.save()
        return intervention


class InterventionForm(TechnicianInterventionForm):
    """Form used by the maintenance manager (all fields)."""

    breakdown = forms.ChoiceField()
    technician = forms.ChoiceField()
    intervention_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'), initial=date.today)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        open_breakdowns = Breakdown.objects(status__ne='resolved')
        self.fields['breakdown'].choices = [(str(b.id), f"#{b.id} · {b.get_category_display()} · {b.machine.name}") 
                                             for b in open_breakdowns]
        self.no_open_breakdowns = open_breakdowns.count() == 0
        
        technician_ids = [
            profile.user_id for profile in Profile.objects(role='technician')
        ]
        active_technicians = User.objects.filter(
            username__in=technician_ids,
            is_active=True,
        )
        self.fields['technician'].choices = [(u.username, u.get_full_name() or u.username) 
                                              for u in active_technicians]
        self.no_active_technicians = active_technicians.count() == 0
        self.fields['intervention_date'].widget.attrs['type'] = 'date'

    def save(self, commit=True):
        breakdown = Breakdown.objects.get(id=self.cleaned_data['breakdown'])
        technician_user = User.objects.get(username=self.cleaned_data['technician'])
        
        intervention = Intervention(
            breakdown=breakdown,
            technician_user_id=technician_user.username,
            intervention_date=datetime.combine(self.cleaned_data['intervention_date'], datetime.min.time()),
            status=self.cleaned_data['status'],
            description=self.cleaned_data['description'],
            failure_mode=self.cleaned_data['failure_mode'],
            replaceable_part=self.cleaned_data['replaceable_part'],
            diagnosis=self.cleaned_data['diagnosis'],
            repair_description=self.cleaned_data['repair_description'],
        )
        if commit:
            intervention.save()
        return intervention