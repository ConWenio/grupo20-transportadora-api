from django.contrib import admin

from .models import Entrega


@admin.register(Entrega)
class EntregaAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'codigo_rastreio',
        'destinatario',
        'cidade_destino',
        'peso_kg',
        'valor_frete',
        'status',
        'previsao_entrega',
    )
    list_filter = ('status', 'cidade_destino', 'previsao_entrega')
    search_fields = ('codigo_rastreio', 'destinatario', 'cidade_destino')
