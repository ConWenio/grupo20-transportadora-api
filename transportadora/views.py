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

    # ------------------------------------------------------------------
    # POST /api/entregas/{id}/atualizar_status/
    # ------------------------------------------------------------------
    @action(detail=True, methods=['post'])
    def atualizar_status(self, request, pk=None):
        """
        Muda o status de uma entrega respeitando o fluxo definido em regras.py.

        Body: {"status": "<novo_status>"}

        200: transição válida, devolve a entrega atualizada
        400: status ausente, inexistente ou fora da ordem
        404: entrega não encontrada (feito pelo get_object)
        409: a entrega já está finalizada (entregue/devolvido)
        """
        entrega = self.get_object()
        novo_status = request.data.get('status')
        status_validos = [valor for valor, _rotulo in Entrega.STATUS_CHOICES]

        # 1) O body precisa trazer um status que exista nas choices do model.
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

        # 2) Entrega finalizada não pode mais mudar: conflito com o estado atual.
        if esta_finalizada(entrega.status):
            return Response(
                {'detail': f'A entrega já está finalizada com status "{entrega.status}" '
                           'e não pode mais ter o status alterado.',
                 'status_atual': entrega.status},
                status=http_status.HTTP_409_CONFLICT,
            )

        # 3) A mudança precisa seguir a ordem (não pode pular nem repetir etapa).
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

    # ------------------------------------------------------------------
    # GET /api/entregas/resumo/
    # ------------------------------------------------------------------
    @action(detail=False, methods=['get'])
    def resumo(self, request):
        """
        Estatísticas das entregas, calculadas pelo banco em UMA consulta.

        Respeita os mesmos filtros da listagem (?status= e ?cidade_destino=),
        porque parte do mesmo queryset do get_queryset.
        """
        queryset = self.filter_queryset(self.get_queryset())
        hoje = timezone.localdate()

        # Um Count condicional por status (Count com filter=Q(...)).
        # Assim todos os status aparecem, inclusive os que têm 0.
        contagens_por_status = {
            f'status_{valor}': Count('id', filter=Q(status=valor))
            for valor, _rotulo in Entrega.STATUS_CHOICES
        }

        dados = queryset.aggregate(
            total=Count('id'),
            soma_valor_frete=Sum('valor_frete'),
            media_peso_kg=Avg('peso_kg'),
            # Atrasada = previsão já passou e a entrega ainda não foi finalizada.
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
            # Sum/Avg retornam None quando não há entregas: devolvemos 0.
            'soma_valor_frete': round(float(soma_frete), 2) if soma_frete is not None else 0,
            'media_peso_kg': round(float(media_peso), 2) if media_peso is not None else 0,
            'atrasadas': dados['atrasadas'],
            'data_referencia': hoje,
        })
