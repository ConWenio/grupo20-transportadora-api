from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone
from rest_framework import status as http_status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Entrega
from .regras import STATUS_FINALIZADOS, TRANSICOES_PERMITIDAS, esta_finalizada, transicao_valida
from .serializers import EntregaSerializer


class EntregaViewSet(viewsets.ModelViewSet):
    serializer_class = EntregaSerializer

    def get_queryset(self):
        queryset = Entrega.objects.all()
        status = self.request.query_params.get('status')
        cidade_destino = self.request.query_params.get('cidade_destino')

        if status:
            queryset = queryset.filter(status=status)
        if cidade_destino:
            queryset = queryset.filter(cidade_destino__icontains=cidade_destino)

        return queryset

    # POST /api/entregas/{id}/atualizar_status/
    @action(detail=True, methods=['post'])
    def atualizar_status(self, request, pk=None):
        #muda o status de uma entrega respeitando o fluxo definido em regras.py.

        entrega = self.get_object()
        novo_status = request.data.get('status')
        status_validos = [valor for valor, _rotulo in Entrega.STATUS_CHOICES]

        if not novo_status:
            return Response(
                {'detail': 'Informe o novo status no campo "status".',
                 'status_validos': status_validos},
                status=http_status.HTTP_400_BAD_REQUEST,
            )
        if novo_status not in status_validos:
            return Response(
                {'detail': f'Status "{novo_status}" não existe.',
                 'status_validos': status_validos},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        if esta_finalizada(entrega.status):
            return Response(
                {'detail': f'A entrega já está finalizada com status "{entrega.status}" '
                           'e não pode mais ter o status alterado.',
                 'status_atual': entrega.status},
                status=http_status.HTTP_409_CONFLICT,
            )

        if not transicao_valida(entrega.status, novo_status):
            permitidas = TRANSICOES_PERMITIDAS[entrega.status]
            return Response(
                {'detail': f'Transição inválida: "{entrega.status}" -> "{novo_status}". '
                           f'A partir de "{entrega.status}" só é permitido ir para: '
                           f'{", ".join(permitidas)}.',
                 'status_atual': entrega.status,
                 'transicoes_permitidas': permitidas},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        entrega.status = novo_status
        entrega.save(update_fields=['status'])
        return Response(self.get_serializer(entrega).data, status=http_status.HTTP_200_OK)

    # GET /api/entregas/resumo/
    @action(detail=False, methods=['get'])
    def resumo(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        hoje = timezone.localdate()

        contagens_por_status = {
            f'status_{valor}': Count('id', filter=Q(status=valor))
            for valor, _rotulo in Entrega.STATUS_CHOICES
        }

        dados = queryset.aggregate(
            total=Count('id'),
            soma_valor_frete=Sum('valor_frete'),
            media_peso_kg=Avg('peso_kg'),
            atrasadas=Count(
                'id',
                filter=Q(previsao_entrega__lt=hoje) & ~Q(status__in=STATUS_FINALIZADOS),
            ),
            **contagens_por_status,
        )

        por_status = {
            valor: dados[f'status_{valor}'] for valor, _rotulo in Entrega.STATUS_CHOICES
        }
        soma_frete = dados['soma_valor_frete']
        media_peso = dados['media_peso_kg']

        return Response({
            'total': dados['total'],
            'por_status': por_status,
            'soma_valor_frete': round(float(soma_frete), 2) if soma_frete is not None else 0,
            'media_peso_kg': round(float(media_peso), 2) if media_peso is not None else 0,
            'atrasadas': dados['atrasadas'],
            'data_referencia': hoje,
        })
