from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

app_name = 'core'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path(
        'login/',
        auth_views.LoginView.as_view(
            authentication_form=LoginForm,
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('signup/', views.SignUpView.as_view(), name='signup'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),

    path('users/', views.UserListView.as_view(), name='user_list'),
    path('users/add/', views.UserCreateView.as_view(), name='user_add'),
    path('users/<str:pk>/edit/', views.UserUpdateView.as_view(), name='user_edit'),
    path('users/<str:pk>/delete/', views.UserDeleteView.as_view(), name='user_delete'),

    path('machines/', views.MachineListView.as_view(), name='machine_list'),
    path('machines/add/', views.MachineCreateView.as_view(), name='machine_add'),
    path('machines/<str:pk>/edit/', views.MachineUpdateView.as_view(), name='machine_edit'),
    path('machines/<str:pk>/delete/', views.MachineDeleteView.as_view(), name='machine_delete'),

    path('breakdowns/', views.BreakdownListView.as_view(), name='breakdown_list'),
    path('breakdowns/add/', views.BreakdownCreateView.as_view(), name='breakdown_add'),
    path('breakdowns/<str:pk>/edit/', views.BreakdownUpdateView.as_view(), name='breakdown_edit'),
    path('breakdowns/<str:pk>/delete/', views.BreakdownDeleteView.as_view(), name='breakdown_delete'),

    path('interventions/', views.InterventionListView.as_view(), name='intervention_list'),
    path('interventions/add/', views.InterventionCreateView.as_view(), name='intervention_add'),
    path('interventions/<str:pk>/', views.InterventionDetailView.as_view(), name='intervention_detail'),
    path('interventions/<str:pk>/edit/', views.InterventionUpdateView.as_view(), name='intervention_edit'),
    path('interventions/<str:pk>/update/', views.InterventionUpdateStatusView.as_view(), name='intervention_update'),
    path('interventions/<str:pk>/delete/', views.InterventionDeleteView.as_view(), name='intervention_delete'),
]