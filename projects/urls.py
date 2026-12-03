from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('create/', views.create_project, name='create_project'),
    path('post/', views.create_project, name='post_project_alias'),
    path('post-project/', views.create_project, name='post_project_slug'),
    path('api/browse/', views.get_projects_api, name='browse_api'),
    path('api/<int:project_id>/proposals/', views.get_project_proposals, name='project_proposals_api'),
    path('api/<int:project_id>/complete/', views.complete_project, name='complete_project'),
    path('<int:project_id>/complete/', views.complete_project, name='complete_project_alt'),
    path('api/<int:project_id>/review/', views.submit_project_review, name='submit_project_review'),
    path('<int:project_id>/review/', views.submit_project_review, name='submit_project_review_alt'),
]
