from django.contrib import admin
from django.urls import path

from atendente.views import conversar

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", conversar, name="conversar"),
]