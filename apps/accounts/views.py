from django.shortcuts import render

from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

from .serializers import CustomTokenObtainPairSerializer

class LoginView(TokenObtainPairView):
	serializer_class=CustomTokenObtainPairSerializer
	permission_classes=[AllowAny]

class CurrentUserView(APIView):
	permission_classes=[IsAuthenticated]
	def get(self,request):
		user=request.user

		return Response({
			'id':user.id,
			'username':user.username,
			'email':user.email,
			'first_name':user.first_name,
			'last_name':user.last_name,
		})
