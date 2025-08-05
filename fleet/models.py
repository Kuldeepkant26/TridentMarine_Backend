from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.conf import settings

class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='created_%(class)s_set',
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='updated_%(class)s_set',
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )
 
    class Meta:
        abstract = True
        
        
class CustomUserManager(BaseUserManager):
    def create_user(self, email, first_name, last_name, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        # if extra_fields.get("role") != "superadmin":
        #     raise ValueError("Superadmin can only be created using createsuperuser.")
        
        email = self.normalize_email(email)
        user = self.model(email=email, first_name=first_name, last_name=last_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, first_name, last_name, password=None, **extra_fields):
        if User.objects.filter(role='superadmin').exists():
            raise ValueError("There can only be one superadmin.")

        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'superadmin')
        
        return self.create_user(email, first_name, last_name, password, **extra_fields)

    def create_admin(self, email, first_name, last_name, password=None, **extra_fields):
        extra_fields.setdefault('role', 'admin')
        return self.create_user(email, first_name, last_name, password, **extra_fields)
 
 
class User(BaseModel, AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ("user", "User"),
        ("admin", "Admin"),
        ("superadmin", "Superadmin"),
    ]
 
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    phonenumber = models.CharField(max_length=20, null=True, blank=True)
 
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="user"
    )
    
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    
    objects = CustomUserManager()
 
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
 
    def __str__(self):
        return self.email
 
 
class Lead(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    email = models.EmailField(unique=True)
    service = models.CharField(max_length=100, null=True, blank=True)
    location = models.CharField(max_length=100, null=True, blank=True)
    project_urgency = models.CharField(max_length=100, null=True, blank=True)
    details = models.TextField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
 
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.email}"


class Boat(models.Model):
    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
        ('Under Maintenance', 'Under Maintenance'),
    )
    name = models.CharField(max_length=100)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='boats')
    registration_number = models.CharField(max_length=50, unique=True, null=True, blank=True)
    type = models.CharField(max_length=100, default='Unknown')
    length = models.CharField(max_length=20, default='0 ft')
    year = models.IntegerField(default=2000)
    location = models.CharField(max_length=100, default='Unknown')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class ServiceLog(models.Model):
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name='service_logs')
    service_date = models.DateField()
    description = models.TextField()
    next_service_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.boat.name} - {self.service_date}"


class RepairJob(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
    )
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name='repair_jobs')
    title = models.CharField(max_length=200)
    description = models.TextField()
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assigned_jobs')
    deadline = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.message
    
    
class MechanicalSystem(BaseModel):
    TYPE_CHOICES = (
        ('ENGINE', 'Engine'),
        ('GENERATOR', 'Generator'),
        ('THRUSTER', 'Thruster'),
        ('PUMP', 'Pump'),
        ('COMPRESSOR', 'Compressor'),
        ('HYDRAULIC', 'Hydraulic'),
        ('OTHER', 'Other'),
    )

    STATUS_CHOICES = (
        ('WORKING', 'Working'),
        ('NEEDS_SERVICE', 'Needs Service'),
        ('OUT_OF_ORDER', 'Out of Order'),
    )
    
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name='mechanical_system')
    system_name = models.CharField(max_length=200)
    mechanical_type = models.CharField(max_length=50, choices=TYPE_CHOICES)
    manufacturer = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    serial_number = models.CharField(max_length=100)
    install_date = models.DateField()
    last_service = models.DateField()
    next_service = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    location = models.CharField(max_length=200)

    def __str__(self):
        return f"{self.system_name} ({self.mechanical_type})"
    
    
class MaintenanceRecord(BaseModel):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
    )

    PRIORITY_CHOICES = (
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
    )
    
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name='maintenance_record')
    maintenance_type = models.CharField(max_length=200)
    description = models.TextField()
    date = models.DateField()
    cost = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES)
    technician = models.CharField(max_length=100)
    next_due_date = models.DateField()

    def __str__(self):
        return f"{self.maintenance_type} - {self.date} - {self.status}"
    

class CheckList(BaseModel):
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name='checklists')
    title = models.CharField(max_length=255)
    is_complete = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.title} - {'Done' if self.is_complete else 'Pending'}"
    
    
class Note(BaseModel):
    boat = models.ForeignKey('Boat', on_delete=models.CASCADE, related_name='notes')
    content = models.TextField()
 
    def __str__(self):
        return f"Note for {self.boat.name[:30]}..."
 
 
class Contact(BaseModel):
    boat = models.ForeignKey('Boat', on_delete=models.CASCADE, related_name='contacts')
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    role = models.CharField(max_length=100, blank=True, null=True)  # e.g. Mechanic, Emergency, etc.
    notes = models.TextField(blank=True, null=True)
 
    def __str__(self):
        return f"{self.name} ({self.role or 'Contact'}) for {self.boat.name}"
 
 
class BoatDocument(BaseModel):
    boat = models.ForeignKey('Boat', on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=255)
    file = models.URLField()
   
    def __str__(self):
        return f"{self.title} for {self.boat.name}"

class BoatPhoto(BaseModel):
    boat = models.ForeignKey('Boat', on_delete=models.CASCADE, related_name='photos')
    photos = models.URLField()  
    content = models.TextField()

    def __str__(self):
        return f"Photo for {self.boat.name}"


    def __str__(self):
        return f"Photo for {self.boat.name}"


class BoatInventoryItem(BaseModel):
    CATEGORY_CHOICES = (
        ('SAFETY', 'Safety'),
        ('MAINTENANCE', 'Maintenance'),
        ('NAVIGATION', 'Navigation'),
        ('CLEANING', 'Cleaning'),
        ('FOOD', 'Food'),
        ('MEDICAL', 'Medical'),
        ('OTHER', 'Other'),
    )
 
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name='maintenance_records')
    item_name = models.CharField(max_length=255)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    current_quantity = models.IntegerField()
    minimum_quantity = models.IntegerField()
    location = models.CharField(max_length=255, blank=True, null=True)
    supplier = models.CharField(max_length=255, blank=True, null=True)
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
 
    def __str__(self):
        return f"{self.item_name} ({self.boat.name})"
 
 
class CrewMember(BaseModel):
    ROLE_CHOICES = (
        ('Captain', 'Captain'),
        ('Engineer', 'Engineer'),
        ('Deckhand', 'Deckhand'),
        ('Cook', 'Cook'),
        ('Steward', 'Steward'),
        ('First Mate', 'First Mate'),
        ('Other', 'Other'),
    )

    STATUS_CHOICES = (
        ('ON_DUTY', 'On Duty'),
        ('OFF_DUTY', 'Off Duty'),
        ('LEAVE', 'On Leave'),
        ('RESIGNED', 'Resigned'),
    )

    boat = models.ForeignKey(Boat, on_delete=models.SET_NULL, null=True, blank=True, related_name='crew_members')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    nationality = models.CharField(max_length=100, null=True, blank=True)
    role = models.CharField(max_length=50, choices=ROLE_CHOICES)
    date_of_birth = models.DateField(null=True, blank=True)
    license_number = models.CharField(max_length=100, blank=True, null=True)
    date_joined = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ON_DUTY')
    profile_photo = models.ImageField(upload_to='crew_profiles/', null=True, blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.role})"


class MonitoringMetric(BaseModel):
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name='monitoring_metrics')
    engine_hours = models.FloatField(help_text="Total running hours of the engine")
    fuel_level = models.FloatField(help_text="Fuel level in % or liters")
    water_level = models.FloatField(help_text="Water level in % or liters")
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Metrics for {self.boat.name} @ {self.recorded_at.strftime('%Y-%m-%d %H:%M')}"