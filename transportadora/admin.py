from django.contrib import admin

from .models import Cliente, Entrega, HistoricoStatus, Motorista, Rota, Veiculo


class HistoricoStatusInline(admin.TabularInline):
    model = HistoricoStatus
    extra = 0
    fields = ('status_anterior', 'status_novo', 'data_hora', 'observacao')
    readonly_fields = ('status_anterior', 'status_novo', 'data_hora', 'observacao')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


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
        'motorista',
        'rota',
    )
    list_filter = ('status', 'cidade_destino', 'previsao_entrega')
    search_fields = ('codigo_rastreio', 'destinatario', 'cidade_destino')
    inlines = (HistoricoStatusInline,)


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'cpf_cnpj', 'email', 'telefone', 'cidade', 'criado_em')
    list_filter = ('cidade', 'criado_em')
    search_fields = ('nome', 'cpf_cnpj', 'email', 'telefone')


@admin.register(Motorista)
class MotoristaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'cnh', 'categoria_cnh', 'ativo')
    list_filter = ('categoria_cnh', 'ativo')
    search_fields = ('nome', 'cnh')


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ('id', 'placa', 'modelo', 'marca', 'ano', 'capacidade_kg', 'criado_em')
    list_filter = ('marca', 'ano', 'criado_em')
    search_fields = ('placa', 'modelo', 'marca')


@admin.register(Rota)
class RotaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'cidade_origem', 'cidade_destino', 'distancia_km')
    list_filter = ('cidade_origem', 'cidade_destino')
    search_fields = ('nome', 'cidade_origem', 'cidade_destino')


@admin.register(HistoricoStatus)
class HistoricoStatusAdmin(admin.ModelAdmin):
    list_display = ('id', 'entrega', 'status_anterior', 'status_novo', 'data_hora')
    list_filter = ('status_anterior', 'status_novo', 'data_hora')
    search_fields = ('entrega__codigo_rastreio', 'observacao')
    readonly_fields = ('entrega', 'status_anterior', 'status_novo', 'data_hora', 'observacao')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
