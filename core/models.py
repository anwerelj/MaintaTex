from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Profile(models.Model):
    SIGNUP_ROLE_CHOICES = [
        ('production_manager', 'Production Manager'),
        ('maintenance_manager', 'Maintenance Manager'),
        ('technician', 'Maintenance Technician'),
    ]
    ROLE_CHOICES = [
        ('administrator', 'Administrator'),
        *SIGNUP_ROLE_CHOICES,
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    phone_number = models.CharField(max_length=30, blank=True, default='')

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class Machine(models.Model):
    STATUS_CHOICES = [
        ('operational', 'Operational'),
        ('broken', 'Broken'),
        ('under_maintenance', 'Under Maintenance'),
    ]

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30, unique=True)
    machine_type = models.CharField(max_length=100)
    location = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='operational')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def badge_class(self):
        colors = {'operational': 'success', 'broken': 'danger', 'under_maintenance': 'warning'}
        return colors[self.status]


class Breakdown(models.Model):
    CATEGORY_CHOICES = [
        ('electrical', 'Electrical outage'),
        ('mechanical', 'Mechanical problem'),
        ('other', 'Other'),
    ]
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]
    STATUS_CHOICES = [
        ('reported', 'Reported'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    ]

    machine = models.ForeignKey(Machine, on_delete=models.CASCADE, related_name='breakdowns')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    description = models.TextField()
    breakdown_date = models.DateTimeField(default=timezone.now)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='reported')
    reported_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reported_breakdowns',
    )

    class Meta:
        ordering = ['-breakdown_date', '-id']

    def __str__(self):
        return f"Breakdown #{self.id} - {self.machine.name}"

    @property
    def priority_badge(self):
        colors = {'low': 'success', 'medium': 'warning', 'high': 'danger'}
        return colors[self.priority]

    @property
    def badge_class(self):
        colors = {'reported': 'secondary', 'in_progress': 'warning', 'resolved': 'success'}
        return colors[self.status]


class Intervention(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    breakdown = models.ForeignKey(Breakdown, on_delete=models.CASCADE, related_name='interventions')
    technician = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='interventions',
    )
    description = models.TextField(blank=True, default='')
    failure_mode = models.CharField(max_length=255, blank=True, default='')
    replaceable_part = models.CharField(max_length=255, blank=True, default='')
    diagnosis = models.TextField(blank=True, default='')
    repair_description = models.TextField(blank=True, default='')
    intervention_date = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    class Meta:
        ordering = ['-intervention_date', '-id']

    def __str__(self):
        return f"Intervention #{self.id} - {self.breakdown}"

    @property
    def badge_class(self):
        colors = {'pending': 'secondary', 'in_progress': 'warning', 'completed': 'success'}
        return colors[self.status]
