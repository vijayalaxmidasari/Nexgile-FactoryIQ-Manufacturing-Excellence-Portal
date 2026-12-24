from django.shortcuts import render, redirect
from .models import Document, KnowledgeArticle
from .forms import DocumentForm, KnowledgeArticleForm


def collaboration_home(request):
    return render(request, "collaboration/home.html")


def document_list(request):
    documents = Document.objects.all().order_by("-created_at")
    return render(
        request,
        "collaboration/document_list.html",
        {"documents": documents}
    )


def create_document(request):
    if request.method == "POST":
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("collaboration:document_list")
    else:
        form = DocumentForm()

    return render(
        request,
        "collaboration/document_form.html",
        {"form": form}
    )


def article_list(request):
    articles = KnowledgeArticle.objects.all().order_by("-created_at")
    return render(
        request,
        "collaboration/article_list.html",
        {"articles": articles}
    )


def create_article(request):
    if request.method == "POST":
        form = KnowledgeArticleForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("collaboration:article_list")
    else:
        form = KnowledgeArticleForm()

    return render(
        request,
        "collaboration/article_form.html",
        {"form": form}
    )