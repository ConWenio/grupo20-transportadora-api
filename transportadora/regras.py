"""
Regras de negócio do ciclo de vida de uma Entrega.

O fluxo permitido é:

    postado ──► em_transito ──► entregue
                     │
                     └────────► devolvido

'entregue' e 'devolvido' são status FINAIS: depois deles a entrega
não pode mais mudar de status.
"""

# Para cada status atual, a lista de status para os quais ele pode ir.
# Uma lista vazia indica um status final.
TRANSICOES_PERMITIDAS = {
    'postado': ['em_transito'],
    'em_transito': ['entregue', 'devolvido'],
    'entregue': [],
    'devolvido': [],
}

# Status finais: nenhuma transição sai deles.
STATUS_FINALIZADOS = [
    status for status, proximos in TRANSICOES_PERMITIDAS.items() if not proximos
]


def esta_finalizada(status):
    """Diz se a entrega já está em um status final (entregue/devolvido)."""
    return status in STATUS_FINALIZADOS


def transicao_valida(status_atual, novo_status):
    """Diz se a mudança de status_atual para novo_status segue a ordem correta."""
    return novo_status in TRANSICOES_PERMITIDAS.get(status_atual, [])
