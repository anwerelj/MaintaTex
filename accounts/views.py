from django.contrib import messages
from django.contrib.auth.models import User
from django.urls import reverse_lazy
from django.views import generic

from core.forms import SignUpForm


class SignUpView(generic.CreateView):
    model = User
    form_class = SignUpForm
    success_url = reverse_lazy('login')
    template_name = 'registration/signup.html'

    def form_valid(self, form):
        messages.success(self.request, 'Account created. You can log in now.')
        return super().form_valid(form)
