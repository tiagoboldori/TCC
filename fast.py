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

from simulacao import executar


# ====================================
# SEED = random.randrange(1_000_000)  # basta comentar essa linha para fundamentação em materiais e metodos

SEED = 2026
NUM_CLIENTES   = 15
NUM_PACOTES    = 2500
WINDOW_SIZE    = 500
BUFFER_SIZE    = WINDOW_SIZE * 2
ESTRUTURAS     = ["LinkedList", "SkipList", "HashTable"]   # todas rodam o mesmo cenário

LATENCIA       = 300
PERDA          = 0.10
VARIANCIA      = 8100

UNTIL = 500_000_000  # 1 minuto de tempo máximo

PARALELO = True   # True: cada estrutura roda num processo separado (mesmo resultado, mais rápido)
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
    executar(CENARIO, ESTRUTURAS, ao_iniciar=_progresso, paralelo=PARALELO)
