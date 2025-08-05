from rest_framework.response import Response
from rest_framework import status

def custom_response(data=None, message="Success", status_code=status.HTTP_200_OK, errors=None):
    response = {
        "status": "success" if status_code < 400 else "error",
        "message": message,
        "data": data,
    }
    if errors:
        response["errors"] = errors
    return Response(response, status=status_code)