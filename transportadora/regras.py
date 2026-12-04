TRANSICOES_PERMITIDAS = {
    'postado': ['em_transito'],
    'em_transito': ['entregue', 'devolvido'],
    'entregue': [],
    'devolvido': [],
}

STATUS_FINALIZADOS = [
    status for status, proximos in TRANSICOES_PERMITIDAS.items() if not proximos
]


def esta_finalizada(status):
    return status in STATUS_FINALIZADOS


def transicao_valida(status_atual, novo_status):
    return novo_status in TRANSICOES_PERMITIDAS.get(status_atual, [])
