
from django.db import models


class Cliente(models.Model):
    nome = models.CharField(max_length=150)
    cpf_cnpj = models.CharField(max_length=18, unique=True)
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=20)
    cidade = models.CharField(max_length=100)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} ({self.cpf_cnpj})'


class Motorista(models.Model):
    CATEGORIAS_CNH = [
        ('B', 'B'),
        ('C', 'C'),
        ('D', 'D'),
        ('E', 'E'),
    ]

    nome = models.CharField(max_length=120)
    cnh = models.CharField(max_length=11, unique=True)
    categoria_cnh = models.CharField(max_length=1, choices=CATEGORIAS_CNH)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} - CNH {self.cnh} ({self.categoria_cnh})'


class Rota(models.Model):
    nome = models.CharField(max_length=100)
    cidade_origem = models.CharField(max_length=80)
    cidade_destino = models.CharField(max_length=80)
    distancia_km = models.DecimalField(max_digits=7, decimal_places=1)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome}: {self.cidade_origem} - {self.cidade_destino}'


class Veiculo(models.Model):
    placa = models.CharField(max_length=10, unique=True)
    modelo = models.CharField(max_length=100)
    marca = models.CharField(max_length=80)
    ano = models.PositiveIntegerField()
    capacidade_kg = models.DecimalField(max_digits=8, decimal_places=2)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['placa']

    def __str__(self):
        return f'{self.placa} - {self.marca} {self.modelo}'


class Entrega(models.Model):
    STATUS_CHOICES = [
        ('postado', 'Postado'),
        ('em_transito', 'Em transito'),
        ('entregue', 'Entregue'),
        ('devolvido', 'Devolvido'),
    ]

    codigo_rastreio = models.CharField(max_length=50, unique=True)
    destinatario = models.CharField(max_length=150)
    cidade_destino = models.CharField(max_length=100)
    peso_kg = models.DecimalField(max_digits=5, decimal_places=2)
    valor_frete = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='postado',
    )
    previsao_entrega = models.DateField()
    criado_em = models.DateTimeField(auto_now_add=True)
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name='entregas',
        null=True,
        blank=True,
    )
    motorista = models.ForeignKey(
        Motorista,
        on_delete=models.SET_NULL,
        related_name='entregas',
        null=True,
        blank=True,
    )
    rota = models.ForeignKey(
        Rota,
        on_delete=models.PROTECT,
        related_name='entregas',
    )
    veiculo = models.ForeignKey(
        Veiculo,
        on_delete=models.SET_NULL,
        related_name='entregas',
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['-criado_em']
        indexes = [
            models.Index(fields=['status'], name='entrega_status_idx'),
            models.Index(fields=['previsao_entrega'], name='entrega_previsao_idx'),
            models.Index(fields=['status', 'previsao_entrega'], name='entrega_status_prev_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(peso_kg__gt=0),
                name='entrega_peso_positivo',
            ),
            models.CheckConstraint(
                condition=models.Q(valor_frete__gte=0),
                name='entrega_frete_nao_negativo',
            ),
        ]

    def __str__(self):
        return f'{self.codigo_rastreio} - {self.destinatario} ({self.status})'


class HistoricoStatus(models.Model):
    entrega = models.ForeignKey(
        Entrega,
        on_delete=models.CASCADE,
        related_name='historico_status',
    )
    status_anterior = models.CharField(max_length=20)
    status_novo = models.CharField(max_length=20)
    data_hora = models.DateTimeField(auto_now_add=True)
    observacao = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-data_hora']

    def __str__(self):
        return f'{self.entrega.codigo_rastreio}: {self.status_anterior} -> {self.status_novo}'