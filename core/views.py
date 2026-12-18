from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import ListView, TemplateView, FormView
from mongoengine.errors import DoesNotExist

from .forms import (
    BreakdownForm, InterventionForm, MachineForm, ReportBreakdownForm,
    SignUpForm, TechnicianInterventionForm, UserForm
)
from .models import Breakdown, Intervention, Machine, Profile
from .user_roles import get_user_role


class HomeView(TemplateView):
    template_name = 'common/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['users_count'] = User.objects.count()
        context['machines_count'] = Machine.objects.count()
        context['breakdowns_count'] = Breakdown.objects.count()
        context['interventions_count'] = Intervention.objects.count()
        return context


class DashboardView(LoginRequiredMixin, TemplateView):
    def get_template_names(self):
        role = get_user_role(self.request.user)
        if role is None:
            messages.error(self.request, 'Your account has no role. Please contact the administrator.')
            logout(self.request)
            return 'registration/login.html'
        return [f'{role}/dashboard.html']

    def get_context_data(self, **kwargs):
        context = {}
        role = get_user_role(self.request.user)
        if role == 'administrator':
            context = {
                'users_count': User.objects.exclude(is_superuser=True).count(),
                'machines_count': Machine.objects.count(),
                'breakdowns_count': Breakdown.objects.count(),
                'interventions_count': Intervention.objects.count(),
                'recent_breakdowns': list(Breakdown.objects[:5]),
            }
        elif role == 'production_manager':
            my_breakdowns = Breakdown.objects(reported_by_user_id=self.request.user.username)
            context = {
                'operational_count': Machine.objects(status='operational').count(),
                'broken_count': Machine.objects(status='broken').count(),
                'maintenance_count': Machine.objects(status='under_maintenance').count(),
                'my_breakdowns_count': my_breakdowns.count(),
                'recent_breakdowns': list(my_breakdowns[:5]),
            }
        elif role == 'maintenance_manager':
            context = {
                'reported_count': Breakdown.objects(status='reported').count(),
                'pending_count': Intervention.objects(status='pending').count(),
                'in_progress_count': Intervention.objects(status='in_progress').count(),
                'completed_count': Intervention.objects(status='completed').count(),
                'new_breakdowns': list(Breakdown.objects(status='reported')[:5]),
            }
        elif role == 'technician':
            my_interventions = list(Intervention.objects(technician_user_id=self.request.user.username))
            context = {
                'pending_count': len([i for i in my_interventions if i.status == 'pending']),
                'in_progress_count': len([i for i in my_interventions if i.status == 'in_progress']),
                'completed_count': len([i for i in my_interventions if i.status == 'completed']),
                'recent_interventions': my_interventions[:5],
            }
        return context


class SignUpView(FormView):
    template_name = 'registration/signup.html'
    form_class = SignUpForm
    success_url = reverse_lazy('core:login')

    def form_valid(self, form):
        form.save()
        messages.success(
            self.request,
            'Account created. You can log in now.',
        )
        return super().form_valid(form)


class ObjectMixin:
    """Mixin to get an object by ID with proper error handling."""

    def get_object(self):
        model_class = self.model
        try:
            return model_class.objects.get(id=self.kwargs['pk'])
        except DoesNotExist:
            raise Http404("Not found")


class ProfileObjectMixin:
    """Mixin to get Profile by user_id."""

    def get_profile(self, user_id):
        try:
            return Profile.objects.get(user_id=user_id)
        except DoesNotExist:
            raise Http404("Profile not found")


class RoleRequiredMixin:
    """Mixin to restrict access based on roles."""

    role = None

    def dispatch(self, request, *args, **kwargs):
        role = get_user_role(request.user)
        if role is None:
            messages.error(request, 'Your account has no role. Please contact the administrator.')
            logout(request)
            return redirect('core:login')
        if role not in self.allowed_roles:
            messages.error(request, 'You are not allowed to access this page.')
            return redirect('core:dashboard')
        return super().dispatch(request, *args, **kwargs)


class UserListView(RoleRequiredMixin, LoginRequiredMixin, ListView):
    template_name = 'administrator/user_list.html'
    context_object_name = 'users'
    model = User
    allowed_roles = ['administrator']

    def get_queryset(self):
        profiles = {profile.user_id: profile for profile in Profile.objects}
        users = list(User.objects.exclude(is_superuser=True).order_by('username'))
        for user in users:
            user.profile = profiles.get(user.username)
        return users


class UserCreateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = UserForm
    success_url = reverse_lazy('core:user_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        form.save()
        messages.success(self.request, 'User account created successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add a user'
        context['cancel_url'] = 'core:user_list'
        return context


class UserUpdateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = UserForm
    success_url = reverse_lazy('core:user_list')
    allowed_roles = ['administrator']

    def get_object(self):
        try:
            return User.objects.exclude(is_superuser=True).get(id=self.kwargs['pk'])
        except User.DoesNotExist:
            raise Http404("User not found")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = self.get_object()
        return kwargs

    def form_valid(self, form):
        form.save()
        messages.success(self.request, 'User account updated successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Edit user: {self.get_object().username}'
        context['cancel_url'] = 'core:user_list'
        return context


class UserDeleteView(RoleRequiredMixin, LoginRequiredMixin, TemplateView):
    template_name = 'common/confirm_delete.html'
    allowed_roles = ['administrator']

    def get_object(self):
        try:
            return User.objects.exclude(is_superuser=True).get(id=self.kwargs['pk'])
        except User.DoesNotExist:
            raise Http404("User not found")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        if user == self.request.user:
            messages.error(self.request, 'You cannot delete your own account.')
            return redirect('core:user_list')
        context['object_name'] = f'the user "{user.username}"'
        context['cancel_url'] = 'core:user_list'
        return context

    def post(self, request, *args, **kwargs):
        user = self.get_object()
        if user == request.user:
            messages.error(request, 'You cannot delete your own account.')
            return redirect('core:user_list')
        Profile.objects(user_id=user.username).delete()
        user.delete()
        messages.success(request, 'User account deleted.')
        return redirect('core:user_list')


class MachineListView(RoleRequiredMixin, LoginRequiredMixin, ListView):
    template_name = None
    context_object_name = 'machines'
    model = Machine
    allowed_roles = ['administrator', 'production_manager', 'maintenance_manager']

    def get_template_names(self):
        role = get_user_role(self.request.user)
        return [f'{role}/machine_list.html']

    def get_queryset(self):
        return Machine.objects.all()


class MachineCreateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = MachineForm
    success_url = reverse_lazy('core:machine_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        form.save()
        messages.success(self.request, 'Machine added successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add a machine'
        context['cancel_url'] = 'core:machine_list'
        return context


class MachineUpdateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = MachineForm
    success_url = reverse_lazy('core:machine_list')
    allowed_roles = ['administrator']

    def get_object(self):
        try:
            return Machine.objects.get(id=self.kwargs['pk'])
        except DoesNotExist:
            raise Http404("Machine not found")

    def get_initial(self):
        machine = self.get_object()
        return {
            'name': machine.name,
            'code': machine.code,
            'machine_type': machine.machine_type,
            'location': machine.location,
            'status': machine.status,
        }

    def form_valid(self, form):
        machine = self.get_object()
        machine.name = form.cleaned_data['name']
        machine.code = form.cleaned_data['code'].strip().upper()
        machine.machine_type = form.cleaned_data['machine_type']
        machine.location = form.cleaned_data['location']
        machine.status = form.cleaned_data['status']
        machine.save()
        messages.success(self.request, 'Machine updated successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        machine = self.get_object()
        context['title'] = f'Edit machine: {machine.name}'
        context['cancel_url'] = 'core:machine_list'
        return context


class MachineDeleteView(RoleRequiredMixin, LoginRequiredMixin, TemplateView):
    template_name = 'common/confirm_delete.html'
    allowed_roles = ['administrator']

    def get_object(self):
        try:
            return Machine.objects.get(id=self.kwargs['pk'])
        except DoesNotExist:
            raise Http404("Machine not found")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        machine = self.get_object()
        context['object_name'] = (
            f'the machine "{machine.name}" '
            '(its breakdowns and interventions will also be deleted)'
        )
        context['cancel_url'] = 'core:machine_list'
        return context

    def post(self, request, *args, **kwargs):
        machine = self.get_object()
        machine.delete()
        messages.success(request, 'Machine deleted.')
        return redirect('core:machine_list')


class BreakdownListView(RoleRequiredMixin, LoginRequiredMixin, ListView):
    template_name = None
    context_object_name = 'breakdowns'
    model = Breakdown
    allowed_roles = ['administrator', 'production_manager', 'maintenance_manager']

    def get_template_names(self):
        role = get_user_role(self.request.user)
        return [f'{role}/breakdown_list.html']

    def get_queryset(self):
        role = get_user_role(self.request.user)
        if role == 'production_manager':
            return Breakdown.objects(reported_by_user_id=self.request.user.username)
        return Breakdown.objects.all()


class BreakdownCreateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = None
    success_url = reverse_lazy('core:breakdown_list')
    allowed_roles = ['administrator', 'production_manager']

    def get_form_class(self):
        if get_user_role(self.request.user) == 'administrator':
            return BreakdownForm
        return ReportBreakdownForm

    def form_valid(self, form):
        breakdown = form.save(commit=False)
        breakdown.reported_by_user_id = self.request.user.username
        breakdown.save()
        machine = breakdown.machine
        if machine.status == 'operational':
            machine.status = 'broken'
            machine.save()
        messages.success(self.request, 'Breakdown reported successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Report a breakdown'
        context['cancel_url'] = 'core:breakdown_list'
        return context


class BreakdownUpdateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = None
    success_url = reverse_lazy('core:breakdown_list')
    allowed_roles = ['administrator', 'production_manager']

    def get_form_class(self):
        if get_user_role(self.request.user) == 'administrator':
            return BreakdownForm
        return ReportBreakdownForm

    def get_editable_breakdowns(self):
        if get_user_role(self.request.user) == 'administrator':
            return Breakdown.objects.all()
        return Breakdown.objects(reported_by_user_id=self.request.user.username)

    def get_object(self):
        return self.get_editable_breakdowns().get(id=self.kwargs['pk'])

    def get_initial(self):
        breakdown = self.get_object()
        return {
            'machine': breakdown.machine,
            'category': breakdown.category,
            'description': breakdown.description,
            'breakdown_date': breakdown.breakdown_date,
            'priority': breakdown.priority,
            'status': getattr(breakdown, 'status', None),
        }

    def form_valid(self, form):
        breakdown = self.get_object()
        breakdown.category = form.cleaned_data['category']
        breakdown.description = form.cleaned_data['description']
        breakdown.breakdown_date = form.cleaned_data['breakdown_date']
        breakdown.priority = form.cleaned_data['priority']
        if hasattr(breakdown, 'status') and 'status' in form.cleaned_data:
            breakdown.status = form.cleaned_data['status']
        breakdown.save()
        messages.success(self.request, 'Breakdown updated successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        breakdown = self.get_object()
        context['title'] = f'Edit breakdown #{breakdown.id}'
        context['cancel_url'] = 'core:breakdown_list'
        return context


class BreakdownDeleteView(RoleRequiredMixin, LoginRequiredMixin, TemplateView):
    template_name = 'common/confirm_delete.html'
    allowed_roles = ['administrator', 'production_manager']

    def get_editable_breakdowns(self):
        if get_user_role(self.request.user) == 'administrator':
            return Breakdown.objects.all()
        return Breakdown.objects(reported_by_user_id=self.request.user.username)

    def get_object(self):
        return self.get_editable_breakdowns().get(id=self.kwargs['pk'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        breakdown = self.get_object()
        context['object_name'] = f'breakdown #{breakdown.id} (its interventions will also be deleted)'
        context['cancel_url'] = 'core:breakdown_list'
        return context

    def post(self, request, *args, **kwargs):
        breakdown = self.get_object()
        breakdown.delete()
        messages.success(request, 'Breakdown deleted.')
        return redirect('core:breakdown_list')


class InterventionListView(RoleRequiredMixin, LoginRequiredMixin, ListView):
    template_name = None
    context_object_name = 'interventions'
    model = Intervention
    allowed_roles = ['administrator', 'maintenance_manager', 'technician']

    def get_template_names(self):
        role = get_user_role(self.request.user)
        return [f'{role}/intervention_list.html']

    def get_queryset(self):
        role = get_user_role(self.request.user)
        if role == 'technician':
            return Intervention.objects(technician_user_id=self.request.user.username)
        return Intervention.objects.all()


class InterventionCreateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = InterventionForm
    success_url = reverse_lazy('core:intervention_list')
    allowed_roles = ['administrator', 'maintenance_manager']

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        initial = {}
        if self.request.GET.get('breakdown'):
            initial['breakdown'] = self.request.GET['breakdown']
        form.initial = initial
        return form

    def form_valid(self, form):
        intervention = form.save()
        update_statuses_after_intervention(intervention)
        messages.success(self.request, 'Intervention created successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Create an intervention'
        context['cancel_url'] = 'core:intervention_list'
        return context


class InterventionUpdateView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = InterventionForm
    success_url = reverse_lazy('core:intervention_list')
    allowed_roles = ['administrator', 'maintenance_manager']

    def get_object(self):
        try:
            return Intervention.objects.get(id=self.kwargs['pk'])
        except DoesNotExist:
            raise Http404("Intervention not found")

    def get_initial(self):
        intervention = self.get_object()
        return {
            'breakdown': intervention.breakdown,
            'technician': intervention.technician_user_id,
            'intervention_date': intervention.intervention_date,
            'status': intervention.status,
            'description': intervention.description,
            'failure_mode': intervention.failure_mode,
            'replaceable_part': intervention.replaceable_part,
            'diagnosis': intervention.diagnosis,
            'repair_description': intervention.repair_description,
        }

    def form_valid(self, form):
        intervention = self.get_object()
        intervention.breakdown = form.cleaned_data['breakdown']
        intervention.technician_user_id = form.cleaned_data['technician']
        intervention.intervention_date = form.cleaned_data['intervention_date']
        intervention.status = form.cleaned_data['status']
        intervention.description = form.cleaned_data['description']
        intervention.failure_mode = form.cleaned_data['failure_mode']
        intervention.replaceable_part = form.cleaned_data['replaceable_part']
        intervention.diagnosis = form.cleaned_data['diagnosis']
        intervention.repair_description = form.cleaned_data['repair_description']
        intervention.save()
        update_statuses_after_intervention(intervention)
        messages.success(self.request, 'Intervention updated successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        intervention = self.get_object()
        context['title'] = f'Edit intervention #{intervention.id}'
        context['cancel_url'] = 'core:intervention_list'
        return context


class InterventionDeleteView(RoleRequiredMixin, LoginRequiredMixin, TemplateView):
    template_name = 'common/confirm_delete.html'
    allowed_roles = ['administrator', 'maintenance_manager']

    def get_object(self):
        try:
            return Intervention.objects.get(id=self.kwargs['pk'])
        except DoesNotExist:
            raise Http404("Intervention not found")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        intervention = self.get_object()
        context['object_name'] = f'intervention #{intervention.id}'
        context['cancel_url'] = 'core:intervention_list'
        return context

    def post(self, request, *args, **kwargs):
        intervention = self.get_object()
        intervention.delete()
        messages.success(request, 'Intervention deleted.')
        return redirect('core:intervention_list')


class InterventionDetailView(RoleRequiredMixin, LoginRequiredMixin, TemplateView):
    template_name = 'technician/intervention_detail.html'
    allowed_roles = ['administrator', 'technician']

    def get_object(self):
        try:
            queryset = Intervention.objects
            if get_user_role(self.request.user) == 'administrator':
                return queryset.get(id=self.kwargs['pk'])
            return queryset.get(
                id=self.kwargs['pk'],
                technician_user_id=self.request.user.username,
            )
        except DoesNotExist:
            raise Http404("Intervention not found")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['intervention'] = self.get_object()
        return context


class InterventionUpdateStatusView(RoleRequiredMixin, LoginRequiredMixin, FormView):
    template_name = 'common/form.html'
    form_class = TechnicianInterventionForm
    success_url = reverse_lazy('core:intervention_detail')
    allowed_roles = ['administrator', 'technician']

    def get_object(self):
        try:
            queryset = Intervention.objects
            if get_user_role(self.request.user) == 'administrator':
                return queryset.get(id=self.kwargs['pk'])
            return queryset.get(
                id=self.kwargs['pk'],
                technician_user_id=self.request.user.username,
            )
        except DoesNotExist:
            raise Http404("Intervention not found")

    def get_initial(self):
        intervention = self.get_object()
        return {
            'status': intervention.status,
            'description': intervention.description,
            'failure_mode': intervention.failure_mode,
            'replaceable_part': intervention.replaceable_part,
            'diagnosis': intervention.diagnosis,
            'repair_description': intervention.repair_description,
        }

    def form_valid(self, form):
        intervention = self.get_object()
        intervention.status = form.cleaned_data['status']
        intervention.description = form.cleaned_data['description']
        intervention.failure_mode = form.cleaned_data['failure_mode']
        intervention.replaceable_part = form.cleaned_data['replaceable_part']
        intervention.diagnosis = form.cleaned_data['diagnosis']
        intervention.repair_description = form.cleaned_data['repair_description']
        intervention.save()
        update_statuses_after_intervention(intervention)
        messages.success(self.request, 'Intervention updated successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        intervention = self.get_object()
        context['title'] = f'Update intervention #{intervention.id}'
        context['cancel_url'] = 'core:intervention_list'
        return context

    def get_success_url(self):
        return reverse(
            'core:intervention_detail',
            kwargs={'pk': self.kwargs['pk']},
        )


def update_statuses_after_intervention(intervention):
    breakdown = intervention.breakdown
    machine = breakdown.machine
    if intervention.status == 'completed':
        breakdown.status = 'resolved'
        machine.status = 'operational'
    else:
        breakdown.status = 'in_progress'
        machine.status = 'under_maintenance'
    breakdown.save()
    machine.save()