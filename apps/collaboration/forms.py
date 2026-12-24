from django import forms
from .models import Document, KnowledgeArticle, Comment


class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ["title", "description", "file"]


class KnowledgeArticleForm(forms.ModelForm):
    class Meta:
        model = KnowledgeArticle
        fields = ["title", "category", "content"]


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["content"]