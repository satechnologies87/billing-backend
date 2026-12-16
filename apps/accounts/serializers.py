from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User=get_user_model()

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
	def validate(self,attrs):
		data=super().validate(attrs)
		data['user']= {
			'id':self.user.id,
			'username':self.user.username,
			'email':self.user.email,
			'first_name':self.user.first_name,
			'last_name':self.user.last_name,
		}
		return data
