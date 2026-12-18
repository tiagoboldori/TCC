"""
Execução de um cenário e relatório comparativo entre estruturas de dados.

Usado por main.py (com o log detalhado da simulação), por fast.py (silencioso) e
por lote.py (vários cenários e seeds).
Todos os tempos são em unidades de tempo (ut) da simulação.

Cada estrutura roda o mesmo cenário (mesma topologia, enlaces e seed). O relatório
mostra os resultados de cada uma e o ganho relativo em relação ao pior caso
(a estrutura com o maior tempo de conclusão).

executar_lote() repete o cenário para várias seeds (uma execução por estrutura e
seed) e grava os resultados e as estatísticas em CSV.
"""

import csv
import hashlib
import json
import math
import os
import random
import statistics
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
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


# ------------------------------------------------------------------ lote (várias seeds)
def silenciar_logs():
    """Desliga os prints da simulação (Executive, NetworkModel e Router)."""
    import src.Executive as executive_mod
    import src.ApplicationSpecific.NetworkModel as network_mod
    import src.ApplicationSpecific.Router as router_mod

    def _sem_print(*args, **kwargs):
        pass

    for mod in (executive_mod, network_mod, router_mod):
        mod.print = _sem_print


def _assinatura(cfg):
    """Identifica os parâmetros do cenário (sem a SEED), para não misturar lotes com configurações diferentes."""
    parametros = {k: v for k, v in cfg.items() if k != "SEED"}
    return hashlib.sha1(json.dumps(parametros, sort_keys=True).encode()).hexdigest()[:10]


def _simular_execucao(nome_cenario, cfg, estrutura, seed):
    """Uma execução do lote: cenário + estrutura + seed. Roda num processo do pool."""
    inicio = time.time()
    r = simular(dict(cfg, SEED=seed), estrutura)
    conclusao = r["conclusao"] if r["concluiu"] else None
    return {
        "cenario": nome_cenario,
        "config": _assinatura(cfg),
        "estrutura": estrutura,
        "seed": seed,
        "concluiu": r["concluiu"],
        "tempo_conclusao": conclusao,
        "tempo_processamento": r["cpu_total"],
        "vazao_efetiva": r["num_pacotes"] / conclusao * 1000 if conclusao else None,
        "perdas_enlace": r["perdas_enlace"],
        "integros": r["integros"],
        "num_pacotes": r["num_pacotes"],
        "segundos": round(time.time() - inicio, 2),
    }


def _ic95(valores):
    """Meia-largura do intervalo de confiança de 95% da média (aproximação normal)."""
    if len(valores) < 2:
        return None
    return 1.96 * statistics.stdev(valores) / math.sqrt(len(valores))


def _p_pareado(diferencas):
    """
    p-valor bicaudal do teste t pareado com aproximação normal da estatística t.
    Adequado para amostras grandes (n >= 30); com poucas seeds o valor é só indicativo.
    """
    if len(diferencas) < 2:
        return None
    desvio = statistics.stdev(diferencas)
    if desvio == 0:
        return 0.0 if statistics.mean(diferencas) != 0 else 1.0
    z = statistics.mean(diferencas) / (desvio / math.sqrt(len(diferencas)))
    return math.erfc(abs(z) / math.sqrt(2))


def _estatisticas(valores, prefixo):
    if not valores:
        return {f"{prefixo}_media": None}
    multiplos = len(valores) > 1
    return {
        f"{prefixo}_media": statistics.mean(valores),
        f"{prefixo}_dp": statistics.stdev(valores) if multiplos else None,
        f"{prefixo}_ic95": _ic95(valores),
        f"{prefixo}_mediana": statistics.median(valores),
        f"{prefixo}_min": min(valores),
        f"{prefixo}_max": max(valores),
    }


def _salvar_csv(caminho, linhas):
    """CSV no padrão do Excel em português: separador ';' e vírgula decimal."""
    campos = []
    for linha in linhas:
        campos += [k for k in linha if k not in campos]
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow({k: (f"{v:.4f}".replace(".", ",") if isinstance(v, float) else v)
                               for k, v in linha.items()})


def consolidar_lote(execucoes, cenarios, estruturas):
    """Resumo por cenário/estrutura e comparações pareadas (mesma seed) entre estruturas."""
    indice = {(e["cenario"], e["estrutura"], e["seed"]): e for e in execucoes}
    resumo, comparacoes = [], []

    for nome in cenarios:
        seeds = sorted({e["seed"] for e in execucoes if e["cenario"] == nome})

        for estrutura in estruturas:
            grupo = [indice[(nome, estrutura, s)] for s in seeds if (nome, estrutura, s) in indice]
            concluidas = [e for e in grupo if e["concluiu"]]
            linha = {"cenario": nome, "estrutura": estrutura, "execucoes": len(grupo), "concluidas": len(concluidas)}
            linha.update(_estatisticas([e["tempo_conclusao"] for e in concluidas], "tempo_conclusao"))
            linha.update(_estatisticas([e["tempo_processamento"] for e in grupo], "tempo_processamento"))
            linha.update(_estatisticas([e["vazao_efetiva"] for e in concluidas], "vazao_efetiva"))
            linha.update(_estatisticas([e["perdas_enlace"] for e in grupo], "perdas_enlace"))
            resumo.append(linha)

        # cada estrutura é comparada com as anteriores da lista (ex.: SkipList x LinkedList,
        # HashTable x LinkedList, HashTable x SkipList), usando só as seeds em que as duas concluíram
        for i, referencia in enumerate(estruturas):
            for estrutura in estruturas[i + 1:]:
                pares = [(indice[(nome, estrutura, s)], indice[(nome, referencia, s)]) for s in seeds
                         if (nome, estrutura, s) in indice and (nome, referencia, s) in indice
                         and indice[(nome, estrutura, s)]["concluiu"] and indice[(nome, referencia, s)]["concluiu"]]
                if not pares:
                    continue
                ganho_tempo = [(b["tempo_conclusao"] - a["tempo_conclusao"]) / b["tempo_conclusao"] * 100 for a, b in pares]
                reducao_proc = [(b["tempo_processamento"] - a["tempo_processamento"]) / b["tempo_processamento"] * 100
                                for a, b in pares]
                diferencas = [b["tempo_conclusao"] - a["tempo_conclusao"] for a, b in pares]
                comparacoes.append({
                    "cenario": nome,
                    "estrutura": estrutura,
                    "referencia": referencia,
                    "pares": len(pares),
                    "ganho_tempo_media": statistics.mean(ganho_tempo),
                    "ganho_tempo_ic95": _ic95(ganho_tempo),
                    "ganho_tempo_min": min(ganho_tempo),
                    "ganho_tempo_max": max(ganho_tempo),
                    "reducao_processamento_media": statistics.mean(reducao_proc),
                    "reducao_processamento_ic95": _ic95(reducao_proc),
                    "seeds_mais_rapida": sum(1 for d in diferencas if d > 0),
                    "p_valor_tempo": _p_pareado(diferencas),
                })

    return resumo, comparacoes


def imprimir_lote(resumo, comparacoes):
    _titulo("RESUMO DO LOTE (média ± desvio padrão)")
    cab = (f"  {'Cenário':<10}{'Estrutura':<12}{'Execuções':>10}{'Tempo de conclusão':>28}"
           f"{'Tempo de processamento':>28}{'Vazão efetiva':>20}")
    print(cab)
    print("  " + "-" * (len(cab) - 2))

    def _media_dp(linha, prefixo, casas):
        media, dp = linha.get(f"{prefixo}_media"), linha.get(f"{prefixo}_dp")
        if media is None:
            return "-"
        return _num(media, casas) + (f" ± {_num(dp, casas)}" if dp is not None else "")

    for linha in resumo:
        execucoes = f"{linha['concluidas']}/{linha['execucoes']}"
        print(f"  {linha['cenario']:<10}{linha['estrutura']:<12}{execucoes:>10}"
              f"{_media_dp(linha, 'tempo_conclusao', 0):>28}{_media_dp(linha, 'tempo_processamento', 0):>28}"
              f"{_media_dp(linha, 'vazao_efetiva', 2):>20}")
    print("  Tempos em ut | vazão efetiva em pacotes a cada 1.000 ut | execuções = concluídas/total")

    if comparacoes:
        _titulo("COMPARAÇÕES PAREADAS (mesma seed)", "-")

        def _menor_maior(valor):
            return f"{_pct(abs(valor))} {'menor' if valor >= 0 else 'maior'}"

        for c in comparacoes:
            p = c["p_valor_tempo"]
            p_txt = "-" if p is None else ("< 0,001" if p < 0.001 else _num(p, 3))
            print(f"  {c['cenario']:<10}{c['estrutura']} x {c['referencia']}: "
                  f"tempo {_menor_maior(c['ganho_tempo_media'])} | "
                  f"processamento {_menor_maior(c['reducao_processamento_media'])} | "
                  f"mais rápida em {c['seeds_mais_rapida']}/{c['pares']} seeds | p = {p_txt}")
        print("  p = - quando há menos de duas seeds (não há variação para o teste).")


def executar_lote(cenarios, estruturas, seeds, pasta, workers=None):
    """
    Roda cada cenário para cada estrutura e cada seed, em processos paralelos, e grava em pasta:
      execucoes.jsonl          uma linha por execução, gravada ao terminar (permite retomar)
      execucoes.csv            todas as execuções, ordenadas
      resumo.csv               média, desvio padrão, IC 95%, mediana, mínimo e máximo
      comparacoes_pareadas.csv ganho de tempo, redução de processamento e p-valor (mesma seed)

    cenarios: dicionário {nome: cfg}, com cfg no mesmo formato de executar() (a SEED é ignorada).
    Se o lote for interrompido, rodar de novo com a mesma pasta continua de onde parou.
    Execuções gravadas com parâmetros diferentes (ex.: outro número de pacotes) não são
    reaproveitadas: rodam de novo. Se o código do simulador mudar, use outra pasta.
    """
    seeds = list(seeds)
    os.makedirs(pasta, exist_ok=True)
    caminho_jsonl = os.path.join(pasta, "execucoes.jsonl")
    assinaturas = {nome: _assinatura(cfg) for nome, cfg in cenarios.items()}

    def _mesma_config(e):
        return e.get("config") == assinaturas.get(e["cenario"])

    execucoes = []
    if os.path.exists(caminho_jsonl):
        with open(caminho_jsonl, encoding="utf-8") as f:
            execucoes = [json.loads(linha) for linha in f if linha.strip()]
    ignoradas = sum(1 for e in execucoes if e["cenario"] in cenarios and not _mesma_config(e))
    feitas = {(e["cenario"], e["estrutura"], e["seed"]) for e in execucoes if _mesma_config(e)}

    pendentes = [(nome, cfg, estrutura, seed)
                 for nome, cfg in cenarios.items() for estrutura in estruturas for seed in seeds
                 if (nome, estrutura, seed) not in feitas]
    workers = workers or max(1, (os.cpu_count() or 2) - 1)

    _titulo("LOTE")
    _linha("Cenários", ", ".join(cenarios))
    _linha("Estruturas", ", ".join(estruturas))
    _linha("Seeds", f"{seeds[0]} a {seeds[-1]} ({len(seeds)} por cenário e estrutura)" if seeds else "nenhuma")
    _linha("Execuções", f"{len(pendentes)} a rodar ({len(feitas)} já gravadas em {caminho_jsonl})")
    if ignoradas:
        _linha("Ignoradas", f"{ignoradas} execuções gravadas com outros parâmetros (não entram no resultado)")
    _linha("Processos em paralelo", str(workers))

    if pendentes:
        inicio = time.time()
        with ProcessPoolExecutor(max_workers=workers, initializer=silenciar_logs) as pool, \
                open(caminho_jsonl, "a", encoding="utf-8") as saida:
            futuros = [pool.submit(_simular_execucao, *job) for job in pendentes]
            for i, futuro in enumerate(as_completed(futuros), 1):
                e = futuro.result()
                saida.write(json.dumps(e, ensure_ascii=False) + "\n")
                saida.flush()
                execucoes.append(e)
                if i % 10 == 0 or i == len(pendentes):
                    decorrido = time.time() - inicio
                    restante = decorrido / i * (len(pendentes) - i)
                    print(f"  [{i}/{len(pendentes)}] {decorrido / 60:.1f} min decorridos, "
                          f"~{restante / 60:.1f} min restantes", flush=True)

    # considera só as execuções desta configuração e das seeds pedidas
    # (o jsonl pode ter execuções de lotes anteriores)
    seeds_pedidas = set(seeds)
    execucoes = [e for e in execucoes
                 if e["cenario"] in cenarios and _mesma_config(e)
                 and e["estrutura"] in estruturas and e["seed"] in seeds_pedidas]
    execucoes.sort(key=lambda e: (list(cenarios).index(e["cenario"]), estruturas.index(e["estrutura"]), e["seed"]))

    resumo, comparacoes = consolidar_lote(execucoes, list(cenarios), estruturas)
    _salvar_csv(os.path.join(pasta, "execucoes.csv"), execucoes)
    if resumo:
        _salvar_csv(os.path.join(pasta, "resumo.csv"), resumo)
    if comparacoes:
        _salvar_csv(os.path.join(pasta, "comparacoes_pareadas.csv"), comparacoes)

    imprimir_lote(resumo, comparacoes)
    print(f"\n  Arquivos gravados em: {os.path.abspath(pasta)}")
    return execucoes, resumo, comparacoes
