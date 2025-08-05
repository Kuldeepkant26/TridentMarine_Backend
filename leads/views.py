from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from fleet.models import Lead
from .serializers import LeadSerializer

def custom_response(status_code, message, data=None):
    return Response({
        "status": "Success" if status_code < 400 else "Error",
        "message": message,
        "data": data,
    }, status=status_code)
    
class LeadView(APIView):
    permission_classes = [AllowAny] 
    
    def get(self, request):
        leads = Lead.objects.all().order_by('-submitted_at')
        if not leads:
            return custom_response(status.HTTP_200_OK, "No leads found.", [])
        
        serializer = LeadSerializer(leads, many=True)
        return custom_response(status.HTTP_200_OK, "Leads found", serializer.data)

    def post(self, request):
        email = request.data.get("email")
        if Lead.objects.filter(email=email).exists():
            return custom_response(status.HTTP_400_BAD_REQUEST, "A lead with this email already exists.")
        
        serializer = LeadSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return custom_response(status.HTTP_201_CREATED, "Lead created successfully", serializer.data)
        
        return custom_response(status.HTTP_400_BAD_REQUEST, "Invalid data", serializer.errors)