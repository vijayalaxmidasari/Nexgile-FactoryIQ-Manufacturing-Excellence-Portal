from django.shortcuts import render, redirect, get_object_or_404

from .models import Document, KnowledgeArticle
from .forms import DocumentForm, KnowledgeArticleForm, CommentForm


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


def article_detail(request, pk):
    article = get_object_or_404(KnowledgeArticle, pk=pk)
    comments = article.comments.all().order_by("-created_at")

    if request.method == "POST":
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.article = article
            comment.save()
            return redirect("collaboration:article_detail", pk=pk)
    else:
        form = CommentForm()

    return render(
        request,
        "collaboration/article_detail.html",
        {
            "article": article,
            "comments": comments,
            "form": form,
        }
    )