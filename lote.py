"""
Lote dos experimentos do artigo: cenários C1, C2 e C3, cada estrutura executada
NUM_EXECUCOES vezes com as seeds SEED_INICIAL, SEED_INICIAL + 1, ... (a mesma seed
para as três estruturas, o que permite a comparação pareada).

Com os valores abaixo (150 execuções, seeds 1 a 150) são 3 cenários x 3 estruturas
x 150 seeds = 1.350 execuções. Os resultados vão para PASTA, em CSV:
  execucoes.csv, resumo.csv e comparacoes_pareadas.csv
Se o lote for interrompido, rodar de novo com a mesma PASTA continua de onde parou.
"""

from simulacao import executar_lote


# ====================================
NUM_EXECUCOES  = 150
SEED_INICIAL   = 1
ESTRUTURAS     = ["LinkedList", "SkipList", "HashTable"]
PASTA          = "resultados/lote_artigo"
PROCESSOS      = None   # processos em paralelo (None = núcleos da máquina - 1)

# parâmetros comuns a todos os cenários
LATENCIA       = 300
NUM_PACOTES    = 4500
WINDOW_SIZE    = 500
BUFFER_SIZE    = WINDOW_SIZE * 2
PERDA          = 0.05
UNTIL          = 500_000_000

# cenário: (número de nós, desvio padrão da latência relativo à média)
CENARIOS = {
    "C1": (5, 0.05),    # base
    "C2": (5, 0.30),    # dispersão temporal (jitter)
    "C3": (10, 0.15),   # escalabilidade topológica
}
# ===========================================================


def _cfg(num_clientes, desvio_relativo):
    return {
        "NUM_CLIENTES": num_clientes,
        "NUM_PACOTES": NUM_PACOTES,
        "WINDOW_SIZE": WINDOW_SIZE,
        "BUFFER_SIZE": BUFFER_SIZE,
        "LATENCIA": LATENCIA,
        "PERDA": PERDA,
        "VARIANCIA": (desvio_relativo * LATENCIA) ** 2,   # ex.: 15% de 300 -> desvio 45 -> variância 2025
        "UNTIL": UNTIL,
    }


# a proteção __main__ é obrigatória no Windows para a execução em processos
if __name__ == "__main__":
    executar_lote({nome: _cfg(*parametros) for nome, parametros in CENARIOS.items()},
                  ESTRUTURAS,
                  seeds=range(SEED_INICIAL, SEED_INICIAL + NUM_EXECUCOES),
                  pasta=PASTA, workers=PROCESSOS)
