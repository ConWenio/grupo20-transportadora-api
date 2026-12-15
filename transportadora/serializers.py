from rest_framework import serializers
from .models import Cliente, Entrega, HistoricoStatus, Motorista, Rota, Veiculo


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = [
            'id',
            'nome',
            'cpf_cnpj',
            'email',
            'telefone',
            'cidade',
            'criado_em',
        ]
        read_only_fields = ['id', 'criado_em']

    def validate_cpf_cnpj(self, value):
        if not value.isascii() or not value.isdigit() or len(value) not in (11, 14):
            raise serializers.ValidationError(
                "CPF deve conter 11 dígitos ou CNPJ deve conter 14 dígitos, somente números."
            )
        return value


class MotoristaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Motorista
        fields = [
            'id',
            'nome',
            'cnh',
            'categoria_cnh',
            'ativo',
        ]
        read_only_fields = ['id']

    def validate_cnh(self, value):
        cnh = value.strip()
        if len(cnh) != 11 or not cnh.isdigit():
            raise serializers.ValidationError("A CNH deve conter exatamente 11 dígitos numéricos.")
        return cnh


class RotaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rota
        fields = [
            'id',
            'nome',
            'cidade_origem',
            'cidade_destino',
            'distancia_km',
        ]
        read_only_fields = ['id']

    def validate_distancia_km(self, value):
        if value <= 0:
            raise serializers.ValidationError("A distância da rota deve ser maior que 0 km.")
        return value


class VeiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Veiculo
        fields = [
            'id',
            'placa',
            'modelo',
            'marca',
            'ano',
            'capacidade_kg',
            'criado_em',
        ]
        read_only_fields = ['id', 'criado_em']
        extra_kwargs = {
            'placa': {'validators': []},
        }

    def validate_placa(self, value):
        placa = value.strip().upper()
        if len(placa) < 7:
            raise serializers.ValidationError("A placa deve ter pelo menos 7 caracteres.")

        duplicadas = Veiculo.objects.filter(placa=placa)
        if self.instance is not None:
            duplicadas = duplicadas.exclude(pk=self.instance.pk)
        if duplicadas.exists():
            raise serializers.ValidationError("Já existe um veículo cadastrado com esta placa.")

        return placa

    def validate_capacidade_kg(self, value):
        if value <= 0:
            raise serializers.ValidationError("A capacidade do veículo deve ser maior que 0 kg.")
        return value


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


class HistoricoStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistoricoStatus
        fields = [
            'id',
            'entrega',
            'status_anterior',
            'status_novo',
            'data_hora',
            'observacao',
        ]
        read_only_fields = fields
