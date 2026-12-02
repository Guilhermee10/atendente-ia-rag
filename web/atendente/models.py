from django.db import models

from .ia import gerar_embedding


class ItemFAQ(models.Model):
    texto = models.TextField()
    embedding = models.JSONField(null=True, blank=True, editable=False)
    atualizado_em = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.pk:
            texto_antigo = (
                ItemFAQ.objects.filter(pk=self.pk)
                .values_list("texto", flat=True)
                .first()
            )
            texto_mudou = texto_antigo != self.texto
        else:
            texto_mudou = True

        if texto_mudou or self.embedding is None:
            self.embedding = gerar_embedding(self.texto, "RETRIEVAL_DOCUMENT")

        super().save(*args, **kwargs)

    def __str__(self):
        return self.texto[:60]