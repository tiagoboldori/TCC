import random

from simulacao import executar, executar_lote


# ====================================
SEED = 42
SEED = random.randrange(1_000_000) #basta comentar essa linha para fundamentação em materiais e metodos
NUM_CLIENTES = 10
NUM_PACOTES = 100
WINDOW_SIZE = 50
BUFFER_SIZE = 50
ESTRUTURAS = ["LinkedList", "SkipList", "HashTable"]   # todas rodam o mesmo cenário

LATENCIA = 123.5
PERDA = 0.05
VARIANCIA = 0.25

UNTIL = 10_000_000

PARALELO = False  # True: cada estrutura num processo separado (os logs das três se misturam na tela)

# ===== lote: repete o cenário acima para várias seeds =====
# NUM_EXECUCOES = 1  -> execução única com a SEED acima, com o log detalhado e o relatório
# NUM_EXECUCOES > 1  -> cada estrutura roda NUM_EXECUCOES vezes, com as seeds
#                       SEED_INICIAL, SEED_INICIAL + 1, ... (a mesma seed para todas as estruturas),
#                       sem o log detalhado; os CSVs com médias e comparações pareadas vão para PASTA_LOTE
NUM_EXECUCOES = 1
SEED_INICIAL = 1
PASTA_LOTE = "resultados/lote_main"   # rodar de novo com a mesma pasta retoma o lote de onde parou
PROCESSOS = None                      # processos em paralelo no lote (None = núcleos da máquina - 1)
# ===========================================================


CENARIO = {
    "SEED": SEED,
    "NUM_CLIENTES": NUM_CLIENTES,
    "NUM_PACOTES": NUM_PACOTES,
    "WINDOW_SIZE": WINDOW_SIZE,
    "BUFFER_SIZE": BUFFER_SIZE,
    "LATENCIA": LATENCIA,
    "PERDA": PERDA,
    "VARIANCIA": VARIANCIA,
    "UNTIL": UNTIL,
}


def _inicio_log(estrutura):
    # main.py mantém o log detalhado da simulação; o relatório vem ao final
    print(f"\n\n########## LOG DA SIMULAÇÃO: {estrutura} ##########\n")


# a proteção __main__ é obrigatória no Windows para a execução em processos:
# cada processo reimporta este arquivo e não pode iniciar outra simulação
if __name__ == "__main__":
    if NUM_EXECUCOES > 1:
        executar_lote({"cenario": CENARIO}, ESTRUTURAS,
                      seeds=range(SEED_INICIAL, SEED_INICIAL + NUM_EXECUCOES),
                      pasta=PASTA_LOTE, workers=PROCESSOS)
    else:
        executar(CENARIO, ESTRUTURAS, ao_iniciar=_inicio_log, paralelo=PARALELO)
