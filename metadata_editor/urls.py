from django.urls import path
from metadata_editor import views
urlpatterns = [path("", views.index, name="index"), path("inspect/", views.inspect_file, name="inspect"), path("update/", views.update_file, name="update")]
