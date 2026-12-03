from django.db import models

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

    class Meta:
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.codigo_rastreio} - {self.destinatario} ({self.status})'
