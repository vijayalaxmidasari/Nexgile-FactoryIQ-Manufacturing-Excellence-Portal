from django.contrib import admin
from .models import Document, KnowledgeArticle, Comment


admin.site.register(Document)
admin.site.register(KnowledgeArticle)
admin.site.register(Comment)