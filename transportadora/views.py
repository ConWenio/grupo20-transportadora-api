from rest_framework import viewsets
from .models import Entrega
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