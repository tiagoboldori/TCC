import random

# ===== modo rápido: silencia os prints da simulação (o relatório final continua aparecendo) =====
import src.Executive as _executive_mod
import src.ApplicationSpecific.NetworkModel as _network_mod
import src.ApplicationSpecific.Router as _router_mod

def _sem_print(*args, **kwargs):
    pass

for _mod in (_executive_mod, _network_mod, _router_mod):
    _mod.print = _sem_print
# ========================================================================================

from simulacao import executar, executar_lote


# ====================================
SEED = random.randrange(1_000_000)  # basta comentar essa linha para fundamentação em materiais e metodos

#SEED = 2026
NUM_CLIENTES   = 10
NUM_PACOTES    = 4500
WINDOW_SIZE    = 500
BUFFER_SIZE    = WINDOW_SIZE * 2
ESTRUTURAS     = ["LinkedList", "SkipList", "HashTable"]   # todas rodam o mesmo cenário

LATENCIA       = 300
PERDA          = 0.05
VARIANCIA      = 2025

UNTIL = 500_000_000 

PARALELO = True   # True: cada estrutura roda num processo separado (mesmo resultado, mais rápido)

# ===== lote: repete o cenário acima para várias seeds =====
# NUM_EXECUCOES = 1  -> execução única com a SEED acima e o relatório detalhado
# NUM_EXECUCOES > 1  -> cada estrutura roda NUM_EXECUCOES vezes, com as seeds
#                       SEED_INICIAL, SEED_INICIAL + 1, ... (a mesma seed para todas as estruturas)
#                       e os CSVs com médias e comparações pareadas vão para PASTA_LOTE
NUM_EXECUCOES  = 1
SEED_INICIAL   = 1
PASTA_LOTE     = "resultados/lote_fast"   # rodar de novo com a mesma pasta retoma o lote de onde parou
PROCESSOS      = None                     # processos em paralelo no lote (None = núcleos da máquina - 1)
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


def _progresso(estrutura):
    print(f"\n[EXECUTANDO] {estrutura}...", flush=True)


# a proteção __main__ é obrigatória no Windows para a execução em processos:
# cada processo reimporta este arquivo e não pode iniciar outra simulação
if __name__ == "__main__":
    if NUM_EXECUCOES > 1:
        executar_lote({"cenario": CENARIO}, ESTRUTURAS,
                      seeds=range(SEED_INICIAL, SEED_INICIAL + NUM_EXECUCOES),
                      pasta=PASTA_LOTE, workers=PROCESSOS)
    else:
        executar(CENARIO, ESTRUTURAS, ao_iniciar=_progresso, paralelo=PARALELO)
