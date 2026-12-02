"""
Execução de um cenário e relatório comparativo entre estruturas de dados.

Usado por main.py (com o log detalhado da simulação) e por fast.py (silencioso).
Todos os tempos são em unidades de tempo (ut) da simulação.

Cada estrutura roda o mesmo cenário (mesma topologia, enlaces e seed). O relatório
mostra os resultados de cada uma e o ganho relativo em relação ao pior caso
(a estrutura com o maior tempo de conclusão).
"""

import random
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from math import inf

from src.Executive import Executive
from src.ApplicationSpecific.ActivityType import ActivityType
from src.ApplicationSpecific.Client import Client
from src.ApplicationSpecific.Information import Info
from src.ApplicationSpecific.NetworkModel import NetworkModel
from src.ApplicationSpecific.Packet import Packet
from src.ApplicationSpecific.Router import Router
from src.Engine import Engine, TimeCell


LARGURA = 111


# ------------------------------------------------------------------ formatação
def _num(valor, casas=2):
    """Número no formato brasileiro: 1.234,56"""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _ut(valor):
    return f"{_num(valor)} ut"


def _pct(valor):
    return f"{_num(valor, 1)}%"


def _titulo(texto, char="="):
    print("\n" + char * LARGURA)
    print(texto)
    print(char * LARGURA)


def _linha(rotulo, valor):
    print(f"  {rotulo:<40}{valor}")


# ------------------------------------------------------------------ simulação
def simular(cfg, estrutura):
    """Roda o cenário descrito em cfg com a estrutura de dados indicada e devolve as métricas."""
    random.seed(cfg["SEED"])

    engine = Engine()
    network_model = NetworkModel(router=Router(), engine=engine)
    executive = Executive(engine, network_model)

    # clientes: origem e destino compartilham janela e buffer (Selective Repeat)
    n = cfg["NUM_CLIENTES"]
    for i in range(n):
        if i in (0, n - 1):
            client = Client(name=f"Client{i+1}", data_structure=estrutura,
                            window_size=cfg["WINDOW_SIZE"], buffer_size=cfg["BUFFER_SIZE"])
        else:
            client = Client(name=f"Client{i+1}", data_structure=estrutura,
                            buffer_size=cfg["BUFFER_SIZE"])
        network_model.clients.append(client)

    source = network_model.clients[0]
    destination = network_model.clients[-1]

    # pacotes na memória de aplicação da origem
    num_pacotes = cfg["NUM_PACOTES"]
    for packet_id in range(num_pacotes):
        source.get_application_memory().add_packet(
            packet_id=packet_id,
            packet=Packet(data=f"Pacote{packet_id}")
        )

    # enlaces em linha: Client1 <-> Client2 <-> ... <-> ClientN
    for a, b in zip(network_model.clients, network_model.clients[1:]):
        a.add_adj(b, Info(latencia=cfg["LATENCIA"], perda=cfg["PERDA"], variancia=cfg["VARIANCIA"]))
        b.add_adj(a, Info(latencia=cfg["LATENCIA"], perda=cfg["PERDA"], variancia=cfg["VARIANCIA"]))

    # carregamento dos pacotes na origem
    for packet_id in range(num_pacotes):
        engine.schedule(TimeCell(
            name=f"B_arrival {source.get_name()} Packet{packet_id}",
            time=1,
            action=partial(network_model.B_arrival, source, packet_id, ActivityType.C_LOAD_PACKET)
        ))

    executive.run(until=cfg["UNTIL"])

    # verificação de entrega (pacotes contíguos são drenados para a application_memory do destino)
    faltando, corrompidos = [], []
    for packet_id in range(num_pacotes):
        registro = destination.get_application_memory().get_packet(packet_id)
        packet = registro["packet"] if registro is not None else None
        if packet is None:
            faltando.append(packet_id)
        elif packet.get_data() != f"Pacote{packet_id}":
            corrompidos.append(packet_id)

    integros = num_pacotes - len(faltando) - len(corrompidos)
    conclusao = network_model.get_completion_time()

    return {
        "estrutura": estrutura,
        "num_pacotes": num_pacotes,
        "confirmados": source.get_current_idx(),
        "integros": integros,
        "faltando": faltando,
        "corrompidos": corrompidos,
        "concluiu": conclusao is not None and integros == num_pacotes,
        "conclusao": conclusao,
        "tempo_final": engine.get_current_time(),
        "interrompida": engine.next_time() != inf,
        "cpu_total": network_model.get_total_processing_time(),
        "perdas_enlace": network_model.get_total_lost_packets(),
        "clientes": [
            (c.get_name(), c.get_protocol_buffer().get_size(), len(c.get_job_queue()))
            for c in network_model.clients
        ],
    }


# ------------------------------------------------------------------ relatório
def imprimir_cenario(cfg, estruturas):
    _titulo("CENÁRIO")
    n = cfg["NUM_CLIENTES"]
    _linha("Topologia", f"{n} nós em linha ({n - 1} enlaces), origem = Client1, destino = Client{n}")
    _linha("Pacotes", _num(cfg["NUM_PACOTES"], 0))
    _linha("Janela / buffer (origem e destino)", f"{cfg['WINDOW_SIZE']} / {cfg['BUFFER_SIZE']}")
    _linha("Latência por enlace", f"{_ut(cfg['LATENCIA'])} (variância {_num(cfg['VARIANCIA'])})")
    _linha("Perda por enlace", f"{_pct(cfg['PERDA'] * 100)} (por transmissão, em cada sentido)")
    _linha("Horizonte (UNTIL)", _ut(cfg['UNTIL']))
    _linha("Seed", f"{cfg['SEED']} (a mesma para todas as estruturas)")
    _linha("Estruturas comparadas", ", ".join(estruturas))


def imprimir_resultado(r):
    _titulo(f"RESULTADO: {r['estrutura']}", "-")
    n = r["num_pacotes"]
    _linha("Entrega", f"{r['confirmados']}/{n} confirmados na origem | {r['integros']}/{n} íntegros no destino")

    if r["concluiu"]:
        conclusao = r["conclusao"]
        _linha("Tempo de conclusão", _ut(conclusao))
    else:
        motivo = ("interrompida pelo horizonte UNTIL (ainda havia eventos pendentes)"
                  if r["interrompida"] else "sem eventos pendentes, mas a transferência não terminou")
        _linha("Tempo de conclusão", f"NÃO CONCLUÍDA: {motivo}")
        if r["faltando"]:
            _linha("Pacotes ausentes no destino", _num(len(r["faltando"]), 0))
        if r["corrompidos"]:
            _linha("Pacotes com conteúdo diferente", str(r["corrompidos"]))

    _linha("Tempo de processamento (soma dos nós)", f"{_ut(r['cpu_total'])} | {_ut(r['cpu_total'] / n)} por pacote")
    _linha("Perdas em enlaces", f"{_num(r['perdas_enlace'], 0)} (dados e ACK/NACK, inclui retransmissões)")
    _linha("Último evento da simulação", f"{_ut(r['tempo_final'])} (inclui timeouts residuais; não usar como métrica)")

    if not r["concluiu"]:
        print("\n  Estado dos clientes (buffer de protocolo | fila de atividades):")
        for nome, buffer, fila in r["clientes"]:
            print(f"    {nome:<10} {buffer:>6} | {fila:>6}")


def imprimir_comparacao(resultados):
    _titulo("COMPARAÇÃO ENTRE ESTRUTURAS (ganho relativo ao pior caso)")

    concluidos = [r for r in resultados if r["concluiu"]]
    excluidos = [r["estrutura"] for r in resultados if not r["concluiu"]]

    if len(concluidos) < 2:
        print("  Comparação indisponível: menos de duas estruturas concluíram a transferência.")
        if excluidos:
            print(f"  Não concluíram: {', '.join(excluidos)}")
        return

    concluidos.sort(key=lambda r: r["conclusao"], reverse=True)
    pior = concluidos[0]
    t_pior, cpu_pior = pior["conclusao"], pior["cpu_total"]

    cab = (f"  {'Estrutura':<12}{'Conclusão':>18}{'Ganho de tempo':>17}{'Speedup':>10}"
           f"{'Tempo de processamento':>25}{'Redução de processamento':>27}")
    print(cab)
    print("  " + "-" * (len(cab) - 2))
    for r in concluidos:
        t, cpu = r["conclusao"], r["cpu_total"]
        if r is pior:
            ganho, speedup, reducao = "pior caso", "1,00×", "referência"
        else:
            ganho = _pct((t_pior - t) / t_pior * 100)
            speedup = f"{_num(t_pior / t)}×"
            reducao = _pct((cpu_pior - cpu) / cpu_pior * 100)
        print(f"  {r['estrutura']:<12}{_ut(t):>18}{ganho:>17}{speedup:>10}{_ut(cpu):>25}{reducao:>27}")

    melhor = concluidos[-1]
    print(f"\n  Pior caso: {pior['estrutura']} | Melhor caso: {melhor['estrutura']} "
          f"({_pct((t_pior - melhor['conclusao']) / t_pior * 100)} mais rápida, "
          f"{_pct((cpu_pior - melhor['cpu_total']) / cpu_pior * 100)} menos tempo de processamento)")
    print("  Ganho de tempo = (T_pior − T) / T_pior | Speedup = T_pior / T | "
          "Redução de processamento = (P_pior − P) / P_pior")
    print("  Valores negativos indicam desempenho pior que o do pior caso naquela métrica.")
    if excluidos:
        print(f"  Fora da comparação (não concluíram): {', '.join(excluidos)}")


def executar(cfg, estruturas, ao_iniciar=None, paralelo=False):
    """
    Roda o cenário para cada estrutura e imprime o relatório completo.

    paralelo=True executa cada estrutura num processo separado. São processos e não
    threads: com o GIL do CPython, threads não rodam código Python em paralelo, e
    todas compartilhariam o mesmo gerador global do módulo random (as sequências de
    sorteio se misturariam e o resultado deixaria de ser reprodutível). Cada processo
    tem o seu próprio interpretador e o seu próprio random, semeado com a mesma seed,
    então o resultado é idêntico ao da execução sequencial.
    """
    imprimir_cenario(cfg, estruturas)

    if paralelo:
        print(f"\n[EXECUTANDO] {', '.join(estruturas)} em paralelo (um processo por estrutura)...", flush=True)
        with ProcessPoolExecutor(max_workers=len(estruturas)) as pool:
            # map preserva a ordem de ESTRUTURAS nos resultados
            resultados = list(pool.map(simular, [cfg] * len(estruturas), estruturas))
    else:
        resultados = []
        for estrutura in estruturas:
            if ao_iniciar:
                ao_iniciar(estrutura)
            resultados.append(simular(cfg, estrutura))

    for r in resultados:
        imprimir_resultado(r)

    imprimir_comparacao(resultados)
    return resultados
