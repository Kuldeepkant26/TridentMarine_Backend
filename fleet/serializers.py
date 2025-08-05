from rest_framework import serializers
from django.contrib.auth.models import User
from .models import *
from django.contrib.auth import authenticate

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        exclude = ('password',)
        
        
class UserCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'phonenumber', 'role', 'password']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        return user
    
    
class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        email = data.get("email")
        password = data.get("password")

        if email and password:
            user = authenticate(email=email, password=password)
            if not user:
                raise serializers.ValidationError("Invalid email or password")
            if not user.is_active:
                raise serializers.ValidationError("User account is disabled")
        else:
            raise serializers.ValidationError("Must include both email and password")

        data["user"] = user
        return data

class BoatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Boat
        fields = '__all__'
     

class ServiceLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceLog
        fields = '__all__'
class RepairJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepairJob
        fields = '__all__'

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__' 
        
class MechanicalSystemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MechanicalSystem
        fields = '__all__'
        
        
class MaintenanceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceRecord
        fields = '__all__'

    def validate(self, data):
        status = data.get('status')
        description = data.get('description')

        if status in ['PENDING', 'INCOMPLETE'] and not description:
            raise serializers.ValidationError({
                'description': "Reason is required when status is PENDING or INCOMPLETE."
            })

        return data

class CheckListSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckList
        fields = '__all__'  

class NoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = '__all__'

class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = '__all__'


class BoatDocumentSerializer(serializers.ModelSerializer):
    document_url = serializers.SerializerMethodField()

    class Meta:
        model = BoatDocument
        fields = '__all__'

    def get_document_url(self, obj):
        return obj.file  # Already a Cloudinary URL

    def validate_file(self, value):
        allowed_extensions = ('.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png')
        if not value.name.lower().endswith(allowed_extensions):
            raise serializers.ValidationError("File type not supported. Allowed: PDF, DOC, DOCX, JPG, JPEG, PNG.")

        max_size_mb = 10
        if value.size > max_size_mb * 1024 * 1024:
            raise serializers.ValidationError("File size must be under 10MB.")
        return value

class BoatPhotosSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = BoatPhoto
        fields = '__all__'

    def get_photo_url(self, obj):
        return obj.photos  # Cloudinary URL already stored

    def validate_photos(self, value):
        max_size_mb = 10
        if value.size > max_size_mb * 1024 * 1024:
            raise serializers.ValidationError(f"Image size should not exceed {max_size_mb}MB.")
        if not value.name.lower().endswith(('.jpg', '.jpeg', '.png')):
            raise serializers.ValidationError("Only JPG, JPEG, and PNG images are allowed.")
        return value

    def validate_content(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Note is required for uploaded photo.")
        return value
    
    
class BoatInventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BoatInventoryItem
        fields = '__all__'


class CrewMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = CrewMember
        fields = '__all__'


class MonitoringMetricSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonitoringMetric
        fields = '__all__'

    def validate(self, data):
        if not (0 <= data.get('fuel_level', 0) <= 100):
            raise serializers.ValidationError("Fuel level must be between 0 and 100.")
        if not (0 <= data.get('water_level', 0) <= 100):
            raise serializers.ValidationError("Water level must be between 0 and 100.")
        if data.get('engine_hours', 0) < 0:
            raise serializers.ValidationError("Engine hours must be non-negative.")
        return data