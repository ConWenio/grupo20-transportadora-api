from rest_framework import serializers
from .models import Entrega


class EntregaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entrega
        fields = [
            'id',
            'codigo_rastreio',
            'destinatario',
            'cidade_destino',
            'peso_kg',
            'valor_frete',
            'status',
            'previsao_entrega',
            'criado_em',
            'cliente',
            'motorista',
            'veiculo',
            'rota',
        ]
        read_only_fields = ['id', 'criado_em']
        # A unicidade do código é verificada em validate_codigo_rastreio,
        # depois de normalizar o valor (sem espaços e em maiúsculas).
        extra_kwargs = {
            'codigo_rastreio': {'validators': []},
        }

    def validate_peso_kg(self, value):
        if value <= 0 or value > 100:
            raise serializers.ValidationError("O peso deve ser maior que 0 kg e no máximo 100 kg.")
        return value

    def validate_valor_frete(self, value):
        if value < 0:
            raise serializers.ValidationError("O valor do frete não pode ser negativo.")
        return value

    def validate_codigo_rastreio(self, value):
        codigo = value.strip().upper()
        if len(codigo) < 4:
            raise serializers.ValidationError("O código de rastreio deve ter pelo menos 4 caracteres.")

        duplicadas = Entrega.objects.filter(codigo_rastreio=codigo)
        if self.instance is not None:
            duplicadas = duplicadas.exclude(pk=self.instance.pk)
        if duplicadas.exists():
            raise serializers.ValidationError("Já existe uma entrega com este código de rastreio.")

        return codigo
