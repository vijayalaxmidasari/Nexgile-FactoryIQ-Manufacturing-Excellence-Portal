from django.urls import path
from . import views

app_name = "collaboration"

urlpatterns = [
    path("", views.collaboration_home, name="home"),

    path(
        "documents/",
        views.document_list,
        name="document_list"
    ),

    path(
        "documents/new/",
        views.create_document,
        name="create_document"
    ),

    path(
        "articles/",
        views.article_list,
        name="article_list"
    ),

    path(
        "articles/new/",
        views.create_article,
        name="create_article"
    ),

    path(
        "articles/<int:pk>/",
        views.article_detail,
        name="article_detail"
    ),
]