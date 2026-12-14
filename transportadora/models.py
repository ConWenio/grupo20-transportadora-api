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
    nome = models.CharField(max_length=150)
    cpf = models.CharField(max_length=14, unique=True)
    cnh = models.CharField(max_length=20, unique=True)
    telefone = models.CharField(max_length=20)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} - CNH {self.cnh}'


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
        on_delete=models.PROTECT,
        related_name='entregas',
        null=True,
        blank=True,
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

    def __str__(self):
        return f'{self.codigo_rastreio} - {self.destinatario} ({self.status})'