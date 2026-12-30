from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView, DeleteView, DetailView, FormView, ListView, TemplateView, UpdateView
)

from .forms import (
    BreakdownForm, InterventionForm, MachineForm, ReportBreakdownForm,
    SignUpForm, TechnicianInterventionForm, UserForm
)
from .models import Breakdown, Intervention, Machine
from .user_roles import get_user_role


class SignUpView(CreateView):
    model = User
    form_class = SignUpForm
    success_url = reverse_lazy('login')
    template_name = 'registration/signup.html'

    def form_valid(self, form):
        messages.success(self.request, 'Account created. You can log in now.')
        return super().form_valid(form)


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
            return ['registration/login.html']
        return [f'{role}/dashboard.html']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        role = get_user_role(self.request.user)
        if role == 'administrator':
            context.update({
                'users_count': User.objects.exclude(is_superuser=True).count(),
                'machines_count': Machine.objects.count(),
                'breakdowns_count': Breakdown.objects.count(),
                'interventions_count': Intervention.objects.count(),
                'recent_breakdowns': Breakdown.objects.select_related('machine', 'reported_by')[:5],
            })
        elif role == 'production_manager':
            my_breakdowns = Breakdown.objects.filter(reported_by=self.request.user).select_related('machine')
            context.update({
                'operational_count': Machine.objects.filter(status='operational').count(),
                'broken_count': Machine.objects.filter(status='broken').count(),
                'maintenance_count': Machine.objects.filter(status='under_maintenance').count(),
                'my_breakdowns_count': my_breakdowns.count(),
                'recent_breakdowns': my_breakdowns[:5],
            })
        elif role == 'maintenance_manager':
            context.update({
                'reported_count': Breakdown.objects.filter(status='reported').count(),
                'pending_count': Intervention.objects.filter(status='pending').count(),
                'in_progress_count': Intervention.objects.filter(status='in_progress').count(),
                'completed_count': Intervention.objects.filter(status='completed').count(),
                'new_breakdowns': Breakdown.objects.filter(status='reported').select_related('machine')[:5],
            })
        elif role == 'technician':
            my_interventions = Intervention.objects.filter(technician=self.request.user).select_related('breakdown__machine')
            context.update({
                'pending_count': my_interventions.filter(status='pending').count(),
                'in_progress_count': my_interventions.filter(status='in_progress').count(),
                'completed_count': my_interventions.filter(status='completed').count(),
                'recent_interventions': my_interventions[:5],
            })
        return context


class RoleRequiredMixin:
    """Mixin to restrict access based on roles."""

    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        role = get_user_role(request.user)
        if role is None:
            messages.error(request, 'Your account has no role. Please contact the administrator.')
            logout(request)
            return redirect('login')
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
        return User.objects.exclude(is_superuser=True).select_related('profile').order_by('username')


class UserCreateView(RoleRequiredMixin, LoginRequiredMixin, CreateView):
    model = User
    form_class = UserForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:user_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        messages.success(self.request, 'User account created successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add a user'
        context['cancel_url'] = 'core:user_list'
        return context


class UserUpdateView(RoleRequiredMixin, LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:user_list')
    allowed_roles = ['administrator']

    def get_queryset(self):
        return User.objects.exclude(is_superuser=True)

    def form_valid(self, form):
        messages.success(self.request, 'User account updated successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Edit user: {self.object.username}'
        context['cancel_url'] = 'core:user_list'
        return context


class UserDeleteView(RoleRequiredMixin, LoginRequiredMixin, DeleteView):
    model = User
    template_name = 'common/confirm_delete.html'
    success_url = reverse_lazy('core:user_list')
    allowed_roles = ['administrator']

    def get_queryset(self):
        return User.objects.exclude(is_superuser=True)

    def form_valid(self, form):
        messages.success(self.request, 'User account deleted.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = 'core:user_list'
        return context


class MachineListView(RoleRequiredMixin, LoginRequiredMixin, ListView):
    model = Machine
    context_object_name = 'machines'
    allowed_roles = ['administrator', 'production_manager', 'maintenance_manager']

    def get_template_names(self):
        role = get_user_role(self.request.user)
        return [f'{role}/machine_list.html']


class MachineCreateView(RoleRequiredMixin, LoginRequiredMixin, CreateView):
    model = Machine
    form_class = MachineForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:machine_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        messages.success(self.request, 'Machine added successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add a machine'
        context['cancel_url'] = 'core:machine_list'
        return context


class MachineUpdateView(RoleRequiredMixin, LoginRequiredMixin, UpdateView):
    model = Machine
    form_class = MachineForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:machine_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        messages.success(self.request, 'Machine updated successfully.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Edit {self.object.name}'
        context['cancel_url'] = 'core:machine_list'
        return context


class MachineDeleteView(RoleRequiredMixin, LoginRequiredMixin, DeleteView):
    model = Machine
    template_name = 'common/confirm_delete.html'
    success_url = reverse_lazy('core:machine_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        messages.success(self.request, 'Machine deleted.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = 'core:machine_list'
        return context


class BreakdownListView(RoleRequiredMixin, LoginRequiredMixin, ListView):
    model = Breakdown
    context_object_name = 'breakdowns'
    allowed_roles = ['administrator', 'production_manager', 'maintenance_manager']

    def get_template_names(self):
        role = get_user_role(self.request.user)
        return [f'{role}/breakdown_list.html']

    def get_queryset(self):
        role = get_user_role(self.request.user)
        qs = Breakdown.objects.select_related('machine', 'reported_by')
        if role == 'production_manager':
            return qs.filter(reported_by=self.request.user)
        return qs


class BreakdownCreateView(RoleRequiredMixin, LoginRequiredMixin, CreateView):
    model = Breakdown
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:breakdown_list')
    allowed_roles = ['administrator', 'production_manager']

    def get_form_class(self):
        role = get_user_role(self.request.user)
        if role == 'production_manager':
            return ReportBreakdownForm
        return BreakdownForm

    def form_valid(self, form):
        breakdown = form.save(commit=False)
        breakdown.reported_by = self.request.user
        breakdown.save()
        if breakdown.status != 'resolved':
            breakdown.machine.status = 'broken'
            breakdown.machine.save()
        messages.success(self.request, 'Breakdown reported successfully.')
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Report a breakdown'
        context['cancel_url'] = 'core:breakdown_list'
        return context


class BreakdownUpdateView(RoleRequiredMixin, LoginRequiredMixin, UpdateView):
    model = Breakdown
    form_class = BreakdownForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:breakdown_list')
    allowed_roles = ['administrator', 'maintenance_manager']

    def form_valid(self, form):
        messages.success(self.request, 'Breakdown updated.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Edit breakdown #{self.object.pk}'
        context['cancel_url'] = 'core:breakdown_list'
        return context


class BreakdownDeleteView(RoleRequiredMixin, LoginRequiredMixin, DeleteView):
    model = Breakdown
    template_name = 'common/confirm_delete.html'
    success_url = reverse_lazy('core:breakdown_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        messages.success(self.request, 'Breakdown deleted.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = 'core:breakdown_list'
        return context


class InterventionListView(RoleRequiredMixin, LoginRequiredMixin, ListView):
    model = Intervention
    context_object_name = 'interventions'
    allowed_roles = ['administrator', 'maintenance_manager', 'technician']

    def get_template_names(self):
        role = get_user_role(self.request.user)
        return [f'{role}/intervention_list.html']

    def get_queryset(self):
        role = get_user_role(self.request.user)
        qs = Intervention.objects.select_related('breakdown__machine', 'technician')
        if role == 'technician':
            return qs.filter(technician=self.request.user)
        return qs


class InterventionCreateView(RoleRequiredMixin, LoginRequiredMixin, CreateView):
    model = Intervention
    form_class = InterventionForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:intervention_list')
    allowed_roles = ['administrator', 'maintenance_manager']

    def form_valid(self, form):
        intervention = form.save()
        update_statuses_after_intervention(intervention)
        messages.success(self.request, 'Intervention scheduled.')
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Schedule an intervention'
        context['cancel_url'] = 'core:intervention_list'
        return context


class InterventionUpdateView(RoleRequiredMixin, LoginRequiredMixin, UpdateView):
    model = Intervention
    form_class = InterventionForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:intervention_list')
    allowed_roles = ['administrator', 'maintenance_manager']

    def form_valid(self, form):
        intervention = form.save()
        update_statuses_after_intervention(intervention)
        messages.success(self.request, 'Intervention updated.')
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Edit intervention #{self.object.pk}'
        context['cancel_url'] = 'core:intervention_list'
        return context


class InterventionDeleteView(RoleRequiredMixin, LoginRequiredMixin, DeleteView):
    model = Intervention
    template_name = 'common/confirm_delete.html'
    success_url = reverse_lazy('core:intervention_list')
    allowed_roles = ['administrator']

    def form_valid(self, form):
        messages.success(self.request, 'Intervention deleted.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = 'core:intervention_list'
        return context


class InterventionDetailView(RoleRequiredMixin, LoginRequiredMixin, DetailView):
    model = Intervention
    context_object_name = 'intervention'
    template_name = 'technician/intervention_detail.html'
    allowed_roles = ['administrator', 'maintenance_manager', 'technician']

    def get_queryset(self):
        qs = Intervention.objects.select_related('breakdown__machine', 'technician')
        if get_user_role(self.request.user) == 'technician':
            return qs.filter(technician=self.request.user)
        return qs


class InterventionUpdateStatusView(RoleRequiredMixin, LoginRequiredMixin, UpdateView):
    model = Intervention
    form_class = TechnicianInterventionForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('core:intervention_list')
    allowed_roles = ['technician']

    def get_queryset(self):
        return Intervention.objects.filter(technician=self.request.user)

    def form_valid(self, form):
        intervention = form.save()
        update_statuses_after_intervention(intervention)
        messages.success(self.request, 'Intervention updated.')
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Update intervention #{self.object.pk}'
        context['cancel_url'] = 'core:intervention_list'
        return context


def update_statuses_after_intervention(intervention):
    """Update the breakdown and machine status based on the intervention status."""
    breakdown = intervention.breakdown
    machine = breakdown.machine
    if intervention.status == 'in_progress':
        breakdown.status = 'in_progress'
        machine.status = 'under_maintenance'
    elif intervention.status == 'completed':
        breakdown.status = 'resolved'
        machine.status = 'operational'
    breakdown.save()
    machine.save()
