from simulacao import executar_lote


NUM_EXECUCOES  = 1
SEED_INICIAL   = 115
ESTRUTURAS     = ["LinkedList", "SkipList", "HashTable"]
PROCESSOS      = 8

# parametrização
LATENCIA       = 300
NUM_PACOTES    = 500
WINDOW_SIZE    = 500
BUFFER_SIZE    = WINDOW_SIZE * 2
PERDA          = 0.05
UNTIL          = 500_000_000

# cenarios (número de nós, desvio padrão)
CENARIOS = {
    "C1": (5, 0.05),    # base
    "C2": (5, 0.30),    # jitter
    "C3": (10, 0.15),   # escalabilidade topológica
}



def _cfg(num_clientes, desvio_relativo):
    return {
        "NUM_CLIENTES": num_clientes,
        "NUM_PACOTES": NUM_PACOTES,
        "WINDOW_SIZE": WINDOW_SIZE,
        "BUFFER_SIZE": BUFFER_SIZE,
        "LATENCIA": LATENCIA,
        "PERDA": PERDA,
        "VARIANCIA": (desvio_relativo * LATENCIA) ** 2,
        "UNTIL": UNTIL,
    }


# a proteção __main__ é obrigatória no Windows para a execução em processos
if __name__ == "__main__":
    executar_lote({nome: _cfg(*parametros) for nome, parametros in CENARIOS.items()},
                  ESTRUTURAS,
                  seeds=range(SEED_INICIAL, SEED_INICIAL + NUM_EXECUCOES),
                  workers=PROCESSOS)
