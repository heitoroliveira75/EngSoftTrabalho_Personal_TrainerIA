# Contextualização Técnica e Arquitetural — Branch `IA` (Estimação de Pose e Avaliação de Exercícios)

> **Propósito deste documento:** Permitir que qualquer agente de IA ou desenvolvedor recupere imediatamente 100% do contexto técnico, arquitetural e histórico da frente de **Inteligência Artificial e Visão Computacional** do projeto **Personal Trainer IA**.
>
> **Última atualização:** 2026-12-02 (branch `IA`; 23 exercícios catalogados, incluindo Supino Inclinado com Halteres e `PuxadaFrontal` aguardando gabarito; 137 testes de pipeline + 13 testes de API/serviço = 150 testes totais aprovados)

---

## 1. Visão Geral do Projeto e Escopo da Branch `IA`

O projeto **Personal Trainer IA** tem como objetivo auxiliar usuários na execução correta de exercícios físicos por meio de visão computacional, fornecendo contagem automática de repetições, detecção de erros posturais em tempo real e avaliação quantitativa da qualidade biomecânica do movimento.

Enquanto outras branches do repositório tratam de interface mobile/multiplataforma (Flutter), banco de dados e autenticação, a **branch `IA`** concentra todo o motor de **Estimação de Pose Humana (Human Pose Estimation)** e **Classificação/Avaliação Biomecânica de Exercícios** desenvolvido em **Python**.

### Abordagem Técnica Atual (Arquitetura Híbrida: FSM + DTW)

O sistema utiliza uma arquitetura híbrida em dois níveis complementares sobre os *landmarks* extraídos pelo **MediaPipe Pose Landmarker**:

1. **Avaliação Instantânea e Segmentação via Máquina de Estados Finitos (FSM):**
   - Opera **frame a frame** ($O(1)$ por fotograma).
   - Identifica em qual fase biomecânica o aluno está (`0: Repouso`, `1: Concêntrica/Excêntrica Inicial`, `2: Pico/Fundo`, `3: Retorno`).
   - Conta repetições completas ao detectar o ciclo `0 -> 1 -> 2 -> 3 -> 0`.
   - **Debounce de Persistência Postural (`FRAMES_PERSISTENCIA_ERRO = 3`):** Filtra ruídos de alta frequência do MediaPipe (espasmos de 1 frame), registrando erros contínuos (ex.: `OMBRO_CAIDO`, `TRONCO_MUITO_INCLINADO`, `OMBRO_INSTAVEL`) apenas após sustentação mínima, enquanto erros críticos estruturais de transição permanecem imediatos.
   - **Monitoramento Universal de Simetria Bilateral:** Para exercícios com flag `"bilateral": True`, avalia a concordância angular entre os membros direito e esquerdo, emitindo o alerta `ASSIMETRIA_BILATERAL` caso a discrepância ultrapasse $20.0^\circ$.
   - Emite **alertas posturais imediatos** baseados em regras geométricas e transições anômalas (ex.: `REPETICAO_INCOMPLETA` quando o usuário interrompe a fase `1` e vai direto para a `3` sem atingir o pico `2`; `DESCIDA_EXCESSIVA`, `OMBRO_CAIDO`, `TRONCO_MUITO_INCLINADO`, `OMBRO_INSTAVEL`).

2. **Avaliação Global de Trajetória via Dynamic Time Warping (DTW):**
   - Opera **ao término de cada repetição completa**, recortada pelo `BufferRepeticao`.
   - **Alinhamento de Linha de Base (Baseline Normalization):** Subtrai a postura estática de repouso ($\Delta\theta[t] = \theta[t] - \text{baseline}$), avaliando a qualidade dinâmica da curva motora e neutralizando variações anatômicas do biotipo ou rotação de câmera.
   - **Deadzone Fisiológica ($\text{deadzone} = 4.0^\circ$):** Pequenas discrepâncias fisiológicas menores que a deadzone contam com custo zero, refletindo a variabilidade motora humana natural.
   - **Normalização por Dimensionalidade ($\sqrt{D}$):** A distância acumulada é dividida por $\sqrt{D}$ (onde $D$ é o número de articulações monitoradas), garantindo justiça métrica entre exercícios bi e uniarticulares.
   - Como o DTW realiza alinhamento elástico não-linear no tempo, ele avalia a qualidade da trajetória angular **independentemente da velocidade/cadência** do aluno.
   - Produz um **Score de Similaridade Técnica** ($0\%$ a $100\%$) via decaimento exponencial calibrado ($\tau = 20.0^\circ$):
     $$\text{Score} = 100 \cdot \exp\left(-\frac{d_{\text{norm}}}{\tau}\right)$$
     onde $d_{\text{norm}}$ é a distância euclidiana normalizada dividida pelo comprimento do *warping path* e $\tau = 20.0^\circ$.
   - Calcula o **desvio médio absoluto em graus por articulação** ao longo do caminho ótimo alinhado (preservando desvios reais sem a subtração de baseline no relatório pedagógico), apontando qual articulação mais divergiu do padrão ouro.

---

## 2. Fluxo Arquitetural do Pipeline

```mermaid
flowchart TD
    subgraph Entrada["1. Captura de Vídeo e Pose"]
        A1["Webcam ao Vivo (app_tempo_real.py)"] --> B["MediaPipe PoseLandmarker (.task)"]
        A2["Vídeo Gravado .mp4 (extrator_video.py)"] --> B
    end

    subgraph Features["2. Extração Geométrica"]
        B -->|"33 Landmarks (x, y, z, visibility)"| C["calculo_angulos.py\nextrair_angulos_exercicio()"]
        C -->|"Dict de Ângulos (graus) + Deltas + Flag Visibilidade"| D["buffer_repeticao.py\nBufferRepeticao.processar_frame()"]
    end

    subgraph Dominio["3. Avaliação Biomecânica Híbrida"]
        D <-->|"Transição de Fases (0,1,2,3)\ne Regras Posturais"| E["exercicios_fsm.py\nExercicioBaseFSM (Ombro, Agachamento, Rosca)"]
        E -->|"Erro Imediato (se houver)"| F1["Feedback Instantâneo (HUD / Alerta)"]
        D -->|"Ao fechar ciclo (Rep concluída):\nMatriz (N x D)"| G["dtw_evaluator.py\nAlinhamento Temporal DTW"]
        H["gabarito.py\nGabaritoExercicio (.json)"] -->|"Matriz Referência (M x D)"| G
    end

    subgraph Saida["4. Veredito e Feedback"]
        G -->|"Score (0-100%) + Desvio por Articulação"| F2["Veredito Pós-Repetição\n(HUD Tempo Real ou Relatório CLI)"]
    end
```

---

## 3. Mapeamento Completo e Taxonomia dos Arquivos do Repositório

> [!IMPORTANT]
> **Portabilidade Multiplataforma & Caminhos Relativos:**
> O desenvolvimento deste projeto é compartilhado entre diferentes máquinas e sistemas operacionais (Windows, Linux, macOS). **Todos os arquivos, imports e referências devem ser manipulados estritamente através de caminhos relativos à raiz do repositório** (ex.: `./calculo_angulos.py`, `tests/test_pipeline_pontuacao.py`). Nunca utilize caminhos absolutos locais de sistema de arquivos.

### 3.1. Núcleo em Desenvolvimento Ativo (Sprint `US-01` Concluída)

Estes arquivos compõem a frente de trabalho imediata da branch, homologada por testes automatizados e evolução direta de contratos:

| Arquivo Relativo | Responsabilidade Principal | Classes / Funções-Chave | Status Atual |
| :--- | :--- | :--- | :--- |
| [`./calculo_angulos.py`](./calculo_angulos.py) | Cálculo vetorial 2D de ângulos articulares em $[0^\circ, 180^\circ]$, checagem de visibilidade de marcos e **cálculo de deltas angulares com âncora de ruído** (`calcular_deltas_angulares`), eliminando a perda de detecção em cadências lentas. | `MAPA_ARTICULACOES`, `calcular_angulo()`, `extrair_angulos_exercicio()`, `calcular_deltas_angulares()` | **Concluído na `TASK-02`** |
| [`./exercicios_fsm.py`](./exercicios_fsm.py) | Máquinas de Estados Finitos com **acumulador de erros por repetição** (`consumir_erros_repeticao`), penalidades por exercício (`PENALIDADES_ERRO`), checagens sem mascaramento e catálogo extensível (`obter_config_exercicio`). | `ExercicioBaseFSM`, `DesenvolvimentoOmbro`, `Agachamento`, `RoscaBiceps`, `CATALOGO_EXERCICIOS`, `obter_config_exercicio()` | **Concluído na `TASK-03`** |
| [`./dtw_evaluator.py`](./dtw_evaluator.py) | Motor único de alinhamento temporal multivariado vetorizado via NumPy 3D *broadcasting*, restrição dinâmica de Sakoe-Chiba, tolerância $\tau$ e contrato `@dataclass DTWResult` com suporte a tupla e degradação graciosa. | `DTWComparator`, `DTWResult`, `DTW` | **Concluído na `TASK-04`** |
| [`./buffer_repeticao.py`](./buffer_repeticao.py) | Acumulador de fotogramas e segmentador canônico de repetições com cálculo automático de deltas com âncora de ruído e interface polimórfica. | `BufferRepeticao`, `extrair_primeira_repeticao()` | **Concluído na `TASK-05`** |
| [`./gabarito.py`](./gabarito.py) | Persistência, carregamento JSON e geração de curvas de referência padrão ouro com recorte idêntico ao do aluno via FSM canônica. | `GabaritoExercicio`, `garantir_gabaritos_padrao()` | **Concluído na `TASK-05`** |
| [`./avaliador_pontuacao.py`](./avaliador_pontuacao.py) | Motor central de pontuação (`ResultadoPontuacaoRepeticao`), laudos pedagógicos hierárquicos, gamificação e `OrquestradorSessao` com interface **frame a frame**. | `calcular_pontuacao()`, `OrquestradorSessao`, `ResultadoPontuacaoRepeticao`, `ResumoPontuacaoSessao` | **Concluído na `TASK-06`** |
| [`./servico_ia_api.py`](./servico_ia_api.py) | Serviço singleton em memória que gerencia instâncias de `OrquestradorSessao` por usuário, decodifica imagens em RAM via `cv2.imdecode` e provê simulação canônica. | `ServicoIA`, `serializar_resultado_repeticao()`, `serializar_resumo_sessao()` | **Concluído na Sprint US-02** |
| [`./BD/api.py`](./BD/api.py) | Servidor FastAPI unificado expondo rotas REST do Banco e rotas `/ia/*` para o aplicativo móvel. | Rotas `/ia/reiniciar-sessao`, `/ia/processar-frame`, `/ia/simular-repeticao`, `/ia/resumo-sessao`, `/ia/finalizar-serie-e-pontuar` | **Concluído na Sprint US-02** |
| [`tests/test_pipeline_pontuacao.py`](tests/test_pipeline_pontuacao.py) | Suíte de testes automatizados com `pytest` cobrindo geometria, ângulos orientados, deltas acumulados, transições de fase com histerese, retenção de erros, DTW vetorizado com deadzone e $\sqrt{D}$, segmentação canônica, orquestração com baseline offset, guardas biomecânicas (ROM/Duration), hiperextensão articular e os exercícios do catálogo. | Testes sem dependência de câmera | **Concluído (137 testes)** |
| [`tests/test_servico_ia_api.py`](tests/test_servico_ia_api.py) | Suíte de testes do gerenciador de sessões de IA em memória, decodificação em RAM e simulações canônicas. | `test_servico_ia_*` | **Concluído (7 testes)** |
| [`tests/test_api_ia_integrada.py`](tests/test_api_ia_integrada.py) | Suíte de testes end-to-end das rotas FastAPI de IA e envio automático de pontos para a gamificação. | `test_rota_ia_*` | **Concluído (6 testes)** |
| **Total da Suíte Automatizada** | **137 testes de pipeline + 13 testes de API/Serviço = 150 testes aprovados no `pytest` com 100% de sucesso** | `pytest` | **100% Aprovado** |
| [`./pytest.ini`](./pytest.ini) | Configuração de execução do `pytest` com inclusão automática do diretório raiz no `pythonpath`. | Configuração de testes | **Ativo** |
| [`./requirements.txt`](./requirements.txt) | Especificação das dependências oficiais da branch `IA` (`numpy`, `opencv-python`, `mediapipe`, `pytest`). | Gerenciamento de ambiente | **Ativo** |

---

### 3.2. Módulos Funcionais Integrados

| Arquivo Relativo | Responsabilidade no Pipeline | Status da Sprint US-01 | Observações Técnicas |
| :--- | :--- | :--- | :--- |
| [`./comparar_exercicio.py`](./comparar_exercicio.py) | CLI multi-exercício para avaliar vídeos gravados (`.mp4`) contra especialista. | **Concluído (`TASK-07`)** | Integrado ao `OrquestradorSessao`; suporta `--exercicio`, lado, relatório por repetição e resumo da sessão. |
| [`./extrator_video.py`](./extrator_video.py) | Extrai séries temporais de vídeos `.mp4` em modo `IMAGE`, retornando `frame`, `angulos` e `visivel`. | **Concluído (`TASK-07`)** | Não calcula deltas; estes são centralizados no orquestrador durante a avaliação. A extração de gabarito usa o segmentador canônico. |
| [`./exemplo_integracao.py`](./exemplo_integracao.py) | Demonstração sintética sem webcam dos fluxos ideal, lento e incompleto usando o orquestrador oficial. | **Concluído (`TASK-08`)** | Envia ângulos por frame ao `OrquestradorSessao` e apresenta laudo e resumo de cada cenário. |
| [`./app_tempo_real.py`](./app_tempo_real.py) | Aplicação em tempo real com webcam, desenho de esqueleto e HUD OpenCV. | **Concluído no Código (`TASK-09`)** | Envia ângulos e visibilidade ao `OrquestradorSessao`; mostra nota, feedback e média. Coberto por testes automatizados de adaptador. |

---

### 3.3. Arquivos de Dados, Modelos e Gabaritos JSON Oficiais

| Arquivo Relativo | Descrição | Status no Repositório |
| :--- | :--- | :--- |
| [`./gabarito_especialista_ombro.json`](./gabarito_especialista_ombro.json) | Curva padrão ouro para Desenvolvimento de Ombro (features: `["cotovelo", "ombro"]`). | **Ativo (Versionado)** |
| [`./gabarito_especialista_agachamento.json`](./gabarito_especialista_agachamento.json) | Curva padrão ouro para Agachamento Livre (features: `["joelho", "quadril"]`). | **Ativo (Versionado)** |
| [`./gabarito_especialista_rosca.json`](./gabarito_especialista_rosca.json) | Curva padrão ouro para Rosca Direta de Bíceps (features: `["cotovelo", "ombro"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_prancha_abdominal.json`](../Gabaritos/gabarito_especialista_prancha_abdominal.json) | Curva padrão ouro para Prancha Abdominal (features: `["quadril", "joelho", "cotovelo"]`, 68 frames). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_elevacao_frontal.json`](../Gabaritos/gabarito_especialista_elevacao_frontal.json) | Curva padrão ouro para Elevação Frontal (features: `["ombro", "cotovelo"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_rosca_alternada.json`](../Gabaritos/gabarito_especialista_rosca_alternada.json) | Curva padrão ouro para Rosca Alternada de Bíceps (features: `["cotovelo", "ombro"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_crucifixo_invertido.json`](../Gabaritos/gabarito_especialista_crucifixo_invertido.json) | Curva padrão ouro para Crucifixo Invertido (features: `["ombro", "cotovelo"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_rosca_scott.json`](../Gabaritos/gabarito_especialista_rosca_scott.json) | Curva padrão ouro para Rosca Scott (features: `["cotovelo", "ombro"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_triceps_pulley.json`](../Gabaritos/gabarito_especialista_triceps_pulley.json) | Curva padrão ouro para Tríceps Pulley (features: `["cotovelo", "ombro"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_mergulho_banco.json`](../Gabaritos/gabarito_especialista_mergulho_banco.json) | Curva padrão ouro para Mergulho no Banco (features: `["cotovelo", "ombro"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_abdominal_supra.json`](../Gabaritos/gabarito_especialista_abdominal_supra.json) | Curva padrão ouro para Abdominal Supra (features: `["quadril", "joelho"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_elevacao_pernas.json`](../Gabaritos/gabarito_especialista_elevacao_pernas.json) | Curva padrão ouro para Elevação de Pernas (features: `["quadril", "joelho"]`). | **Ativo (Versionado)** |
| [`./Gabaritos/gabarito_especialista_supino_inclinado_halteres.json`](../Gabaritos/gabarito_especialista_supino_inclinado_halteres.json) | Curva padrão ouro para Supino Inclinado com Halteres 30° (features: `["cotovelo", "ombro"]`). | **Ativo (Versionado)** |
| [`./pose_landmarker_lite.task`](./pose_landmarker_lite.task) | Modelo oficial MediaPipe Pose Landmarker Lite (~5.8 MB), padrão para tempo real e CLI. | **Ativo (Versionado)** |
| [`./pose_landmarker_full.task`](./pose_landmarker_full.task) | Modelo MediaPipe Pose Landmarker Full (~9.4 MB), alta precisão. | **Versionado** |

---

### 3.4. Arquivos Legados Preservados (NÃO DELETAR até Validação Completa da Demo)

> [!CAUTION]
> **Política Inegociável de Legados:**
> Em conformidade com a diretriz de engenharia de software do projeto, **nenhum arquivo legado ou protótipo deve ser removido ou descartado prematuramente**. Eles devem permanecer preservados como referência e salvaguarda até que todos os novos módulos substitutos estejam completamente implementados, integrados e validados por suítes de testes automatizados.

| Arquivo Relativo | Papel Histórico / Diagnóstico Técnico | Política de Tratamento |
| :--- | :--- | :--- |
| [`./exercícios_fsm.py`](./exercícios_fsm.py) (com acento) | Cópia idêntica de `exercicios_fsm.py` criada antes da correção do nome em ASCII puro. | **Legado Preservado:** Manter intacto no repositório. |
| [`./dev_ombro-inicial.py`](./dev_ombro-inicial.py) | Primeira versão isolada da FSM de Desenvolvimento de Ombro. | **Legado Preservado:** Manter intacto enquanto houver referências históricas. |
| [`./dtw_inicial.py`](./dtw_inicial.py) | Primeira versão do DTW por loops manuais em Python puro. | **Legado Preservado:** Desacoplado do app; mantido como salvaguarda histórica. |
| [`./Modularização.py`](./Modularização.py) | Protótipo antigo de extração pontual `min/max` com classificador tabular scikit-learn. | **Legado Preservado:** Mantido apenas como referência histórica. |
| [`./dataset_pronto_para_ia.csv`](./dataset_pronto_para_ia.csv) e [`./relatorio_avaliacoes_ia.csv`](./relatorio_avaliacoes_ia.csv) | Datasets tabulares gerados durante os experimentos com `Modularização.py`. | **Legado Preservado.** |

---

### 3.5. Governança, Diretrizes e Documentação Viva

| Arquivo Relativo | Função e Responsabilidade |
| :--- | :--- |
| [`./AGENTS.md`](./AGENTS.md) | Ponto de entrada obrigatório para agentes autônomos de IA, contendo as regras inegociáveis do repositório. |
| [`./CONTEXTO_IA.md`](./CONTEXTO_IA.md) | *(Este documento)* Fotografia arquitetural completa, contratos de classes e taxonomia de arquivos. |
| [`./DIRETRIZES_DESENVOLVIMENTO.md`](./DIRETRIZES_DESENVOLVIMENTO.md) | Protocolo de Engenharia de Software (SOLID, testes automatizados, commits incrementais, portabilidade). |
| [`./PLANO_SPRINT_US01.md`](./PLANO_SPRINT_US01.md) | Plano técnico da sprint concluída (`US-01`) com detalhamento de tasks, critérios de aceite e status por commit. |
| [`./DEVLOG.md`](./DEVLOG.md) | Diário de bordo cronológico das alterações, decisões técnicas tomadas e histórico de commits. |
| [`./EXPLICACAO_IA.md`](./EXPLICACAO_IA.md) | Guia didático acessível para humanos, membros da equipe, avaliadores e professores. |
| [`./README.md`](./README.md) | Página inicial do repositório da branch `IA` com instruções de instalação, testes e mapa de documentação. |

---

### 3.6. Arquivos e Diretórios Fora do Escopo da IA

| Diretório / Arquivo | Contexto |
| :--- | :--- |
| `android/`, `windows/`, `pubspec.yaml`, `pubspec.lock` | Resquícios do template Flutter original na raiz (a ser integrado posteriormente). |
| `EngSoftTrabalho_Personal_TrainerIA/` | Cópia aninhada não rastreada do app Flutter (ignorada via `.gitignore`). |
| `*.mp4`, `*.avi`, `gabarito_especialista_gerado.json` | Vídeos locais pesados e artefatos temporários de teste (ignorados via `.gitignore`). |

---

## 4. Especificações Técnicas do Domínio Biomecânico Atual

### 4.1. Mapeamento Anatômico (`calculo_angulos.py`)
Os ângulos são calculados em 2D usando `np.arctan2` sobre os pontos `(A, B, C)` do MediaPipe Pose, onde `B` é o vértice da articulação:

| Articulação | Lado Direito `(A, B, C)` | Lado Esquerdo `(A, B, C)` | Referência Anatômica |
| :--- | :---: | :---: | :--- |
| **`cotovelo`** | `(12, 14, 16)` | `(11, 13, 15)` | Ombro $\rightarrow$ Cotovelo $\rightarrow$ Punho |
| **`ombro`** | `(24, 12, 14)` | `(23, 11, 13)` | Quadril $\rightarrow$ Ombro $\rightarrow$ Cotovelo |
| **`joelho`** | `(24, 26, 28)` | `(23, 25, 27)` | Quadril $\rightarrow$ Joelho $\rightarrow$ Tornozelo |
| **`quadril`** | `(12, 24, 26)` | `(11, 23, 25)` | Ombro $\rightarrow$ Quadril $\rightarrow$ Joelho |

### 4.2. Catálogo de Exercícios e Regras das FSMs (`exercicios_fsm.py`)

Todas as classes herdam de `ExercicioBaseFSM` e seguem o ciclo de 4 estados (`0 -> 1 -> 2 -> 3 -> 0`), incrementando `self.repeticoes` na transição `3 -> 0`:

1. **Desenvolvimento de Ombro (`tecla "1"`, `DesenvolvimentoOmbro`)**
   - **Articulações:** `["cotovelo", "ombro"]`
   - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
     - `0 -> 1` (Início da subida): `cotovelo > 100°` e `delta_cotovelo > 0`
     - `1 -> 2` (Topo alcançado): `cotovelo >= 150°`
     - `1 -> 3` (Transição anômala): `delta_cotovelo < 0` e `cotovelo < 130°`
     - `2 -> 3` (Início da descida): `cotovelo < 140°` ou `delta_cotovelo < 0`
     - `3 -> 0` (Fim da repetição): `cotovelo <= 100°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `REPETICAO_INCOMPLETA`: transição direta `1 -> 3`.
     - `DESCIDA_EXCESSIVA`: na fase `3`, `cotovelo < 70°`.
     - `OMBRO_CAIDO`: nas fases `1, 2, 3`, `ombro < 60°`.

2. **Agachamento Livre (`tecla "2"`, `Agachamento`)**
   - **Articulações:** `["joelho", "quadril"]`
   - **Transições (guiadas por `joelho` e `delta_joelho`):**
     - `0 -> 1` (Início da descida): `joelho < 155°` e `delta_joelho < 0`
     - `1 -> 2` (Fundo do agachamento): `joelho <= 105°`
     - `1 -> 3` (Subida precoce): `delta_joelho > 0` e `joelho > 120°`
     - `2 -> 3` (Início da subida): `joelho > 112°` ou `delta_joelho > 0`
     - `3 -> 0` (Retorno em pé): `joelho >= 160°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `AGACHAMENTO_CURTO`: transição direta `1 -> 3`.
     - `TRONCO_MUITO_INCLINADO`: nas fases `1, 2, 3`, `quadril < 55°`.

3. **Rosca Direta de Bíceps (`tecla "3"`, `RoscaBiceps`)**
   - **Articulações:** `["cotovelo", "ombro"]`
   - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
     - `0 -> 1` (Início da flexão): `cotovelo < 145°` e `delta_cotovelo < 0`
     - `1 -> 2` (Contração máxima): `cotovelo <= 65°`
     - `1 -> 3` (Retorno precoce): `delta_cotovelo > 0` e `cotovelo > 95°`
     - `2 -> 3` (Início da extensão): `cotovelo > 75°` ou `delta_cotovelo > 0`
     - `3 -> 0` (Braço estendido): `cotovelo >= 150°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `SUBIDA_INCOMPLETA`: transição direta `1 -> 3`.
     - `OMBRO_INSTAVEL`: nas fases `1, 2, 3`, `ombro > 40°`.

4. **Elevação Lateral (`tecla "4"`, `ElevacaoLateral`)**
   - **Articulações:** `["ombro", "cotovelo"]`
   - **Transições (guiadas por `ombro` e `delta_ombro`):**
     - `0 -> 1` (Início da subida): `ombro > 45°` e `delta_ombro > 0`
     - `1 -> 2` (Pico de abdução / linha dos ombros): `ombro >= 80°`
     - `1 -> 3` (Descida precoce / incompleta): `delta_ombro < 0` e `ombro < 70°`
     - `2 -> 3` (Início da descida controlada): `ombro < 100°` e `delta_ombro < 0`
     - `3 -> 0` (Retorno ao repouso): `ombro <= 50°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `ELEVACAO_CURTA` (Penalidade: 25.0 pts, desqualificador): transição direta `1 -> 3` sem atingir 80°.
     - `ELEVACAO_EXCESSIVA` (Penalidade: 15.0 pts): na fase `2`, `ombro > 115°`.
     - `COTOVELO_MUITO_FLEXIONADO` (Penalidade: 15.0 pts): nas fases `1, 2, 3`, `cotovelo < 110°`.

5. **Tríceps Corda (`tecla "5"`, `TricepsCorda`)**
   - **Articulações:** `["cotovelo", "ombro"]`
   - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
     - `0 -> 1` (Início da extensão): `cotovelo > 95°` e `delta_cotovelo > 0`
     - `1 -> 2` (Pico de extensão no fundo): `cotovelo >= 145°`
     - `1 -> 3` (Subida precoce / incompleta): `delta_cotovelo < 0` e `cotovelo < 130°`
     - `2 -> 3` (Início do retorno excêntrico): `cotovelo < 140°` ou `delta_cotovelo < 0`
     - `3 -> 0` (Retorno ao topo): `cotovelo <= 85°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `EXTENSAO_INCOMPLETA` (Penalidade: 25.0 pts, desqualificador): transição direta `1 -> 3` sem estender no fundo.
     - `COTOVELO_AVANCADO` (Penalidade: 15.0 pts): nas fases `1, 2, 3`, `ombro > 35°` (projetando os braços para frente).
     - `SUBIDA_EXCESSIVA` (Penalidade: 15.0 pts): na fase `3`, `cotovelo < 50°`.

6. **Flexão Diamante (`tecla "6"`, `FlexaoDiamante`)**
   - **Articulações:** `["cotovelo", "ombro"]`
   - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
     - `0 -> 1` (Descida / flexão dos cotovelos): `cotovelo < 140°` e `delta_cotovelo < 0`
     - `1 -> 2` (Fundo / peito próximo às mãos): `cotovelo <= 90°`
     - `1 -> 3` (Subida precoce / flexão curta): `delta_cotovelo > 0` e `cotovelo > 105°`
     - `2 -> 3` (Início da subida concêntrica): `cotovelo > 100°` ou `delta_cotovelo > 0`
     - `3 -> 0` (Retorno à prancha alta): `cotovelo >= 145°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `FLEXAO_CURTA` (Penalidade: 25.0 pts, desqualificador): transição direta `1 -> 3` sem descer até 90°.
     - `ABERTURA_EXCESSIVA` (Penalidade: 15.0 pts): nas fases `1, 2, 3`, `ombro > 75°` (cotovelos excessivamente abertos em vez de alinhados ao diamante).

7. **Remada Baixa (`tecla "7"`, `RemadaBaixa`)**
   - **Articulações:** `["cotovelo", "ombro", "quadril"]`
   - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
     - `0 -> 1` (Início da puxada concêntrica): `cotovelo < 140°` e `delta_cotovelo < 0`
     - `1 -> 2` (Pico de contração com barra rente ao abdômen): `cotovelo <= 85°`
     - `1 -> 3` (Puxada curta / abandono antes do pico): `delta_cotovelo > 0` e `cotovelo >= 130°`
     - `2 -> 3` (Início do retorno excêntrico controlado): `cotovelo > 95°` ou `delta_cotovelo > 0`
     - `3 -> 0` (Retorno completo com braços estendidos à frente): `cotovelo >= 145°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `REMADA_CURTA` (Penalidade: 25.0 pts, desqualificador): transição direta `1 -> 3` sem atingir a flexão de $85^\circ$.
     - `INCLINACAO_EXCESSIVA_TRONCO` (Penalidade: 15.0 pts): nas fases `1, 2, 3`, `quadril > 125°` (jogar as costas excessivamente para trás para puxar no impulso).

8. **Puxada Alta com Halteres (`tecla "8"`, `PuxadaAltaHalteres`)**
   - **Articulações:** `["ombro", "cotovelo"]`
   - **Transições (guiadas por `ombro` e `delta_ombro`):**
     - `0 -> 1` (Início da tração / puxada): `ombro > 35°` e `delta_ombro > 0`
     - `1 -> 2` (Pico de elevação / cotovelos altos): `ombro >= 85°`
     - `1 -> 3` (Puxada curta / desistência precoce): `delta_ombro < 0` e `ombro >= 45°`
     - `2 -> 3` (Descida excêntrica controlada): `ombro < 95°` ou `delta_ombro < 0`
     - `3 -> 0` (Retorno completo ao repouso): `ombro <= 28°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `PUXADA_CURTA` (Penalidade: 25.0 pts, desqualificador): transição direta `1 -> 3` sem atingir o pico.
     - `ELEVACAO_EXCESSIVA` (Penalidade: 15.0 pts): na fase `2`, `ombro > 120°`.
     - `COTOVELO_CAIDO` (Penalidade: 15.0 pts): na fase `2`, `cotovelo > 120°`.
     - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts): nas fases `0, 3`, `cotovelo > 175°`.

9. **Rosca Martelo (`tecla "9"`, `RoscaMartelo`)**
   - **Enquadramento:** Lateral / Perfil obrigatório (`"enquadramento": "lateral"`).
   - **Articulações:** `["cotovelo"]` (foco estrito no cotovelo).
   - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
     - `0 -> 1` (Início da flexão sagital): `cotovelo < 140°` e `delta_cotovelo < 0`
     - `1 -> 2` (Pico de contração máxima): `cotovelo <= 70°`
     - `1 -> 3` (Subida incompleta / recuo precoce): `delta_cotovelo > 0` e `cotovelo <= 120°`
     - `2 -> 3` (Início da descida excêntrica): `cotovelo > 80°` ou `delta_cotovelo > 0`
     - `3 -> 0` (Retorno estendido): `cotovelo >= 150°` (`repeticoes += 1`)
   - **Erros detectados:**
     - `SUBIDA_INCOMPLETA` (Penalidade: 25.0 pts, desqualificador): transição direta `1 -> 3` sem atingir o pico.
     - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts): cotovelo $> 175^\circ$ ou ângulo orientado $< -2^\circ$.

10. **Tríceps Francês Sentado (`tecla "0"`, `TricepsFrances`)**
    - **Enquadramento:** Lateral / Perfil obrigatório (`"enquadramento": "lateral"`).
    - **Articulações:** `["cotovelo", "ombro"]` (braço elevado acima da cabeça).
    - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
      - `0 -> 1` (Início da descida excêntrica atrás da nuca): `cotovelo < 135°` e `delta_cotovelo < 0`
      - `1 -> 2` (Fundo do movimento / alongamento máximo): `cotovelo <= 75°`
      - `1 -> 3` (Extensão incompleta / subida prematura): `delta_cotovelo > 0` e `cotovelo >= 105°`
      - `2 -> 3` (Subida concêntrica overhead): `cotovelo > 85°` ou `delta_cotovelo > 0`
      - `3 -> 0` (Extensão completa no topo): `cotovelo >= 145°` (`repeticoes += 1`)
    - **Erros detectados:**
      - `EXTENSAO_INCOMPLETA` (Penalidade: 25.0 pts, desqualificador): retorno concêntrico sem atingir a flexão de $75^\circ$.
      - `BRACO_BAIXO` (Penalidade: 15.0 pts): ombro cai para frente ($< 125^\circ$) durante o ciclo.
      - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts): cotovelo trancado além de $175^\circ$ no topo.

11. **Puxada Alta na Polia (`tecla "c"`, `PuxadaAltaCostas`)**
    - **Enquadramento:** Posterior / Costas obrigatório (`"enquadramento": "costas"`).
    - **Articulações:** `["cotovelo", "ombro"]` (puxada aberta de costas).
    - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
      - `0 -> 1` (Início da puxada concêntrica com barra no alto): `cotovelo < 140°` e `delta_cotovelo < 0`
      - `1 -> 2` (Pico de contração no fundo com barra rente ao peito/nuca): `cotovelo <= 80°`
      - `1 -> 3` (Puxada curta / desistência precoce): `delta_cotovelo > 0` e `cotovelo >= 105°`
      - `2 -> 3` (Retorno excêntrico controlado devolvendo a barra): `cotovelo > 90°` ou `delta_cotovelo > 0`
      - `3 -> 0` (Braços completamente estendidos no topo): `cotovelo >= 145°` (`repeticoes += 1`)
    - **Erros detectados:**
      - `PUXADA_CURTA` (Penalidade: 25.0 pts, desqualificador): retorno concêntrico sem descer a barra até $80^\circ$.
      - `OMBRO_ELEVADO` (Penalidade: 15.0 pts): ombros não deprimem no pico ($ombro > 115^\circ$ na fase 2).
      - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts): tranco no topo com cotovelo $> 175^\circ$.

> **Puxada Frontal (`pf`):** cadastrada em `CATALOGO_EXERCICIOS` com enquadramento posterior (`"enquadramento": "costas"`) e disponível para extração pelo identificador `puxada_frontal`. O gabarito especialista `gabarito_especialista_puxada_frontal.json` será criado quando o vídeo de referência for processado; até lá, a avaliação pelo orquestrador não está pronta.

12. **Crucifixo Reto com Halteres (`tecla "f"`, `CrucifixoReto`)**
    - **Enquadramento:** Livre / banco e abertura visíveis (`"enquadramento": "livre"`).
    - **Articulações:** `["ombro", "cotovelo"]` (abertura horizontal dos braços e estabilidade do cotovelo).
    - **Transições (guiadas por `ombro` e `delta_ombro`):**
      - `0 -> 1` (Início da abertura com braços fechados no topo): `ombro > 45°` e `delta_ombro > 0`
      - `1 -> 2` (Fundo do crucifixo / máxima abertura na linha do peito): `ombro >= 80°`
      - `1 -> 3` (Abertura incompleta / fechamento precoce): `delta_ombro < 0` e `ombro <= 70°`
      - `2 -> 3` (Início do fechamento concêntrico): `ombro < 75°` ou `delta_ombro < 0`
      - `3 -> 0` (Braços completamente fechados acima do peito): `ombro <= 45°` (`repeticoes += 1`)
    - **Erros detectados:**
      - `ABERTURA_INCOMPLETA` (Penalidade: 25.0 pts, desqualificador): não atinge $80^\circ$ de abertura.
      - `COTOVELO_MUITO_FLEXIONADO` (Penalidade: 15.0 pts): dobra os cotovelos $< 105^\circ$ transformando em supino.
      - `ABERTURA_EXCESSIVA` (Penalidade: 15.0 pts): desce os braços além de $115^\circ$ no fundo.
      - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts): cotovelos totalmente estendidos/travados $> 175^\circ$.

13. **Rosca Scott no Banco (`tecla "s"`, `RoscaScott`)**
    - **Enquadramento:** Lateral / Perfil obrigatório (`"enquadramento": "lateral"`).
    - **Articulações:** `["cotovelo", "ombro"]` (flexão de cotovelo isolada com braço apoiado no acolchoado).
    - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
      - `0 -> 1` (Início da subida concêntrica com braço apoiado): `cotovelo < 140°` e `delta_cotovelo < 0`
      - `1 -> 2` (Pico de contração no topo): `cotovelo <= 75°`
      - `1 -> 3` (Subida incompleta / desistência precoce): `delta_cotovelo > 0` e `cotovelo >= 105°`
      - `2 -> 3` (Início da descida excêntrica controlada): `cotovelo > 85°` ou `delta_cotovelo > 0`
      - `3 -> 0` (Braço estendido no repouso do banco): `cotovelo >= 140°` (`repeticoes += 1`)
    - **Erros detectados:**
      - `SUBIDA_INCOMPLETA` (Penalidade: 25.0 pts, desqualificador): desistência sem atingir $\le 75^\circ$.
      - `DESCOLAMENTO_COTOVELO` (Penalidade: 15.0 pts): braço desencosta da almofada do banco ($ombro > 70^\circ$).
      - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts): cotovelo hiperextendido no banco ($cotovelo > 175^\circ$ ou desvio retrógrado).

14. **Crucifixo Invertido com Halteres (`tecla "i"`, `CrucifixoInvertido`)**
    - **Enquadramento:** Lateral / Perfil recomendado (`"enquadramento": "lateral"`).
    - **Articulações:** `["ombro", "cotovelo"]` (abdução horizontal do ombro para ativação de deltóide posterior com cotovelos estáveis).
    - **Transições (guiadas por `ombro` e `delta_ombro`):**
      - `0 -> 1` (Início da abertura com braços fechados embaixo): `ombro > 45°` e `delta_ombro > 0`
      - `1 -> 2` (Pico de contração no topo com braços abertos): `ombro >= 80°`
      - `1 -> 3` (Abertura incompleta / desistência prematura): `delta_ombro < 0` e `ombro <= 70°`
      - `2 -> 3` (Início do retorno excêntrico controlado): `ombro < 75°` ou `delta_ombro < 0`
      - `3 -> 0` (Braços completamente fechados embaixo): `ombro <= 40°` (`repeticoes += 1`)
    - **Erros detectados:**
      - `ABERTURA_INCOMPLETA` (Penalidade: 25.0 pts, desqualificador): não atinge $80^\circ$ de abertura horizontal.
      - `COTOVELO_MUITO_FLEXIONADO` (Penalidade: 15.0 pts): dobra os cotovelos $< 110^\circ$ virando remada curvada.
      - `ELEVACAO_EXCESSIVA` (Penalidade: 15.0 pts): sobe além de $125^\circ$ no pico de contração.
      - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts): cotovelos totalmente estendidos/travados $> 175^\circ$.

15. **Supino Inclinado com Halteres (`tecla "u"`, `SupinoInclinadoHalteres`)**
    - **Enquadramento:** Lateral / Perfil recomendado (`"enquadramento": "lateral"`, `"bilateral": True`).
    - **Articulações:** `["cotovelo", "ombro"]` (empurrada no banco inclinado a 30° com proteção articular do ombro).
    - **Transições (guiadas por `cotovelo` e `delta_cotovelo`):**
      - `0 -> 1` (Início da descida excêntrica a partir do topo): `cotovelo < 135°` e `delta_cotovelo < 0`
      - `1 -> 2` (Fundo no peitoral superior): `cotovelo <= 90°`
      - `1 -> 3` (Descida incompleta / empurrada precoce): `delta_cotovelo > 0` e `cotovelo > 105°` (histerese suave para `0` se $\ge 135^\circ$)
      - `2 -> 3` (Início da empurrada concêntrica): `cotovelo > 100°` ou `delta_cotovelo > 0`
      - `3 -> 0` (Extensão controlada no topo): `cotovelo >= 145°` (`repeticoes += 1`)
    - **Erros detectados:**
      - `DESCIDA_INCOMPLETA` (Penalidade: 25.0 pts, desqualificador imediato): não atinge $\le 90^\circ$ antes de subir.
      - `DESCIDA_EXCESSIVA` (Penalidade: 15.0 pts, debounce 3 frames): cotovelo desce abaixo de $55^\circ$ no fundo.
      - `ABERTURA_EXCESSIVA_OMBRO` (Penalidade: 15.0 pts, debounce 3 frames): ombro excessivamente aberto ($> 105^\circ$) durante o movimento.
      - `HIPEREXTENSAO_COTOVELO` (Penalidade: 15.0 pts, debounce 3 frames): cotovelos travados/hiperestendidos ($> 175^\circ$ ou orientado $< -2^\circ$) no topo.

---

## 5. Diagnóstico de Débitos Técnicos e Estado de Fechamento

1. **Integração do comparador de vídeo:**
   - A `TASK-07` corrigiu a assinatura de `ExtratorVideo`, conectou a CLI ao `OrquestradorSessao` e adicionou seleção por `--exercicio`.
2. **Unificação do Motor DTW:**
   - Padronizado o `DTWComparator` vetorizado com Sakoe-Chiba em `dtw_evaluator.py`. O legado `dtw_inicial.py` foi desacoplado de todos os consumidores e preservado como salvaguarda histórica.
3. **Suíte Automatizada de Testes (`pytest`):**
   - Suíte `tests/test_pipeline_pontuacao.py` ativa com **39 testes automatizados** aprovados com 100% de sucesso, cobrindo geometria, deltas acumulados, FSM, segmentação canônica, DTW vetorizado, orquestrador desacoplado, contrato do extrator e critérios de aceite AC1 a AC7 (incluindo extensibilidade OCP).
4. **Prontidão para Integração Front + IA (Demo):**
   - O pipeline está 100% desacoplado de hardware e pronto para ser exposto por rotas REST no FastAPI e consumido pelo app Flutter.

---

## 6. Como Executar os Fluxos Existentes

- **Executar a Suíte de Testes Automatizados:**
  ```bash
  pytest
  ```

- **Avaliação em Tempo Real (Webcam):**
  ```bash
  python app_tempo_real.py
  ```
  *Atalhos na janela OpenCV:* `[1]` Desenvolvimento de Ombro, `[2]` Agachamento, `[3]` Rosca Bíceps, `[L]` Alternar lado (Direito/Esquerdo), `[R]` Resetar sessão, `[Q]` Sair.

- **Gerar/Verificar Gabaritos Padrão JSON:**
  ```bash
  python gabarito.py
  ```

- **Extrair Gabarito JSON a partir de Vídeo de Especialista:**
  ```bash
  python extrator_video.py especialista.mp4 --exercicio 1 --lado direito
  ```

- **Executar Simulação de Cenários pelo Orquestrador (sem câmera):**
  ```bash
  python exemplo_integracao.py
  ```

---

## 7. Documentos Complementares Obrigatórios

- **[`DIRETRIZES_DESENVOLVIMENTO.md`](./DIRETRIZES_DESENVOLVIMENTO.md):** Protocolo obrigatório de engenharia de software.
- **[`DEVLOG.md`](./DEVLOG.md):** Diário de bordo cronológico com histórico de commits e homologação da sprint US-01.
- **[`AGENTS.md`](./AGENTS.md):** Instruções rápidas de inicialização para agentes de IA.
