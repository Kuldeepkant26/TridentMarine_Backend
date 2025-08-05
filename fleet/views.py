from django.shortcuts import render
from django.contrib.auth import login
from django.core.mail import EmailMessage
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from rest_framework import status, permissions, viewsets
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.views import APIView
from django.template.loader import render_to_string
from django.db.models import Prefetch
from rest_framework.parsers import MultiPartParser, FormParser
from .models import *
from .serializers import *
import cloudinary.uploader
def custom_response(status_code, message, data=None):
    return Response({
        "status": "Success" if status_code < 400 else "Error",
        "message": message,
        "data": data,
    }, status=status_code)
    

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):

        serializer = LoginSerializer(data=request.data)
       
        if serializer.is_valid():

            user = serializer.validated_data['user']

            login(request, user)

            refresh = RefreshToken.for_user(user)
            
            user_data = UserSerializer(user).data
            token_data = {
                "access_token": str(refresh.access_token),
                "refresh_token": str(refresh),
                "user": user_data
            }
            
            return custom_response(
                status_code=status.HTTP_200_OK,
                message="Login successful.",
                data=token_data
            )

        return custom_response(
            status_code=status.HTTP_400_BAD_REQUEST,
            message="Invalid credentials.",
            data=serializer.errors
        )
        
class IsAdminOrSuperAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['admin', 'superadmin']

class UserListView(APIView):
    permission_classes = [IsAdminOrSuperAdmin]


    def get(self, request):
        users = User.objects.all().order_by('first_name')
        serializer = UserSerializer(users, many=True)
        return custom_response(data=serializer.data, message="User list retrieved", status_code=status.HTTP_200_OK)

        
class UserView(APIView):

     

    def post(self, request):
        user = request.user
        data = request.data.copy()
        target_role = data.get("role", "user")
        email = data.get("email")
        password = data.get("password")

        if User.objects.filter(email=email).exists():
            return custom_response(400, "User already exists with this email.")

        # Role-based creation logic
        if user.role == "superadmin":
            if target_role not in ["admin", "user"]:
                return custom_response(400, "Superadmin can only create users or admins.")
        elif user.role == "admin":
            if target_role != "user":
                return custom_response(403, "Admin can only create users.")
        else:
            return custom_response(403, "You don't have permission to create users.")

        # Create user
        serializer = UserCreateSerializer(data=data)
        if serializer.is_valid():
            new_user = serializer.save()
            full_name=new_user.first_name + " " + new_user.last_name
            # Choose template
            if target_role == "admin":
                subject = "Your Admin Account Created"
                html_message = render_to_string(
                    "email/admin_created.html",
                    {"full_name": full_name, "email": email, "password": password}
                )
            else:
                subject = "Welcome to Boat Management"
                html_message = render_to_string(
                    "email/user_created.html",
                    {"full_name": full_name, "email": email, "password": password}
                )

            # Try to send email
            try:
                email_msg = EmailMessage(
                    subject,
                    html_message,
                    settings.DEFAULT_FROM_EMAIL,
                    [email]
                )
                email_msg.content_subtype = "html"
                email_msg.send(fail_silently=False)
                email_sent = True
            except Exception as e:
                print(f"Email failed to send to {email}: {e}")
                email_sent = False

            message = f"{target_role.capitalize()} created successfully."
            if not email_sent:
                message += " However, email could not be sent."

            return custom_response(
                201,
                message,
                data={
                    **UserCreateSerializer(new_user).data,
                    "email_sent": email_sent
                }
            )
        return custom_response(400, "Invalid data", data=serializer.errors)

   

@method_decorator(csrf_exempt, name='dispatch')
class UserUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_user(self, user_id):
        
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            return None

    def has_permission_to_modify(self, request_user, target_user):
        # Superadmin can do anything
        if request_user.role == 'superadmin':
            return True
        # Admins can modify users (not admins/superadmins)
        if request_user.role == 'admin':
            return target_user.role == 'user'
        # Users can only modify themselves
        return request_user.id == target_user.id

    def put(self, request, user_id):
        target_user = self.get_user(user_id)
        if not target_user:
            return custom_response(data=serializer.data,message="User not found", status_code=status.HTTP_404_NOT_FOUND)

        if not self.has_permission_to_modify(request.user, target_user):
            return custom_response(data=serializer.data, message="You don't have permission", status_code=status.HTTP_403_FORBIDDEN)

        serializer = UserCreateSerializer(target_user, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="User updated successfully")
        return custom_response(data=serializer.data, message="Validation failed",status_code=status.HTTP_400_BAD_REQUEST)
        # return custom_response(data=serializer.data, message="Boats retrieved successfully", status_code=status.HTTP_200_OK)

    def patch(self, request, user_id):
        print(request.data)
        target_user = self.get_user(user_id)
        if not target_user:
            return custom_response(data=serializer.data,    message="User not found", status_code=status.HTTP_404_NOT_FOUND)

        if not self.has_permission_to_modify(request.user, target_user):
            return custom_response(data=serializer.data, message="You don't have permission", status_code=status.HTTP_403_FORBIDDEN)

        serializer = UserCreateSerializer(target_user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="User partially updated")
        return custom_response(data=serializer.data, message="Validation failed",  status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, user_id):
        target_user = self.get_user(user_id)
        
        if not target_user:
            return custom_response(data={}, message="User not found", status_code=status.HTTP_404_NOT_FOUND)

        if request.user.role != 'superadmin':
            return custom_response(data={}, message="Only superadmin can delete users", status_code=status.HTTP_403_FORBIDDEN)

        target_user.delete()
        return custom_response(data={}, message="User deleted successfully", status_code=status.HTTP_204_NO_CONTENT)


class BoatListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        boats = Boat.objects.filter(owner=request.user) if request.user.role == 'user' else Boat.objects.all()
        serializer = BoatSerializer(boats, many=True)
        return custom_response(data=serializer.data, message="Boats retrieved successfully", status_code=status.HTTP_200_OK)

    def post(self, request):
        import logging
        logger = logging.getLogger(__name__)
        logger.debug(f"Received Authorization header: {request.headers.get('Authorization')}")
        logger.debug(f"Request user: {request.user}")
        serializer = BoatSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(owner=request.user)
            return custom_response(data=serializer.data, message="Boat created successfully", status_code=status.HTTP_201_CREATED)
        return custom_response(message="Failed to create boat", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)
    
    def put(self, request, pk):
        try:
            boat = Boat.objects.get(pk=pk, owner=request.user)
        except Boat.DoesNotExist:
            return custom_response(message="Boat not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid boat ID"})
        
        serializer = BoatSerializer(boat, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Boat updated successfully")
        return custom_response(message="Failed to update boat", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)
    
    def delete(self, request, pk):
        try:
            boat = Boat.objects.get(pk=pk, owner=request.user)
        except Boat.DoesNotExist:
            return custom_response(message="Boat not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid boat ID"})
        
        boat.delete()
        return custom_response(message="Boat deleted successfully", status_code=status.HTTP_204_NO_CONTENT)

class BoatDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk, request):
        try:
            boat = Boat.objects.get(pk=pk)
            self.check_object_permissions(request, boat)
            return boat
        except Boat.DoesNotExist:
            return None

    def get(self, request, pk):
        boat = self.get_object(pk, request)
        if not boat:
            return custom_response(message="Boat not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid boat ID"})
        serializer = BoatSerializer(boat)
        return custom_response(data=serializer.data, message="Boat retrieved successfully")

    def put(self, request, pk):
        boat = self.get_object(pk, request)
        if not boat:
            return custom_response(message="Boat not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid boat ID"})
        serializer = BoatSerializer(boat, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Boat updated successfully",status_code=status.HTTP_200_OK)
        return custom_response(message="Failed to update boat", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)

    def delete(self, request, pk):
        boat = self.get_object(pk, request)
        if not boat:
            return custom_response(message="Boat not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid boat ID"})
        boat.delete()
        return custom_response(message="Boat deleted successfully", status_code=status.HTTP_204_NO_CONTENT)

class ServiceLogListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        service_logs = ServiceLog.objects.filter(boat__owner=request.user) if request.user.profile.role == 'client' else ServiceLog.objects.all()
        serializer = ServiceLogSerializer(service_logs, many=True)
        return custom_response(data=serializer.data, message="Service logs retrieved successfully")

    def post(self, request):
        serializer = ServiceLogSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Service log created successfully", status_code=status.HTTP_201_CREATED)
        return custom_response(message="Failed to create service log", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)

class ServiceLogDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk):
        try:
            return ServiceLog.objects.get(pk=pk)
        except ServiceLog.DoesNotExist:
            return None

    def get(self, request, pk):
        service_log = self.get_object(pk)
        if not service_log:
            return custom_response(message="Service log not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid service log ID"})
        serializer = ServiceLogSerializer(service_log)
        return custom_response(data=serializer.data, message="Service log retrieved successfully")

    def put(self, request, pk):
        service_log = self.get_object(pk)
        if not service_log:
            return custom_response(message="Service log not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid service log ID"})
        serializer = ServiceLogSerializer(service_log, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Service log updated successfully")
        return custom_response(message="Failed to update service log", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)

    def delete(self, request, pk):
        service_log = self.get_object(pk)
        if not service_log:
            return custom_response(message="Service log not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid service log ID"})
        service_log.delete()
        return custom_response(message="Service log deleted successfully", status_code=status.HTTP_204_NO_CONTENT)

class RepairJobListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        repair_jobs = RepairJob.objects.filter(assigned_to=request.user) if request.user.profile.role == 'client' else RepairJob.objects.all()
        serializer = RepairJobSerializer(repair_jobs, many=True)
        return custom_response(data=serializer.data, message="Repair jobs retrieved successfully")

    def post(self, request):
        serializer = RepairJobSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Repair job created successfully", status_code=status.HTTP_201_CREATED)
        return custom_response(message="Failed to create repair job", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)

class RepairJobDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk):
        try:
            return RepairJob.objects.get(pk=pk)
        except RepairJob.DoesNotExist:
            return None

    def get(self, request, pk):
        repair_job = self.get_object(pk)
        if not repair_job:
            return custom_response(message="Repair job not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid repair job ID"})
        serializer = RepairJobSerializer(repair_job)
        return custom_response(data=serializer.data, message="Repair job retrieved successfully")

    def put(self, request, pk):
        repair_job = self.get_object(pk)
        if not repair_job:
            return custom_response(message="Repair job not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid repair job ID"})
        serializer = RepairJobSerializer(repair_job, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Repair job updated successfully")
        return custom_response(message="Failed to update repair job", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)

    def delete(self, request, pk):
        repair_job = self.get_object(pk)
        if not repair_job:
            return custom_response(message="Repair job not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid repair job ID"})
        repair_job.delete()
        return custom_response(message="Repair job deleted successfully", status_code=status.HTTP_204_NO_CONTENT)

class NotificationListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(user=request.user)
        serializer = NotificationSerializer(notifications, many=True)
        return custom_response(data=serializer.data, message="Notifications retrieved successfully")

    def post(self, request):
        serializer = NotificationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return custom_response(data=serializer.data, message="Notification created successfully", status_code=status.HTTP_201_CREATED)
        return custom_response(message="Failed to create notification", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)

class NotificationDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk):
        try:
            return Notification.objects.get(pk=pk, user=self.request.user)
        except Notification.DoesNotExist:
            return None

    def get(self, request, pk):
        notification = self.get_object(pk)
        if not notification:
            return custom_response(message="Notification not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid notification ID"})
        serializer = NotificationSerializer(notification)
        return custom_response(data=serializer.data, message="Notification retrieved successfully")

    def put(self, request, pk):
        notification = self.get_object(pk)
        if not notification:
            return custom_response(message="Notification not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid notification ID"})
        serializer = NotificationSerializer(notification, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Notification updated successfully")
        return custom_response(message="Failed to update notification", status_code=status.HTTP_400_BAD_REQUEST, errors=serializer.errors)

    def delete(self, request, pk):
        notification = self.get_object(pk)
        if not notification:
            return custom_response(message="Notification not found", status_code=status.HTTP_404_NOT_FOUND, errors={"pk": "Invalid notification ID"})
        notification.delete()
        return custom_response(message="Notification deleted successfully", status_code=status.HTTP_204_NO_CONTENT)

class CheckDueNotificationsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        upcoming_services = ServiceLog.objects.filter(next_service_date__lte=today)
        for service in upcoming_services:
            Notification.objects.create(
                user=service.boat.owner,
                message=f"Service due for {service.boat.name} on {service.next_service_date}"
            )
        notifications = Notification.objects.filter(user=request.user)
        serializer = NotificationSerializer(notifications, many=True)
        return custom_response(data=serializer.data, message="Notifications checked and retrieved successfully")
    

class MechanicalSystemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        systems = MechanicalSystem.objects.all()
        serializer = MechanicalSystemSerializer(systems, many=True)
        return custom_response(
            data=serializer.data,
            message="Mechanical systems retrieved successfully",
            status_code=status.HTTP_200_OK
        )

    def post(self, request):
        serializer = MechanicalSystemSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(
                data=serializer.data,
                message="Mechanical system created.",
                status_code=status.HTTP_201_CREATED
            )
        return custom_response(
            data=serializer.errors,
            message="Validation failed",
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    def put(self, request, pk):
        try:
            instance = MechanicalSystem.objects.get(pk=pk)
        except MechanicalSystem.DoesNotExist:
            return custom_response(message="Mechanical system not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = MechanicalSystemSerializer(instance, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Mechanical system updated.", status_code=status.HTTP_200_OK)
        return custom_response(errors=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)


    def patch(self, request, pk):
        try:
            instance = MechanicalSystem.objects.get(pk=pk)
        except MechanicalSystem.DoesNotExist:
            return custom_response(message="Mechanical system not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = MechanicalSystemSerializer(instance, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Mechanical system partially updated.", status_code=status.HTTP_200_OK)
        return custom_response(errors=serializer.errors, message="Partial update failed", status_code=status.HTTP_400_BAD_REQUEST)
    



    # def put(self, request, pk=None):
    #     if not pk:
    #         return custom_response(message="ID is required for update", status_code=status.HTTP_400_BAD_REQUEST)

    #     instance = get_object_or_404(MechanicalSystem, pk=pk)
    #     serializer = MechanicalSystemSerializer(instance, data=request.data)
    #     if serializer.is_valid():
    #         serializer.save()
    #         return custom_response(data=serializer.data, message="Mechanical system updated.")
    #     return custom_response(errors=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)



class MaintenanceRecordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, boatId):
        try:
            return MaintenanceRecord.objects.get(id=boatId)  # boatId is actually the primary key
        except MaintenanceRecord.DoesNotExist:
            return None

    def get(self, request, boatId=None):
        if boatId:
            record = self.get_object(boatId)
            if not record:
                return custom_response(message="Maintenance record not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = MaintenanceRecordSerializer(record)
            return custom_response(data=serializer.data, message="Maintenance record retrieved successfully")
        else:
            records = MaintenanceRecord.objects.all()
            serializer = MaintenanceRecordSerializer(records, many=True)
            return custom_response(data=serializer.data, message="Maintenance records retrieved successfully", status_code=status.HTTP_200_OK)

    def post(self, request):
        serializer = MaintenanceRecordSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Maintenance record created.", status_code=status.HTTP_201_CREATED)
        return custom_response(data=serializer.errors, message="Validation failed", status_code=status.HTTP_400_BAD_REQUEST)

    def put(self, request, boatId):
        record = self.get_object(boatId)
        if not record:
            return custom_response(message="Maintenance record not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = MaintenanceRecordSerializer(record, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Maintenance record updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, boatId):
        record = self.get_object(boatId)
        if not record:
            return custom_response(message="Maintenance record not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = MaintenanceRecordSerializer(record, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Maintenance record partially updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Partial update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, boatId):
        record = self.get_object(boatId)
        if not record:
            return custom_response(message="Maintenance record not found", status_code=status.HTTP_404_NOT_FOUND)
        record.delete()
        return custom_response(message="Maintenance record deleted.", status_code=status.HTTP_204_NO_CONTENT)


class CheckListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self,pk):
        try:
            return CheckList.objects.get(pk=pk)
        except CheckList.DoesNotExist:
            return None

    def get(self, request, pk=None):
        if pk:
            checklist = self.get_object(pk)
            if not checklist:
                return custom_response(message="Checklist not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = CheckListSerializer(checklist)
            return custom_response(data=serializer.data, message="Checklist retrieved successfully", status_code=status.HTTP_200_OK)
        else:
            checklists = CheckList.objects.all()
            serializer = CheckListSerializer(checklists, many=True)
            return custom_response(data=serializer.data, message="Checklists retrieved successfully", status_code=status.HTTP_200_OK)
    def post(self, request):
        serializer = CheckListSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Checklist created.", status_code=status.HTTP_201_CREATED)
        return custom_response(data=serializer.errors, message="Validation failed", status_code=status.HTTP_400_BAD_REQUEST)
    def put(self, request, pk):
        checklist = self.get_object(pk)
        if not checklist:
            return custom_response(message="Checklist not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = CheckListSerializer(checklist, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Checklist updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)
    def patch(self, request, pk):    
        checklist = self.get_object(pk)
        if not checklist:
            return custom_response(message="Checklist not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = CheckListSerializer(checklist, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Checklist partially updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Partial update failed", status_code=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        checklist = self.get_object(pk)
        if not checklist:
            return custom_response(message="Checklist not found", status_code=status.HTTP_404_NOT_FOUND)
        checklist.delete()
        return custom_response(message="Checklist deleted.", status_code=status.HTTP_200_OK)
    

class NoteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk):
        try:
            return Note.objects.get(pk=pk)
        except Note.DoesNotExist:
            return None
    def get(self, request, pk=None):
        if pk:
            note = self.get_object(pk)
            if not note:
                return custom_response(message="Note not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = NoteSerializer(note)
            return custom_response(data=serializer.data, message="Note retrieved successfully")
        else:
            notes = Note.objects.all()
            serializer = NoteSerializer(notes, many=True)
            return custom_response(data=serializer.data, message="Notes retrieved successfully", status_code=status.HTTP_200_OK)
    def post(self, request):
        serializer = NoteSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Note created.", status_code=status.HTTP_201_CREATED)
        return custom_response(data=serializer.errors, message="Validation failed", status_code=status.HTTP_400_BAD_REQUEST)
    
    def put(self, request, pk):
        note = self.get_object(pk)
        if not note:
            return custom_response(message="Note not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = NoteSerializer(note, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Note updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        note = self.get_object(pk)
        if not note:
            return custom_response(message="Note not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = NoteSerializer(note, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Note partially updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Partial update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        note = self.get_object(pk)
        if not note:
            return custom_response(message="Note not found", status_code=status.HTTP_404_NOT_FOUND)
        
        note.delete()
        return custom_response(message="Note deleted successfully.", status_code=status.HTTP_200_OK)

        

class ContactView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk):
        try:
            return Contact.objects.get(pk=pk)
        except Contact.DoesNotExist:
            return None
    
    def get(self, request, pk=None):
        if pk:
            contact = self.get_object(pk)
            if not contact:
                return custom_response(message="Contact not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = ContactSerializer(contact)
            return custom_response(data=serializer.data, message="Contact retrieved successfully")
        else:
            contacts = Contact.objects.all()
            serializer = ContactSerializer(contacts, many=True)
            return custom_response(data=serializer.data, message="Contacts retrieved successfully", status_code=status.HTTP_200_OK)
    
    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Contact created.", status_code=status.HTTP_201_CREATED)
        return custom_response(data=serializer.errors, message="Validation failed", status_code=status.HTTP_400_BAD_REQUEST)

    
    def put(self, request, pk):
        contact = self.get_object(pk)
        if not contact:
            return custom_response(message="Contact not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = ContactSerializer(contact, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Contact updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)
    
    def patch(self, request, pk):
        contact = self.get_object(pk)
        if not contact:
            return custom_response(message="Contact not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = ContactSerializer(contact, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Contact partially updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Partial update failed", status_code=status.HTTP_400_BAD_REQUEST)    

    def delete(self, request, pk):
        contact = self.get_object(pk)
        if not contact:
            return custom_response(message="Contact not found", status_code=status.HTTP_404_NOT_FOUND)
        contact.delete()
        return custom_response(message="Contact deleted.", status_code=status.HTTP_200_OK)
    
        

   

class BoatDocumentView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_object(self, pk):
        try:
            return BoatDocument.objects.get(pk=pk)
        except BoatDocument.DoesNotExist:
            return None

    def get(self, request, pk=None):
        if pk:
            document = self.get_object(pk)
            if not document:
                return custom_response(message="Document not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = BoatDocumentSerializer(document, context={'request': request})
            return custom_response(data=serializer.data, message="Document retrieved successfully", status_code=status.HTTP_200_OK)
        else:
            documents = BoatDocument.objects.all()
            serializer = BoatDocumentSerializer(documents, many=True, context={'request': request})
            return custom_response(data=serializer.data, message="Documents retrieved successfully", status_code=status.HTTP_200_OK)

    def post(self, request):
        file = request.FILES.get('file')
        title = request.data.get('title')
        boat = request.data.get('boat')

        if not file or not title or not boat:
            return custom_response(message="Missing required fields", status_code=status.HTTP_400_BAD_REQUEST)

        try:
            # Validate file manually
            BoatDocumentSerializer().validate_file(file)

            # Upload to Cloudinary
            upload_result = cloudinary.uploader.upload(
                file,
                folder="boat_documents",
                resource_type="auto"
            )

            boat_doc = BoatDocument.objects.create(
                title=title,
                file=upload_result["secure_url"],
                boat_id=boat
            )

            serializer = BoatDocumentSerializer(boat_doc, context={'request': request})
            return custom_response(data=serializer.data, message="Document uploaded successfully", status_code=status.HTTP_201_CREATED)

        except serializers.ValidationError as e:
            return custom_response(errors=e.detail, message="Invalid file", status_code=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return custom_response(message=str(e), status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, pk):
        document = self.get_object(pk)
        if not document:
            return custom_response(message="Document not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = BoatDocumentSerializer(document, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Document updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        document = self.get_object(pk)
        if not document:
            return custom_response(message="Document not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = BoatDocumentSerializer(document, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Document partially updated.", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Partial update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            doc = BoatDocument.objects.get(pk=pk)
            doc.delete()
            return custom_response(message="Document deleted successfully.", status_code=status.HTTP_200_OK)
        except BoatDocument.DoesNotExist:
            return custom_response(message="Document not found", status_code=status.HTTP_404_NOT_FOUND)


class BoatPhotoView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_object(self, pk):
        try:
            return BoatPhoto.objects.get(pk=pk)
        except BoatPhoto.DoesNotExist:
            return None

    def get(self, request, pk=None):
        if pk:
            photo = self.get_object(pk)
            if not photo:
                return custom_response(message="Boat photo not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = BoatPhotosSerializer(photo, context={'request': request})
            return custom_response(data=serializer.data, message="Boat photo retrieved", status_code=status.HTTP_200_OK)
        else:
            photos = BoatPhoto.objects.all()
            serializer = BoatPhotosSerializer(photos, many=True, context={'request': request})
            return custom_response(data=serializer.data, message="Boat photos list", status_code=status.HTTP_200_OK)

    def post(self, request):
        file = request.FILES.get('photos')
        content = request.data.get('content')
        boat_id = request.data.get('boat')

        if not file or not boat_id or not content:
            return custom_response(message="Missing required fields", status_code=status.HTTP_400_BAD_REQUEST)

        try:
            # Manual validation
            BoatPhotosSerializer().validate_photos(file)

            # Upload to Cloudinary
            upload_result = cloudinary.uploader.upload(
                file,
                folder="boat_photos",
                resource_type="image"
            )

            photo_instance = BoatPhoto.objects.create(
                boat_id=boat_id,
                photos=upload_result['secure_url'],
                content=content
            )

            serializer = BoatPhotosSerializer(photo_instance, context={'request': request})
            return custom_response(data=serializer.data, message="Boat photo uploaded", status_code=status.HTTP_201_CREATED)

        except serializers.ValidationError as e:
            return custom_response(errors=e.detail, message="Validation failed", status_code=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return custom_response(message=str(e), status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, pk):
        photo = self.get_object(pk)
        if not photo:
            return custom_response(message="Boat photo not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = BoatPhotosSerializer(photo, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Boat photo updated")
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        photo = self.get_object(pk)
        if not photo:
            return custom_response(message="Boat photo not found", status_code=status.HTTP_404_NOT_FOUND)
        photo.delete()
        return custom_response(message="Boat photo deleted successfully", status_code=status.HTTP_200_OK)

    
    
class BoatInventoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk):
        try:
            return BoatInventoryItem.objects.get(pk=pk)
        except BoatInventoryItem.DoesNotExist:
            return None

    def get(self, request, pk=None):
        if pk:
            item = self.get_object(pk)
            if not item:
                return custom_response(message="Boat inventory item not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = BoatInventorySerializer(item)
            return custom_response(data=serializer.data, message="Boat inventory item retrieved successfully", status_code=status.HTTP_200_OK)
        else:
            items = BoatInventoryItem.objects.all()
            serializer = BoatInventorySerializer(items, many=True)
            return custom_response(data=serializer.data, message="Boat inventory items retrieved successfully", status_code=status.HTTP_200_OK)

    def post(self, request):
        serializer = BoatInventorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Boat inventory item created successfully", status_code=status.HTTP_201_CREATED)
        return custom_response(data=serializer.errors, message="Validation failed", status_code=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        item = self.get_object(pk)
        if not item:
            return custom_response(message="Boat inventory item not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = BoatInventorySerializer(item, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Boat inventory item updated successfully", status_code=status.HTTP_200_OK)
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        item = self.get_object(pk)
        if not item:
            return custom_response(message="Boat inventory item not found", status_code=status.HTTP_404_NOT_FOUND)
        item.delete()
        return custom_response(message="Boat inventory item deleted successfully", status_code=status.HTTP_200_OK)

class AdminDashboardView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        report_type = request.query_params.get("report")

        if report_type == "users":
            users = User.objects.all()
            serializer = UserSerializer(users, many=True)
            return custom_response(data=serializer.data, message="All users listed.",status_code=status.HTTP_200_OK)

        
        elif report_type == "admins":
            admins = User.objects.filter(role='admin')
            serializer = UserSerializer(admins, many=True)
            return custom_response(data=serializer.data, message="All admins listed.",status_code=status.HTTP_200_OK)

        
        elif report_type == "stats":
            admin_count = User.objects.filter(role='admin').count()
            user_count = User.objects.filter(role='user').count()
            admins_with_boats = User.objects.filter(role='admin', boats__isnull=False).distinct().count()
            users_with_boats = User.objects.filter(role='user', boats__isnull=False).distinct().count()

            return custom_response(data={
                "admin_count": admin_count,
                "user_count": user_count,
                "admins_with_boats": admins_with_boats,
                "users_with_boats": users_with_boats,
            }, message="Admin/User stats.", status_code=status.HTTP_200_OK)

        # 4. How many boats are associated with each user
      
        elif report_type == "user_boats":
            users = User.objects.filter(role='user').prefetch_related(
                Prefetch('boats', queryset=Boat.objects.all())
            )
            data = []
            for user in users:
                boats = user.boats.all()
                boat_info_list = []
                for boat in boats:
                    photos = BoatPhoto.objects.filter(boat=boat)
                    documents = BoatDocument.objects.filter(boat=boat)
                    boat_info_list.append({
                        "boat": BoatSerializer(boat).data,
                        "photos": BoatPhotosSerializer(photos, many=True).data,
                        "documents": BoatDocumentSerializer(documents, many=True).data,
                    })

                data.append({
                    "user_id": user.id,
                    "user_email": user.email,
                    "boat_count": boats.count(),
                    "boats": boat_info_list
                })
            return custom_response(data=data, message="Boats (with media) per user.", status_code=status.HTTP_200_OK)

        # 5. How many users created by each admin
        elif report_type == "admin_users":
            stats = []
            admins = User.objects.filter(role='admin')
            for admin in admins:
                user_count = User.objects.filter(created_by=admin).count()
                stats.append({
                    "admin_id": admin.id,
                    "admin_email": admin.email,
                    "user_created_count": user_count,
                })
            return custom_response(data=stats, message="Users created by each admin.",status_code=status.HTTP_200_OK)
        
        elif report_type == "boats_summary":
            total_boats = Boat.objects.count()
            active_boats = Boat.objects.filter(status="active").count()
            inactive_boats = Boat.objects.filter(status="inactive").count()
            assigned_boats = Boat.objects.filter(owner__isnull=False).count()
            unassigned_boats = total_boats - assigned_boats

            return custom_response(data={
                "total_boats": total_boats,
                "active_boats": active_boats,
                "inactive_boats": inactive_boats,
                "assigned_boats": assigned_boats,
                "unassigned_boats": unassigned_boats,
            }, message="Boats summary", status_code=status.HTTP_200_OK)
        
        elif report_type == "recent_activity":
            recent_users = User.objects.order_by('-created_at')[:5]
            recent_boats = Boat.objects.order_by('-created_at')[:5]
            
            return custom_response(data={
                "recent_users": UserSerializer(recent_users, many=True).data,
                "recent_boats": BoatSerializer(recent_boats, many=True).data,
            }, message="Recent users and boats", status_code=status.HTTP_200_OK)
        

        elif report_type == "top_contributors":
            admins = User.objects.filter(role='admin')
            stats = []
            for admin in admins:
                users_created = User.objects.filter(created_by=admin).count()
                boats_created = Boat.objects.filter(created_by=admin).count()
                stats.append({
                    "admin_email": admin.email,
                    "users_created": users_created,
                    "boats_created": boats_created
                })
            top_admins = sorted(stats, key=lambda x: x["users_created"] + x["boats_created"], reverse=True)[:5]
            return custom_response(data=top_admins, message="Top admin contributors", status_code=status.HTTP_200_OK)
        

        elif report_type == "storage_usage":
            boats = Boat.objects.all()
            data = []
            for boat in boats:
                photos = BoatPhoto.objects.filter(boat=boat)
                docs = BoatDocument.objects.filter(boat=boat)
                total_photo_size = sum([photo.file.size for photo in photos if photo.file])
                total_doc_size = sum([doc.file.size for doc in docs if doc.file])
                data.append({
                    "boat_id": boat.id,
                    "boat_name": boat.name,
                    "photo_count": photos.count(),
                    "document_count": docs.count(),
                    "total_storage_kb": (total_photo_size + total_doc_size) // 1024
                })
            return custom_response(data=data, message="Storage usage per boat", status_code=status.HTTP_200_OK)
        else:
            return custom_response(status_code=400, message="Invalid report type. Use 'users', 'admins', 'stats', 'user_boats', or 'admin_users'.", data=None)
        

class CrewMemberView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        
        crew_members = CrewMember.objects.all()
        serializer = CrewMemberSerializer(crew_members, many=True)
        return custom_response(data=serializer.data, message="Crew members retrieved successfully", status_code=status.HTTP_200_OK)

    def post(self, request):
        serializer = CrewMemberSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Crew member created successfully", status_code=status.HTTP_201_CREATED)
        
        return custom_response(data=serializer.errors, message="Validation failed", status_code=status.HTTP_400_BAD_REQUEST)
    
    def put(self, request, pk):
        try:
            crew_member = CrewMember.objects.get(pk=pk)
        except CrewMember.DoesNotExist:
            return custom_response(message="Crew member not found", status_code=status.HTTP_404_NOT_FOUND)
        
        serializer = CrewMemberSerializer(crew_member, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Crew member updated successfully", status_code=status.HTTP_200_OK)
        
        return custom_response(data=serializer.errors, message="Update failed", status_code=status.HTTP_400_BAD_REQUEST)
        

    def patch(self, request, pk):
        try:
            crew_member = CrewMember.objects.get(pk=pk)
        except CrewMember.DoesNotExist:
            return custom_response(message="Crew member not found", status_code=status.HTTP_404_NOT_FOUND)
        
        serializer = CrewMemberSerializer(crew_member, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Crew member partially updated successfully", status_code=status.HTTP_200_OK)
        
        return custom_response(data=serializer.errors, message="Partial update failed", status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            crew_member = CrewMember.objects.get(pk=pk)
        except CrewMember.DoesNotExist:
            return custom_response(message="Crew member not found", status_code=status.HTTP_404_NOT_FOUND)
        
        crew_member.delete()
        return custom_response(message="Crew member deleted successfully", status_code=status.HTTP_200_OK)

class MonitoringMetricView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk):
        try:
            return MonitoringMetric.objects.get(pk=pk)
        except MonitoringMetric.DoesNotExist:
            return None

    def get(self, request, pk=None):
        if pk:
            metric = self.get_object(pk)
            if not metric:
                return custom_response(message="Monitoring metric not found", status_code=status.HTTP_404_NOT_FOUND)
            serializer = MonitoringMetricSerializer(metric)
            return custom_response(data=serializer.data, message="Monitoring metric retrieved", status_code=status.HTTP_200_OK)
        else:
            metrics = MonitoringMetric.objects.all().order_by('-recorded_at')
            serializer = MonitoringMetricSerializer(metrics, many=True)
            return custom_response(data=serializer.data, message="All monitoring metrics retrieved", status_code=status.HTTP_200_OK)

    def post(self, request):
        serializer = MonitoringMetricSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Monitoring metric recorded", status_code=status.HTTP_201_CREATED)
        return custom_response(message="Validation failed", data=serializer.errors, status_code=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        metric = self.get_object(pk)
        if not metric:
            return custom_response(message="Monitoring metric not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = MonitoringMetricSerializer(metric, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Monitoring metric updated", status_code=status.HTTP_200_OK)
        return custom_response(message="Validation failed", data=serializer.errors, status_code=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        metric = self.get_object(pk)
        if not metric:
            return custom_response(message="Monitoring metric not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = MonitoringMetricSerializer(metric, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return custom_response(data=serializer.data, message="Monitoring metric partially updated", status_code=status.HTTP_200_OK)
        return custom_response(message="Validation failed", data=serializer.errors, status_code=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        metric = self.get_object(pk)
        if not metric:
            return custom_response(message="Monitoring metric not found", status_code=status.HTTP_404_NOT_FOUND)
        metric.delete()
        return custom_response(message="Monitoring metric deleted", status_code=status.HTTP_200_OK)
