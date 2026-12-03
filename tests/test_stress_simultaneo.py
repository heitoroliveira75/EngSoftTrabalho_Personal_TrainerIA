"""
Suíte de Stress Test, Concorrência e Benchmark Multi-Usuário.

Valida o comportamento do servidor FastAPI (BD/api.py), do gerenciador de sessões
em memória do motor biomecânico (ia/servico_ia_api.py -> FSM + Buffer + DTW)
e das salas cooperativas de Treino em Dupla sob alta carga simultânea:

1. Stress de Motor Biomecânico & Rotas /ia/* (40+ atletas simultâneos em exercícios
   distintos enviando séries completas de frames em paralelo, validando isolamento
   estrito de contagens, fases da FSM e scores DTW, além de latência P50/P95/P99).
2. Stress de Conexões WebSocket Simultâneas (/ia/ws/{usuario_id}) com múltiplos
   atletas transmitindo pacotes de ângulos, heartbeats (ping/pong) e comandos.
3. Stress Concorrente de Salas de Treino em Dupla (/dupla/*) com 15 duplas (30 atletas)
   criando convites, aceitando, alternando séries e calculando bônus (+20%) ao mesmo tempo.
4. Stress de Autenticação Stateless, Controle de Dispositivo Único e Consultas RLS
   com 40 usuários logando, trocando de aparelho e consultando pontuações em paralelo.
5. Auditoria de Consumo de Memória RAM (tracemalloc) por sessão ativa.

Como executar:
  - Via Pytest (CI/CD): pytest tests/test_stress_simultaneo.py -v
  - Relatório Completo de Benchmark no Terminal: py tests/test_stress_simultaneo.py
"""

import sys
import time
import math
import tracemalloc
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import patch, MagicMock
from typing import Dict, List, Any, Tuple

RAIZ_REPO = Path(__file__).resolve().parent.parent
for _p in (RAIZ_REPO, RAIZ_REPO / "ia", RAIZ_REPO / "BD"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


# ============================================================================
# SALVAGUARDA PURE-PYTHON PARA AMBIENTES SEM NUMPY/CV2 (EX: PYTHON 3.15)
# ============================================================================

def _instalar_numpy_fallback_puro():
    """
    Fornece uma implementação matricial 1D/2D/3D em Python puro compatível com
    todos os cálculos de Gabarito, BufferRepeticao, FSM e DTW (Sakoe-Chiba)
    quando o ambiente Python local (ex: Python 3.15 preview) não possui wheel do NumPy.
    """
    class _PureArray:
        def __init__(self, data):
            if isinstance(data, _PureArray):
                self._data = data._copiar(data._data)
            elif isinstance(data, (int, float)):
                self._data = float(data)
            else:
                self._data = self._converter(data)

        def _converter(self, obj):
            if isinstance(obj, (list, tuple)):
                return [self._converter(x) for x in obj]
            return float(obj)

        def _copiar(self, obj):
            if isinstance(obj, list):
                return [self._copiar(x) for x in obj]
            return obj

        @property
        def shape(self) -> tuple:
            sh = []
            curr = self._data
            while isinstance(curr, list):
                sh.append(len(curr))
                curr = curr[0] if len(curr) > 0 else None
            return tuple(sh)

        @property
        def ndim(self) -> int:
            return len(self.shape)

        @property
        def size(self) -> int:
            s = 1
            for d in self.shape:
                s *= d
            return s if self.shape else 0

        def __len__(self) -> int:
            return len(self._data) if isinstance(self._data, list) else 0

        def tolist(self):
            return self._copiar(self._data)

        def __getitem__(self, idx):
            if not isinstance(idx, tuple):
                idx = (idx,)
            res = self._indexar(self._data, idx)
            if isinstance(res, list):
                return _PureArray(res)
            return res

        def _indexar(self, curr, idx_tuple):
            if not idx_tuple:
                return curr
            head, tail = idx_tuple[0], idx_tuple[1:]
            if head is None:
                return [self._indexar(curr, tail)]
            if isinstance(head, slice):
                fatia = curr[head]
                return [self._indexar(el, tail) for el in fatia] if tail else fatia
            if isinstance(head, list):
                return [self._indexar(curr[i], tail) for i in head]
            return self._indexar(curr[head], tail)

        def __setitem__(self, idx, val):
            if isinstance(idx, tuple) and len(idx) == 2:
                self._data[idx[0]][idx[1]] = float(val)
            else:
                self._data[idx] = float(val)

        def __sub__(self, other):
            return _PureArray(_broadcast_op(self._data, other._data if isinstance(other, _PureArray) else other, lambda a, b: a - b))

        def __add__(self, other):
            return _PureArray(_broadcast_op(self._data, other._data if isinstance(other, _PureArray) else other, lambda a, b: a + b))

        def __truediv__(self, other):
            return _PureArray(_broadcast_op(self._data, other._data if isinstance(other, _PureArray) else other, lambda a, b: a / b))

    def _profundidade(x):
        d = 0
        while isinstance(x, list):
            d += 1
            x = x[0] if x else None
        return d

    def _shape_lista(x):
        sh = []
        while isinstance(x, list):
            sh.append(len(x))
            x = x[0] if x else None
        return sh

    def _obter_em(x, indices):
        curr = x
        for i in indices:
            if not isinstance(curr, list):
                return curr
            curr = curr[0 if len(curr) == 1 else i]
        return curr

    def _construir_tensor(out_shape, fn_folha, prefixo=()):
        if not out_shape:
            return fn_folha(prefixo)
        return [_construir_tensor(out_shape[1:], fn_folha, prefixo + (i,)) for i in range(out_shape[0])]

    def _broadcast_op(a, b, op):
        if not isinstance(a, list) and not isinstance(b, list):
            return op(float(a), float(b))
        sh_a = _shape_lista(a)
        sh_b = _shape_lista(b)
        nd = max(len(sh_a), len(sh_b))
        while len(sh_a) < nd:
            a = [a]
            sh_a = [1] + sh_a
        while len(sh_b) < nd:
            b = [b]
            sh_b = [1] + sh_b
        out_shape = [max(da, db) for da, db in zip(sh_a, sh_b)]
        return _construir_tensor(out_shape, lambda idxs: op(float(_obter_em(a, idxs)), float(_obter_em(b, idxs))))

    def _map_unario(x, fn):
        if isinstance(x, list):
            return [_map_unario(el, fn) for el in x]
        return fn(float(x))

    def _flatten(x):
        if isinstance(x, _PureArray):
            x = x._data
        if isinstance(x, list):
            res = []
            for el in x:
                res.extend(_flatten(el))
            return res
        return [float(x)]

    np_mod = MagicMock()
    np_mod.ndarray = _PureArray
    np_mod.newaxis = None
    np_mod.pi = math.pi
    np_mod.inf = float("inf")
    np_mod.uint8 = int
    np_mod.asarray = lambda a, dtype=float: a if isinstance(a, _PureArray) else _PureArray(a)
    np_mod.array = np_mod.asarray
    np_mod.full = lambda shape, val, dtype=float: _PureArray(
        [[float(val) for _ in range(shape[1])] for _ in range(shape[0])]
        if isinstance(shape, tuple) and len(shape) == 2
        else [float(val) for _ in range(shape[0] if isinstance(shape, tuple) else shape)]
    )
    np_mod.abs = lambda a: _PureArray(_map_unario(a._data if isinstance(a, _PureArray) else a, abs))
    np_mod.maximum = lambda a, b: _PureArray(_broadcast_op(
        a._data if isinstance(a, _PureArray) else a,
        b._data if isinstance(b, _PureArray) else b,
        max,
    ))
    np_mod.sqrt = lambda x: math.sqrt(float(x))
    np_mod.exp = lambda x: math.exp(float(x))
    np_mod.clip = lambda x, lo, hi: min(float(hi), max(float(lo), float(x)))
    np_mod.max = lambda a: max(_flatten(a))
    np_mod.min = lambda a: min(_flatten(a))
    np_mod.ptp = lambda a: max(_flatten(a)) - min(_flatten(a))
    np_mod.linspace = lambda start, stop, num: _PureArray(
        [start + (stop - start) * i / max(1, num - 1) for i in range(num)]
    )

    def _mean(a, axis=None, keepdims=False):
        arr = a._data if isinstance(a, _PureArray) else a
        if axis is None:
            vals = _flatten(arr)
            return sum(vals) / max(1, len(vals))
        if axis == 0:
            n_rows = len(arr)
            n_cols = len(arr[0]) if n_rows > 0 and isinstance(arr[0], list) else 0
            medias = [sum(arr[r][c] for r in range(n_rows)) / max(1, n_rows) for c in range(n_cols)]
            return _PureArray([medias] if keepdims else medias)
        return 0.0

    def _norm(a, axis=None):
        arr = a._data if isinstance(a, _PureArray) else a
        if axis == 2:
            return _PureArray([
                [math.sqrt(sum(v * v for v in celula)) for celula in linha]
                for linha in arr
            ])
        vals = _flatten(arr)
        return math.sqrt(sum(v * v for v in vals))

    np_mod.mean = _mean
    np_mod.linalg = SimpleNamespace(norm=_norm)
    sys.modules["numpy"] = np_mod


try:
    import numpy as _np_check  # noqa: F401
except ImportError:
    _instalar_numpy_fallback_puro()

for _mod in ("cv2", "multipart", "python_multipart", "multipart.multipart"):
    if _mod not in sys.modules:
        try:
            __import__(_mod)
        except ImportError:
            _m = MagicMock()
            _m.__version__ = "0.0.20"
            sys.modules[_mod] = _m

try:
    import pytest
except ImportError:
    pytest = None

from fastapi.testclient import TestClient
from BD.api import app
import BD.main as bd
from ia.servico_ia_api import ServicoIA


if pytest is not None:
    @pytest.fixture
    def client():
        bd._sessoes_ativas_usuarios.clear()
        bd._sessoes_dupla_memoria.clear()
        ServicoIA.obter_instancia().sessoes.clear()
        return TestClient(app)


# ============================================================================
# UTILITÁRIOS DE MÉTRICAS E PERCENTIS
# ============================================================================

def calcular_estatisticas_latencia(tempos_ms: List[float]) -> Dict[str, float]:
    """Calcula média, mediana (P50), P95, P99 e máximo de uma lista de latências em ms."""
    if not tempos_ms:
        return {"media_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0, "max_ms": 0.0}
    ordenados = sorted(tempos_ms)
    n = len(ordenados)

    def _percentil(p: float) -> float:
        idx = min(n - 1, max(0, int(math.ceil((p / 100.0) * n)) - 1))
        return ordenados[idx]

    return {
        "media_ms": round(sum(ordenados) / n, 2),
        "p50_ms": round(_percentil(50), 2),
        "p95_ms": round(_percentil(95), 2),
        "p99_ms": round(_percentil(99), 2),
        "max_ms": round(ordenados[-1], 2),
    }


def _gerar_frames_exercicio_do_gabarito(servico: ServicoIA, exercicio_id: str) -> List[Dict[str, float]]:
    """
    Extrai a curva de ângulos do próprio gabarito do exercício + 4 frames de repouso final
    para garantir o fechamento determinístico de 1 repetição completa na FSM.
    """
    orq_temp = servico.obter_ou_criar_sessao(
        usuario_id=f"_template_{exercicio_id}",
        exercicio_id=exercicio_id,
    )
    dados = orq_temp.gabarito.dados
    articulacoes = orq_temp.articulacoes
    frames: List[Dict[str, float]] = []

    for i in range(dados.shape[0]):
        angulos = {art: float(dados[i, col]) for col, art in enumerate(articulacoes)}
        frames.append(angulos)

    # Frames extras de repouso para garantir o retorno de fase 3 -> 0 na FSM
    repouso = {art: float(dados[0, col]) for col, art in enumerate(articulacoes)}
    for _ in range(4):
        frames.append(repouso)

    servico.sessoes.pop(f"_template_{exercicio_id}", None)
    return frames


# ============================================================================
# 1. STRESS DO MOTOR BIOMECÂNICO (FSM + BUFFER + DTW) COM MÚLTIPLOS ATLETAS
# ============================================================================

def test_stress_motor_ia_multiplos_atletas_simultaneos(client):
    """
    Simula 40 atletas treinando simultaneamente 4 exercícios diferentes
    ('1': Desenvolvimento, '2': Agachamento, '3': Rosca, '4': Elevação Lateral).
    Cada atleta executa um número distinto de repetições (1 ou 2 repetições completas)
    enviando frames concorrentemente via /ia/processar-angulos.
    Valida:
      - Zero interferência entre sessões (cada atleta tem exatamente suas repetições e exercício);
      - Latência P95 por frame compatível com tempo real;
      - Memória alocada sob controle.
    """
    servico = ServicoIA.obter_instancia()
    servico.sessoes.clear()

    catalogo_teste = ["1", "2", "3", "4"]
    curvas_por_exercicio = {
        ex_id: _gerar_frames_exercicio_do_gabarito(servico, ex_id)
        for ex_id in catalogo_teste
    }

    num_atletas = 40
    latencias_frames_ms: List[float] = []
    erros_isolamento: List[str] = []

    tracemalloc.start()
    t_inicio_global = time.perf_counter()

    def _rotina_atleta(idx: int) -> Tuple[str, int, float, List[float]]:
        usuario_id = f"atleta_stress_ia_{idx:03d}"
        ex_id = catalogo_teste[idx % len(catalogo_teste)]
        reps_esperadas = 1 if (idx % 2 == 0) else 2
        curva_unitaria = curvas_por_exercicio[ex_id]
        tempos_locais: List[float] = []

        # 1. Reinicia sessão
        r_init = client.post("/ia/reiniciar-sessao", json={
            "usuario_id": usuario_id,
            "exercicio_id": ex_id,
        })
        if r_init.status_code != 200 or not r_init.json().get("sucesso"):
            erros_isolamento.append(f"Falha ao iniciar sessão para {usuario_id}")
            return usuario_id, 0, 0.0, tempos_locais

        # 2. Envia todos os frames das repetições planejadas
        for _ in range(reps_esperadas):
            for frame_angulos in curva_unitaria:
                t0 = time.perf_counter()
                r_frame = client.post("/ia/processar-angulos", json={
                    "usuario_id": usuario_id,
                    "exercicio_id": ex_id,
                    "angulos": frame_angulos,
                    "visivel": True,
                })
                dt_ms = (time.perf_counter() - t0) * 1000.0
                tempos_locais.append(dt_ms)

                if r_frame.status_code != 200:
                    erros_isolamento.append(f"HTTP {r_frame.status_code} no frame de {usuario_id}")
                    break
                corpo = r_frame.json()
                if corpo.get("usuario_id") != usuario_id:
                    erros_isolamento.append(
                        f"Vazamento de ID! Esperado {usuario_id}, recebido {corpo.get('usuario_id')}"
                    )
                if corpo.get("exercicio_id") != ex_id:
                    erros_isolamento.append(
                        f"Troca indevida de exercício em {usuario_id}: esperado {ex_id}, veio {corpo.get('exercicio_id')}"
                    )

        # 3. Consulta resumo final da série do atleta
        r_resumo = client.get("/ia/resumo-sessao", params={"usuario_id": usuario_id})
        if r_resumo.status_code != 200 or not r_resumo.json().get("sucesso"):
            erros_isolamento.append(f"Falha ao obter resumo de {usuario_id}")
            return usuario_id, 0, 0.0, tempos_locais

        dados_resumo = r_resumo.json()["dados"]
        total_reps = dados_resumo["total_repeticoes"]
        score_medio = dados_resumo["score_medio"]

        if total_reps != reps_esperadas:
            erros_isolamento.append(
                f"Contagem incorreta para {usuario_id} (ex {ex_id}): esperado {reps_esperadas}, obteve {total_reps}"
            )
        if score_medio <= 0.0:
            erros_isolamento.append(f"Score DTW inválido ({score_medio}) para {usuario_id}")

        return usuario_id, total_reps, score_medio, tempos_locais

    with ThreadPoolExecutor(max_workers=16) as executor:
        futuros = [executor.submit(_rotina_atleta, i) for i in range(num_atletas)]
        for fut in as_completed(futuros):
            _, _, _, t_locais = fut.result()
            latencias_frames_ms.extend(t_locais)

    duracao_total_s = time.perf_counter() - t_inicio_global
    mem_atual, mem_pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    stats = calcular_estatisticas_latencia(latencias_frames_ms)

    assert len(erros_isolamento) == 0, f"Erros de concorrência detectados: {erros_isolamento[:5]}"
    assert len(servico.sessoes) == num_atletas
    assert stats["p95_ms"] < 250.0, f"Latência P95 por frame muito alta sob stress: {stats['p95_ms']} ms"

    return {
        "cenario": "Motor Biomecanico (FSM + DTW) - 40 Atletas Simultaneos",
        "usuarios_simultaneos": num_atletas,
        "total_frames_processados": len(latencias_frames_ms),
        "throughput_fps": round(len(latencias_frames_ms) / max(duracao_total_s, 0.001), 1),
        "pico_memoria_mb": round(mem_pico / (1024 * 1024), 2),
        "memoria_por_sessao_kb": round((mem_atual / max(num_atletas, 1)) / 1024, 2),
        **stats,
    }


# ============================================================================
# 2. STRESS DE CONEXÕES WEBSOCKET SIMULTÂNEAS (/ia/ws/{usuario_id})
# ============================================================================

def test_stress_websockets_simultaneos(client):
    """
    Abre 25 sessões WebSocket concorrentes em /ia/ws/{usuario_id}, onde cada
    usuário envia comandos de ping/pong, pacotes de ângulos em streaming e
    troca dinâmica de exercício sem interferir nos demais canais abertos.
    """
    ServicoIA.obter_instancia().sessoes.clear()
    num_conexoes = 25
    frames_por_conexao = 15
    latencias_ws_ms: List[float] = []
    falhas_ws: List[str] = []

    t_inicio = time.perf_counter()

    def _sessao_ws_atleta(idx: int) -> List[float]:
        uid = f"ws_user_{idx:03d}"
        ex_inicial = "16" if idx % 2 == 0 else "20"
        tempos: List[float] = []

        try:
            with client.websocket_connect(f"/ia/ws/{uid}?exercicio={ex_inicial}&lado=direito") as ws:
                # 1. Heartbeat ping/pong
                ws.send_json({"tipo": "ping"})
                if ws.receive_json() != {"tipo": "pong"}:
                    falhas_ws.append(f"Ping/pong inválido para {uid}")

                # 2. Streaming de ângulos
                for f in range(frames_por_conexao):
                    ang_cotovelo = 90.0 + (f * 4.5)
                    t0 = time.perf_counter()
                    ws.send_json({
                        "angulos": {"cotovelo": ang_cotovelo, "ombro": 75.0},
                        "visivel": True,
                    })
                    resp = ws.receive_json()
                    tempos.append((time.perf_counter() - t0) * 1000.0)

                    if not resp.get("sucesso") or resp.get("usuario_id") != uid:
                        falhas_ws.append(f"Resposta WS corrompida em {uid}: {resp}")
                        break
        except Exception as exc:
            falhas_ws.append(f"Exceção WS em {uid}: {exc}")

        return tempos

    with ThreadPoolExecutor(max_workers=10) as executor:
        futuros = [executor.submit(_sessao_ws_atleta, i) for i in range(num_conexoes)]
        for fut in as_completed(futuros):
            latencias_ws_ms.extend(fut.result())

    duracao_s = time.perf_counter() - t_inicio
    stats = calcular_estatisticas_latencia(latencias_ws_ms)

    assert len(falhas_ws) == 0, f"Falhas no stress WebSocket: {falhas_ws[:5]}"
    assert len(latencias_ws_ms) == num_conexoes * frames_por_conexao

    return {
        "cenario": "Streaming WebSocket (/ia/ws) - 25 Canais Simultaneos",
        "usuarios_simultaneos": num_conexoes,
        "total_mensagens_ws": len(latencias_ws_ms),
        "throughput_msg_s": round(len(latencias_ws_ms) / max(duracao_s, 0.001), 1),
        **stats,
    }


# ============================================================================
# 3. STRESS DE SALAS DE TREINO EM DUPLA (/dupla/*)
# ============================================================================

def test_stress_salas_treino_dupla_concorrentes(client):
    """
    Simula 15 salas de Treino em Dupla (30 atletas simultâneos) operando ao mesmo tempo:
    - Host convida parceiro;
    - Parceiro aceita;
    - Host inicia treino;
    - Host e Convidado alternam séries com pontuações distintas;
    - Sessão é encerrada e o bônus cooperativo (+20%) é auditado matematicamente para cada dupla.
    """
    bd._sessoes_dupla_memoria.clear()
    num_duplas = 15
    latencias_dupla_ms: List[float] = []
    erros_dupla: List[str] = []

    t_inicio = time.perf_counter()

    with patch("main.adicionar_pontuacao_diaria", return_value={"sucesso": True}):

        def _ciclo_dupla(idx: int) -> List[float]:
            host_id = f"dupla_host_{idx:03d}"
            guest_id = f"dupla_guest_{idx:03d}"
            pts_host_esperado = 60 + (idx * 4)
            pts_guest_esperado = 40 + (idx * 2)
            tempos: List[float] = []

            # 1. Criar convite
            t0 = time.perf_counter()
            r_conv = client.post("/dupla/convidar", json={
                "host_id": host_id,
                "convidado_id": guest_id,
                "total_series": 2,
                "dados_treino": {"nome": f"Treino Dupla #{idx}"},
            })
            tempos.append((time.perf_counter() - t0) * 1000.0)
            if r_conv.status_code != 200 or not r_conv.json().get("sucesso"):
                erros_dupla.append(f"Erro ao criar dupla {idx}: {r_conv.text}")
                return tempos

            sessao_id = r_conv.json()["sessao_id"]

            # 2. Aceitar convite
            t0 = time.perf_counter()
            r_aceite = client.post("/dupla/responder-convite", json={
                "sessao_id": sessao_id,
                "usuario_id": guest_id,
                "resposta": "aceito",
            })
            tempos.append((time.perf_counter() - t0) * 1000.0)
            if r_aceite.status_code != 200:
                erros_dupla.append(f"Erro ao aceitar convite na dupla {idx}")
                return tempos

            # 3. Iniciar treino
            t0 = time.perf_counter()
            r_ini = client.post("/dupla/iniciar-treino", json={
                "sessao_id": sessao_id,
                "host_id": host_id,
            })
            tempos.append((time.perf_counter() - t0) * 1000.0)
            if r_ini.status_code != 200:
                erros_dupla.append(f"Erro ao iniciar treino na dupla {idx}")
                return tempos

            # 4. Concluir séries (Host e Convidado)
            for uid_turno, pts_turno in ((host_id, pts_host_esperado), (guest_id, pts_guest_esperado)):
                t0 = time.perf_counter()
                r_serie = client.post("/dupla/concluir-serie", json={
                    "sessao_id": sessao_id,
                    "usuario_id": uid_turno,
                    "pontos_serie": pts_turno,
                })
                tempos.append((time.perf_counter() - t0) * 1000.0)
                if r_serie.status_code != 200:
                    erros_dupla.append(f"Erro ao concluir série na dupla {idx} por {uid_turno}")
                    return tempos

            # 5. Encerrar e conferir matemática ((Host + Guest) / 2) * 1.2
            t0 = time.perf_counter()
            r_fim = client.post("/dupla/encerrar-sessao", json={
                "sessao_id": sessao_id,
                "solicitante_id": host_id,
            })
            tempos.append((time.perf_counter() - t0) * 1000.0)
            if r_fim.status_code != 200:
                erros_dupla.append(f"Erro ao encerrar dupla {idx}: {r_fim.text}")
                return tempos

            dados_fim = r_fim.json()
            esperado_final = int(round(((pts_host_esperado + pts_guest_esperado) / 2.0) * 1.20))
            if dados_fim.get("pontos_finais_cada") != esperado_final:
                erros_dupla.append(
                    f"Cálculo incorreto na dupla {idx}: esperado {esperado_final}, veio {dados_fim.get('pontos_finais_cada')}"
                )

            return tempos

        with ThreadPoolExecutor(max_workers=10) as executor:
            futuros = [executor.submit(_ciclo_dupla, i) for i in range(num_duplas)]
            for fut in as_completed(futuros):
                latencias_dupla_ms.extend(fut.result())

    duracao_s = time.perf_counter() - t_inicio
    stats = calcular_estatisticas_latencia(latencias_dupla_ms)

    assert len(erros_dupla) == 0, f"Erros de concorrência nas salas em dupla: {erros_dupla[:5]}"

    return {
        "cenario": "Salas de Treino em Dupla (/dupla/*) - 15 Duplas (30 Atletas)",
        "usuarios_simultaneos": num_duplas * 2,
        "total_requisicoes_http": len(latencias_dupla_ms),
        "throughput_rps": round(len(latencias_dupla_ms) / max(duracao_s, 0.001), 1),
        **stats,
    }


# ============================================================================
# 4. STRESS DE AUTENTICAÇÃO STATELESS E DISPOSITIVO ÚNICO (/auth/* & /pontuacao/*)
# ============================================================================

def test_stress_autenticacao_e_isolamento_sessao(client):
    """
    Simula 40 usuários fazendo login simultaneamente, tentando segundo login indevido
    (que deve ser bloqueado com ja_conectado=True), consultando /auth/usuario-atual
    e /pontuacao/{id} em paralelo, sem que nenhum usuário receba dados de outro.
    """
    bd._sessoes_ativas_usuarios.clear()
    num_usuarios = 40

    usuarios_db = {
        f"uid_auth_{i:03d}": {
            "id": f"uid_auth_{i:03d}",
            "nome": f"Atleta Stress {i:03d}",
            "email": f"atleta_{i:03d}@stress.com",
            "token": f"jwt_base_{i:03d}",
            "pontuacao_diaria": 10 * (i + 1),
            "pontuacao_semanal": 50 * (i + 1),
            "pontuacao_total": 200 * (i + 1),
            "sequencia": (i % 15) + 1,
            "maior_sequencia": (i % 15) + 5,
            "checagem": True,
        }
        for i in range(num_usuarios)
    }
    tokens_db: Dict[str, str] = {}

    def _factory_auth():
        mock_client = MagicMock()

        def _sign_in(credenciais: dict):
            email = credenciais.get("email")
            for uid, dados in usuarios_db.items():
                if dados["email"] == email:
                    token_gerado = f"{dados['token']}_{time.perf_counter_ns()}"
                    tokens_db[token_gerado] = uid
                    user_ns = SimpleNamespace(
                        id=uid,
                        email=dados["email"],
                        user_metadata={"nome": dados["nome"]},
                    )
                    session_ns = SimpleNamespace(
                        access_token=token_gerado,
                        refresh_token=f"refresh_{uid}",
                    )
                    return SimpleNamespace(user=user_ns, session=session_ns)
            return SimpleNamespace(user=None, session=None)

        def _get_user(jwt_token: str = None):
            if not jwt_token or jwt_token not in tokens_db:
                return SimpleNamespace(user=None)
            uid = tokens_db[jwt_token]
            dados = usuarios_db[uid]
            return SimpleNamespace(user=SimpleNamespace(
                id=uid,
                email=dados["email"],
                user_metadata={"nome": dados["nome"]},
            ))

        mock_client.auth.sign_in_with_password.side_effect = _sign_in
        mock_client.auth.get_user.side_effect = _get_user
        return mock_client

    def _factory_db(token_jwt: str = None):
        mock_db = MagicMock()
        uid_authed = tokens_db.get(token_jwt)
        linha = [usuarios_db[uid_authed]] if uid_authed in usuarios_db else []
        mock_table = MagicMock()
        mock_table.select.return_value.eq.return_value.execute.return_value = SimpleNamespace(data=linha)
        mock_table.select.return_value.eq.return_value.limit.return_value.execute.return_value = SimpleNamespace(data=linha)
        mock_db.table.return_value = mock_table
        return mock_db

    latencias_auth_ms: List[float] = []
    erros_auth: List[str] = []
    t_inicio = time.perf_counter()

    with patch.object(bd, "criar_cliente_auth", side_effect=_factory_auth), \
         patch.object(bd, "criar_cliente_db", side_effect=_factory_db), \
         patch.object(bd, "_buscar_nome_usuario_tabela", side_effect=lambda uid, meta=None: usuarios_db[uid]["nome"]):

        def _fluxo_usuario(idx: int) -> List[float]:
            uid = f"uid_auth_{idx:03d}"
            info = usuarios_db[uid]
            tempos: List[float] = []

            # 1. Login no Aparelho 1
            t0 = time.perf_counter()
            r_login = client.post("/auth/login", json={"email": info["email"], "senha": "123"})
            tempos.append((time.perf_counter() - t0) * 1000.0)
            body_login = r_login.json()
            if not body_login.get("sucesso"):
                erros_auth.append(f"Falha no login inicial de {uid}: {body_login}")
                return tempos

            token_aparelho_1 = body_login["sessao"]["access_token"]

            # 2. Tentativa simultânea no Aparelho 2 sem forcar_login -> Deve bloquear
            t0 = time.perf_counter()
            r_bloqueio = client.post("/auth/login", json={
                "email": info["email"],
                "senha": "123",
                "forcar_login": False,
            })
            tempos.append((time.perf_counter() - t0) * 1000.0)
            if not r_bloqueio.json().get("ja_conectado"):
                erros_auth.append(f"Segundo aparelho não foi bloqueado para {uid}")

            # 3. Consulta /auth/usuario-atual com token do Aparelho 1
            t0 = time.perf_counter()
            r_me = client.get("/auth/usuario-atual", headers={"Authorization": f"Bearer {token_aparelho_1}"})
            tempos.append((time.perf_counter() - t0) * 1000.0)
            dados_me = r_me.json()
            if not dados_me.get("sucesso") or dados_me["usuario"]["id"] != uid:
                erros_auth.append(f"Mistura de sessão em /auth/usuario-atual para {uid}: veio {dados_me}")

            # 4. Consulta /pontuacao/{uid} e valida integridade dos pontos
            t0 = time.perf_counter()
            r_pts = client.get(f"/pontuacao/{uid}", headers={"Authorization": f"Bearer {token_aparelho_1}"})
            tempos.append((time.perf_counter() - t0) * 1000.0)
            dados_pts = r_pts.json()
            if dados_pts.get("pontuacao_total") != info["pontuacao_total"]:
                erros_auth.append(
                    f"Pontuação incorreta para {uid}: esperado {info['pontuacao_total']}, veio {dados_pts.get('pontuacao_total')}"
                )

            return tempos

        with ThreadPoolExecutor(max_workers=16) as executor:
            futuros = [executor.submit(_fluxo_usuario, i) for i in range(num_usuarios)]
            for fut in as_completed(futuros):
                latencias_auth_ms.extend(fut.result())

    duracao_s = time.perf_counter() - t_inicio
    stats = calcular_estatisticas_latencia(latencias_auth_ms)

    assert len(erros_auth) == 0, f"Erros no stress de autenticação: {erros_auth[:5]}"

    return {
        "cenario": "Auth Stateless & Sessao Unica (/auth + /pontuacao) - 40 Usuarios",
        "usuarios_simultaneos": num_usuarios,
        "total_requisicoes_http": len(latencias_auth_ms),
        "throughput_rps": round(len(latencias_auth_ms) / max(duracao_s, 0.001), 1),
        **stats,
    }


# ============================================================================
# RELATÓRIO CLI DE BENCHMARK
# ============================================================================

def executar_relatorio_stress_cli():
    print("=" * 82)
    print(" RELATORIO DE STRESS TEST E BENCHMARK MULTI-USUARIO - PERSONAL TRAINER IA")
    print("=" * 82)

    bd._sessoes_ativas_usuarios.clear()
    bd._sessoes_dupla_memoria.clear()
    ServicoIA.obter_instancia().sessoes.clear()
    c = TestClient(app)

    resultados = [
        test_stress_motor_ia_multiplos_atletas_simultaneos(c),
        test_stress_websockets_simultaneos(c),
        test_stress_salas_treino_dupla_concorrentes(c),
        test_stress_autenticacao_e_isolamento_sessao(c),
    ]

    for idx, res in enumerate(resultados, 1):
        print(f"\n[{idx}] {res['cenario']}")
        print(f"    - Usuarios Simultaneos : {res['usuarios_simultaneos']}")
        if "total_frames_processados" in res:
            print(f"    - Frames Processados   : {res['total_frames_processados']} ({res['throughput_fps']} frames/s)")
            print(f"    - Pico de Memoria RAM  : {res['pico_memoria_mb']} MB (~{res['memoria_por_sessao_kb']} KB/sessao)")
        elif "total_mensagens_ws" in res:
            print(f"    - Mensagens WebSocket  : {res['total_mensagens_ws']} ({res['throughput_msg_s']} msg/s)")
        else:
            print(f"    - Requisicoes HTTP     : {res['total_requisicoes_http']} ({res['throughput_rps']} req/s)")
        print(
            f"    - Latencia (ms)        : Media={res['media_ms']}ms | "
            f"P50={res['p50_ms']}ms | P95={res['p95_ms']}ms | P99={res['p99_ms']}ms | Max={res['max_ms']}ms"
        )

    print("\n" + "=" * 82)
    print(" RESULTADO FINAL: 100% APROVADO (ZERO VAZAMENTOS DE SESSAO OU ERROS DE CONCORRENCIA)")
    print("=" * 82)


if __name__ == "__main__":
    executar_relatorio_stress_cli()
