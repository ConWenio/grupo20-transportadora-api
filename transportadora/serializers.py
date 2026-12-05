from rest_framework import serializers
from .models import Entrega


class EntregaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entrega
        fields = '__all__'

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
        return codigo