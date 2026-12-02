import random

from simulacao import executar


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
    executar(CENARIO, ESTRUTURAS, ao_iniciar=_inicio_log, paralelo=PARALELO)
