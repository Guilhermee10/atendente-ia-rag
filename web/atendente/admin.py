from django.contrib import admin

from .models import ItemFAQ


@admin.register(ItemFAQ)
class ItemFAQAdmin(admin.ModelAdmin):
    list_display = ["texto", "tem_embedding", "atualizado_em"]

    @admin.display(boolean=True, description="Embedding")
    def tem_embedding(self, obj):
        return obj.embedding is not None