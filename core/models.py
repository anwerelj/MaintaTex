from datetime import datetime

from django.contrib.auth.models import User
from mongoengine import Document, StringField, DateTimeField, ReferenceField, CASCADE


class Profile(Document):
    """Profile document - linked to Django User via username."""
    meta = {'collection': 'profiles'}

    SIGNUP_ROLE_CHOICES = [
        ('production_manager', 'Production Manager'),
        ('maintenance_manager', 'Maintenance Manager'),
        ('technician', 'Maintenance Technician'),
    ]
    ROLE_CHOICES = [
        ('administrator', 'Administrator'),
        *SIGNUP_ROLE_CHOICES,
    ]

    user_id = StringField(required=True, unique_with='role')  # Stores Django User username
    role = StringField(max_length=30, choices=ROLE_CHOICES)
    phone_number = StringField(max_length=30, default='')

    def __str__(self):
        return f"{self.user_id} ({self.get_role_display()})"


class Machine(Document):
    """Machine document for MongoDB."""
    meta = {'collection': 'machines', 'ordering': ['name']}

    STATUS_CHOICES = [
        ('operational', 'Operational'),
        ('broken', 'Broken'),
        ('under_maintenance', 'Under Maintenance'),
    ]

    name = StringField(required=True)
    code = StringField(db_field='code', required=True, unique=True)
    machine_type = StringField(db_field='machine_type', required=True)
    location = StringField(required=True)
    status = StringField(choices=STATUS_CHOICES, default='operational')

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def badge_class(self):
        """Bootstrap color used to display the status."""
        colors = {'operational': 'success', 'broken': 'danger', 'under_maintenance': 'warning'}
        return colors[self.status]


class Breakdown(Document):
    """Breakdown document for MongoDB."""
    meta = {'collection': 'breakdowns', 'ordering': ['-breakdown_date', '-id']}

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

    machine = ReferenceField(Machine, required=True, reverse_delete_rule=CASCADE)
    category = StringField(db_field='category', max_length=20, choices=CATEGORY_CHOICES, default='other')
    description = StringField(required=True)
    breakdown_date = DateTimeField(default=datetime.utcnow)
    priority = StringField(db_field='priority', max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = StringField(db_field='status', max_length=20, choices=STATUS_CHOICES, default='reported')
    reported_by_user_id = StringField()  # Stores Django User username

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


class Intervention(Document):
    """Intervention document for MongoDB."""
    meta = {'collection': 'interventions', 'ordering': ['-intervention_date', '-id']}

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    breakdown = ReferenceField(Breakdown, required=True, reverse_delete_rule=CASCADE)
    technician_user_id = StringField()  # Stores Django User username
    description = StringField()
    failure_mode = StringField()
    replaceable_part = StringField()
    diagnosis = StringField()
    repair_description = StringField()
    intervention_date = DateTimeField(default=datetime.utcnow)
    status = StringField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f"Intervention #{self.id} - {self.breakdown}"

    @property
    def badge_class(self):
        colors = {'pending': 'secondary', 'in_progress': 'warning', 'completed': 'success'}
        return colors[self.status]