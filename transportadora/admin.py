from django.contrib import admin

from .models import Cliente, Entrega, Motorista, Veiculo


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


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'cpf_cnpj', 'email', 'telefone', 'cidade', 'criado_em')
    list_filter = ('cidade', 'criado_em')
    search_fields = ('nome', 'cpf_cnpj', 'email', 'telefone')


@admin.register(Motorista)
class MotoristaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'cpf', 'cnh', 'telefone', 'ativo', 'criado_em')
    list_filter = ('ativo', 'criado_em')
    search_fields = ('nome', 'cpf', 'cnh', 'telefone')


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ('id', 'placa', 'modelo', 'marca', 'ano', 'capacidade_kg', 'criado_em')
    list_filter = ('marca', 'ano', 'criado_em')
    search_fields = ('placa', 'modelo', 'marca')
