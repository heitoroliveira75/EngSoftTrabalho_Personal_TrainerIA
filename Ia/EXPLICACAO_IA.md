# Guia Explicativo da Inteligência Artificial — Personal Trainer IA

> **Para quem é este documento?** Este arquivo foi escrito para **humanos** (desenvolvedores, membros da equipe, avaliadores ou professores) que desejam entender, de forma intuitiva, clara e estruturada, como funciona a parte de **Inteligência Artificial e Visão Computacional** do projeto, o que já está construído e o que está planejado para ser feito.

---

## 1. Visão Geral: Qual o objetivo da IA neste projeto?

Praticar exercícios físicos com postura incorreta pode causar lesões articulares e reduzir os ganhos do treino. Muitas pessoas treinam sozinhas e não têm acesso contínuo a um treinador pessoal para corrigir seus movimentos.

O objetivo do módulo de IA do **Personal Trainer IA** é transformar uma câmera comum (webcam do computador ou câmera do celular) em um **avaliador biomecânico inteligente**. O sistema é capaz de:
1. **Enxergar o corpo** da pessoa em tempo real sem a necessidade de sensores corporais vestíveis.
2. **Entender a fase do exercício** (se está no repouso, subindo, no ponto máximo ou descendo).
3. **Contar repetições válidas** de forma automática.
4. **Detectar erros posturais imediatos** (ex.: cotovelo caindo, tronco muito inclinado, repetição incompleta).
5. **Comparar a execução com a de um especialista** e gerar uma **pontuação de qualidade técnica (0 a 100%)** com orientações pedagógicas para melhoria.

---

## 2. Como a IA funciona por dentro? (Conceitos Explicados Passo a Passo)

Em vez de usar uma rede neural "caixa preta" que apenas dá um veredito genérico sem explicar o motivo, optamos por uma **arquitetura híbrida e explicável**, dividida em 5 etapas fundamentais:

```mermaid
flowchart LR
    A["1. Câmera / Vídeo"] --> B["2. MediaPipe Pose\n(Pontos do Corpo)"]
    B --> C["3. Cálculo Geométrico\n(Ângulos em Graus)"]
    B --> D["4. Máquina de Estados (FSM)\n(Fases + Erros Imediatos)"]
    D --> E["5. Buffer de Repetição\n(Isola cada repetição)"]
    D --> F["6. DTW + Gabarito\n(Comparação e Score)"]
    F --> G["7. Veredito e Pontuação\n(Feedback ao Usuário)"]
```

### Passo 1: Estimação de Pose (MediaPipe Pose Landmarker)
A câmera captura o vídeo a ~30 quadros por segundo (FPS). Usamos o modelo oficial do **Google MediaPipe**, que detecta **33 pontos anatômicos-chave** (chamados de *landmarks*) no corpo do praticante: ombros, cotovelos, punhos, quadris, joelhos, tornozelos, etc. Cada ponto tem coordenadas no espaço $(x, y, z)$ e um valor de visibilidade/confiança.

### Passo 2: Cálculo dos Ângulos Articulares (Geometria 2D)
Coordenadas puras na tela mudam dependendo da distância da pessoa até a câmera ou da resolução do monitor. Por isso, convertemos as posições dos pontos em **ângulos articulares em graus** (usando trigonometria e vetores).
* *Exemplo no Desenvolvimento de Ombro:* calculamos o ângulo do cotovelo (ombro $\rightarrow$ cotovelo $\rightarrow$ punho) e o ângulo do ombro (quadril $\rightarrow$ ombro $\rightarrow$ cotovelo).
* Assim, o sistema passa a trabalhar com métricas universais da biomecânica humana, independentes do tamanho da imagem.

### Passo 3: A Máquina de Estados Finitos (FSM — Finite State Machine)
Como o computador sabe quando o aluno começou e terminou uma repetição?
Cada exercício segue um ciclo previsível dividido em 4 fases:
* **Fase 0 (Repouso):** Posição inicial estável.
* **Fase 1 (Movimento Inicial / Ida):** Início da contração (ex.: braço subindo ou corpo descendo).
* **Fase 2 (Pico / Fundo):** Ponto de contração máxima ou amplitude máxima do exercício.
* **Fase 3 (Retorno / Volta):** Retorno controlado em direção à posição inicial.
* **Retorno à Fase 0:** Ciclo completado! O contador de repetições é incrementado em $+1$.

**O pulo do gato da FSM:** ela também monitora **erros de execução na hora em que acontecem**:
* Se o usuário foi da fase 1 para a 3 sem passar pela 2, ele "encurtou" o movimento $\rightarrow$ Alerta: `REPETICAO_INCOMPLETA` ou `AGACHAMENTO_CURTO`.
* **Filtro Antiespasmo / Debounce de Erros Posturais:** Erros contínuos (como tronco muito inclinado ou ombro instável) utilizam uma persistência mínima (`FRAMES_PERSISTENCIA_ERRO = 3`). Isso significa que oscilações espúrias de 1 frame do MediaPipe são filtradas, só disparando alerta se a falha realmente persistir no movimento do aluno.
* **Monitoramento de Simetria Bilateral:** Em exercícios bilaterais (onde os dois lados do corpo devem trabalhar juntos, como no desenvolvimento ou flexão), o sistema compara os membros homólogos (direito e esquerdo). Se um lado subir ou descer descompassado em relação ao outro ($> 20.0^\circ$), o alerta de assimetria postural é disparado imediatamente.

### Passo 4: O Buffer de Repetição (Recorte Temporal)
Enquanto a pessoa executa o movimento (fases 1, 2 e 3), o sistema guarda todos os ângulos daquele ciclo em uma memória temporária (o *Buffer*). No exato instante em que a FSM detecta o retorno à fase 0, o buffer "empacota" todos os quadros daquela repetição em uma matriz numérica $(N \times D)$ e a envia para a avaliação global de qualidade.

### Passo 5: O DTW (Dynamic Time Warping) e o Gabarito do Especialista
Aqui está o coração da avaliação técnica:
* Temos um **Gabarito Padrão Ouro** gravado previamente por um especialista (personal trainer), contendo a curva ideal de movimento ao longo do tempo.
* Quando o aluno faz o exercício, ele pode fazer mais rápido (ex.: 30 quadros) ou mais lento (ex.: 60 quadros).
* Se comparássemos quadro a quadro de forma rígida, o aluno que treina com cadência controlada seria penalizado injustamente.
* O **DTW (Dynamic Time Warping)** resolve isso: ele é um algoritmo matemático de alinhamento temporal que estica e comprime o tempo elasticamente para encaixar a curva do aluno na curva do especialista.
* **Recalibração Biomecânica Humana:**
  1. **Alinhamento de Linha de Base (Baseline Offset):** Normalizamos a pose estática inicial ($\Delta\theta[t] = \theta[t] - \text{baseline}$), garantindo que biotipos diferentes ou pequenas inclinações de câmera não reduzam a nota injustamente.
  2. **Zona de Tolerância Fisiológica (Deadzone):** Variações corporais naturais de até $4.0^\circ$ têm custo zero na matriz de distância.
  3. **Normalização por Quantidade de Articulações ($\sqrt{D}$):** Exercícios com mais articulações monitoradas não sofrem penalização acumulada artificial.
* A partir desse alinhamento elástico, calculamos:
  1. A **distância média em graus** de divergência ao longo de todo o movimento.
  2. O **Score Percentual de Técnica (0 a 100%)** via decaimento exponencial calibrado com $\tau = 20.0^\circ$.
  3. O **diagnóstico por articulação**: aponta exatamente qual parte do corpo mais divergiu (ex.: *"Cotovelo correto, mas seu ombro abriu 14° a menos que a referência"*), preservando as amplitudes reais absolutas.

---

## 3. O Que Já Está Desenvolvido e Funcional no Repositório

Neste momento, a branch `IA` possui seu núcleo completamente homologado:

### 3.1. Exercícios Já Mapeados
O catálogo central (`CATALOGO_EXERCICIOS`) possui **22 exercícios mapeados**. Entre eles:
1. **Desenvolvimento de Ombro (Shoulder Press):** Monitora cotovelo e ombro; detecta repetição incompleta, descida excessiva do braço e ombro caído.
2. **Agachamento Livre (Squat):** Monitora joelho e quadril; detecta agachamento curto (falta de profundidade) e inclinação excessiva do tronco.
3. **Rosca Direta de Bíceps (Bicep Curl):** Monitora cotovelo e estabilidade do ombro; detecta flexão incompleta e projeção incorreta do ombro.
4. **Elevação Lateral de Ombros (Lateral Raise):** Monitora ombro e cotovelo; detecta elevação curta, elevação excessiva e cotovelo dobrado.
5. **Tríceps Corda na Polia (Cable Triceps Pushdown):** Monitora cotovelo e estabilidade do ombro; detecta extensão incompleta e avanço dos cotovelos.
6. **Flexão de Braço (Push-up):** Monitora cotovelo e ombro em prancha; detecta flexão curta e cotovelos excessivamente abertos.
7. **Remada Baixa na Polia (Seated Cable Row):** Monitora cotovelo, ombro e inclinação do quadril/tronco; detecta puxada curta e inclinação lombar excessiva.
8. **Puxada Alta (Lat Pulldown):** Monitora cotovelo e ombro; detecta puxada curta e elevação dos ombros.
9. **Rosca Martelo (Hammer Curl):** Monitora cotovelo em pegada neutra e visão de perfil.
0. **Tríceps Francês Sentado (French Press):** Monitora extensão vertical de cotovelo e estabilidade do braço.
c. **Puxada Alta Costas:** Monitora a puxada na polia com enquadramento de costas (visão posterior).
pf. **Puxada Frontal:** Barra puxada à frente do peito, gravada por trás do sujeito. O gabarito será gerado a partir do vídeo de referência.
f. **Crucifixo Reto com Halteres (Chest Fly):** Monitora abdução horizontal no banco reto e estabilidade dos cotovelos semi-flexionados.
s. **Rosca Scott (Preacher Curl):** Monitora flexão de cotovelo com braços apoiados na almofada inclinada.
i. **Crucifixo Invertido com Halteres (Rear Delt Fly):** Monitora abdução horizontal para deltoide posterior em visão lateral.
* Todos os exercícios contam com alternância de lado (**Direito** ou **Esquerdo**) e monitoramento automático de simetria bilateral nos exercícios indicados.

### 3.2. Módulos Ativos do Sistema
* [`calculo_angulos.py`](./calculo_angulos.py): Motor geométrico que calcula ângulos articulares em 2D, verifica visibilidade dos marcos e possui o cálculo de deltas angulares com âncora de ruído (`calcular_deltas_angulares`), que preserva a detecção de movimentos lentos sem sofrer com ruído de câmera.
* [`exercicios_fsm.py`](./exercicios_fsm.py): Contrato base `ExercicioBaseFSM` e FSMs dos exercícios catalogados, incluindo `PuxadaFrontal` (cadastrada, aguardando gabarito). Conta com memória isolada de erros por repetição (`consumir_erros_repeticao`), checagens sem mascaramento (`if` independentes), debounce de persistência (`FRAMES_PERSISTENCIA_ERRO = 3`) e dicionário formal de penalidades (`PENALIDADES_ERRO`).
* [`buffer_repeticao.py`](./buffer_repeticao.py): Coletor e recortador automático de repetições completas guiado pelas fases da FSM.
* [`dtw_evaluator.py`](./dtw_evaluator.py): **Motor unificado de Dynamic Time Warping.** Vetorizado em NumPy 3D *broadcasting* (alta performance), com janela de restrição dinâmica de Sakoe-Chiba, zona de tolerância fisiológica (`deadzone = 4.0`), normalização por $\sqrt{D}$ e contrato tipado `@dataclass DTWResult`.
* [`avaliador_pontuacao.py`](./avaliador_pontuacao.py): Normalização de baseline estático ($\Delta\theta[t] = \theta[t] - \text{baseline}$), verificação de simetria bilateral em tempo real, cálculo pedagógico de notas e gamificação.
* [`dtw_inicial.py`](./dtw_inicial.py): Módulo legado preservado intacto como salvaguarda histórica.
* [`gabarito.py`](./gabarito.py): Sistema de persistência em JSON e gerador automático de gabaritos padrão caso os arquivos ainda não existam.
* [`extrator_video.py`](./extrator_video.py): Extrai, por pose detectada, o número do frame, os ângulos articulares e a visibilidade, carregando o modelo MediaPipe via buffer em RAM imune a problemas de path no Windows.
* [`comparar_exercicio.py`](./comparar_exercicio.py): CLI multi-exercício integrada ao orquestrador, com relatório por repetição e resumo da sessão.
* [`app_tempo_real.py`](./app_tempo_real.py): Aplicação completa com webcam (OpenCV), desenho do esqueleto na tela, painel HUD superior com contagem de repetições, fase atual, ângulos ao vivo, alertas vermelhos de erro e veredito final da última repetição com score DTW.
* [`servico_ia_api.py`](./servico_ia_api.py) e [`BD/api.py`](./BD/api.py): Serviço singleton em memória e rotas REST FastAPI `/ia/*` para integração com o aplicativo móvel.
* [`tests/test_pipeline_pontuacao.py`](./tests/test_pipeline_pontuacao.py): Suíte com **137 testes automatizados** (e 150 no total do repositório) aprovados com 100% de sucesso, cobrindo cálculo de ângulos, FSMs catalogadas, DTW, segmentador canônico, gabaritos, orquestração frame a frame, gamificação, contrato do extrator e a suíte completa de aceite AC1 a AC7 (incluindo extensibilidade OCP).
* **Gabaritos JSON oficiais em `Gabaritos/`:** Gabaritos para os exercícios homologados. O gabarito de `PuxadaFrontal` será criado pelo extrator quando o vídeo especialista for fornecido.

### 3.3. Como um Humano Pode Testar Hoje no Computador
Se você clonar o repositório e tiver Python instalado:

1. **Instalar Dependências Oficiais:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Executar a Suíte de Testes Automatizados (Sem Câmera):**
   ```bash
   pytest
   ```
   *Roda 137 testes automatizados de pipeline (144 testes no motor/serviço de IA / 150 testes totais) com 100% de sucesso.*

3. **Executar Demonstração dos Cenários no Orquestrador (Sem Câmera):**
   ```bash
   python exemplo_integracao.py
   ```
   *Mede repetições ideal, lenta, muito lenta e incompleta.*

4. **Testar com a Webcam em Tempo Real:**
   ```bash
   python app_tempo_real.py
   ```
   *Teclas de atalho na janela do vídeo:*
   * `1`: Seleciona Desenvolvimento de Ombro.
   * `2`: Seleciona Agachamento.
   * `3`: Seleciona Rosca Bíceps.
   * `4`: Seleciona Elevação Lateral.
   * `5`: Seleciona Tríceps Corda.
   * `6`: Seleciona Flexão Diamante.
   * `7`: Seleciona Remada Baixa.
   * `8`: Seleciona Puxada Alta com Halteres.
   * `9`: Seleciona Rosca Martelo (orientação de perfil/lateral).
   * `0`: Seleciona Tríceps Francês Sentado (orientação de perfil/lateral).
   * `C`: Seleciona Puxada Alta na Polia (orientação posterior / de costas).
   * `F`: Seleciona Crucifixo Reto com Halteres.
   * `S`: Seleciona Rosca Scott no Banco (orientação de perfil/lateral).
   * `I`: Seleciona Crucifixo Invertido com Halteres (orientação de perfil/lateral).
   * `U`: Seleciona Supino Inclinado com Halteres (orientação de perfil/lateral).
   * `L`: Alterna entre lado Direito e Esquerdo.
   * `R`: Reinicia a contagem e os erros da sessão.
   * `Q`: Fecha o programa.

---

## 4. O Diagnóstico: O Que Já Foi Corrigido e O Que Estamos Unificando?

O desenvolvimento desta sprint foi planejado sob uma premissa arquitetural essencial: **os outros módulos do projeto (como o aplicativo Flutter e o backend FastAPI) enviarão cada fotograma da gravação do usuário sequencialmente para o nosso motor de IA**.

Por isso, o sistema foi estruturado para ser totalmente desacoplado de webcam física ou leituras em lote, operando no modelo **frame a frame**:

### 4.1. Problemas Já Diagnosticados e Corrigidos Nesta Sprint:
1. **O Bug da Cadência Lenta (Resolvido na `TASK-02`):**
   * *O problema:* Ao fazer repetições lentas e controladas, a variação de ângulo por fotograma era pequena (< 1.2°). O código anterior atualizava o ângulo de referência a cada frame, zerando o delta continuamente. Resultado: o sistema "congelava" e não contava a repetição.
   * *A solução:* Criamos a função `calcular_deltas_angulares` com **âncora de ruído**. A referência só avança quando o acumulado atinge o limiar, detectando movimentos lentos perfeitamente.
2. **A Perda de Erros da FSM (Resolvido na `TASK-03`):**
   * *O problema:* Se o usuário cometesse um erro no topo do movimento (ex.: ombro caído), esse alerta aparecia naquele frame, mas quando ele voltava ao repouso (fase 0), a repetição era fechada e o erro era esquecido! Além disso, a cadeia `elif` mascarava erros simultâneos.
   * *A solução:* A `ExercicioBaseFSM` agora possui memória (`erros_repeticao_atual`), checagens independentes e entrega a lista completa de infrações via `consumir_erros_repeticao()` para desconto justo na nota final.
3. **Lentidão do DTW e Ausência de Janela Temporal (Resolvido na `TASK-04`):**
   * *O problema:* O DTW legado rodava laços `for` em Python puro ($N \times M$ iterações), consumindo CPU em repetições longas, e não possuía banda de restrição, permitindo distorções temporais irreais.
   * *A solução:* O novo `dtw_evaluator.py` utiliza vetorização em C com NumPy 3D *broadcasting*, restrição dinâmica de Sakoe-Chiba, dataclass `DTWResult` com suporte a desempacotamento de tupla e proteção contra travamentos via degradação graciosa.
4. **Alinhamento Canônico de Gabaritos e Buffer (Resolvido na `TASK-05`):**
   * *O problema:* Os gabaritos continham repouso excessivo além da transição inicial da FSM, enquanto o `BufferRepeticao` recorta estritamente do início do movimento (`0 → 1`) até a conclusão (`3 → 0`). Isso penalizava indevidamente uma execução impecável do aluno (que tirava ~90% em vez de 100%).
   * *A solução:* Criamos a função utilitária canônica `extrair_primeira_repeticao()` em `buffer_repeticao.py` e regeneramos os gabaritos em `gabarito.py`. Agora, especialista e aluno passam pelo mesmíssimo recorte da FSM, e uma repetição perfeita atinge pontuação máxima de 100.0%.
5. **Motor Central de Pontuação e Orquestrador Frame a Frame (Resolvido na `TASK-06`):**
   * *O problema:* O cálculo de notas e aprovações estava disperso por múltiplos scripts de visualização (CLI, webcam, demo), sem padrão uniforme de desconto para erros posturais e de incompletude.
   * *A solução:* Criado `avaliador_pontuacao.py`, que consolida o contrato único de entrada `orquestrador.processar_frame(angulos, visivel)`, aplica penalidades de erros únicos da FSM, gera feedbacks pedagógicos hierárquicos e calcula pontos de gamificação e resumos para o aplicativo.
6. **Bateria de Testes Unitários Automatizados e Aceite AC1 a AC7 (`TASK-02` a `TASK-10`):**
   * Suíte formal com `pytest` e **39 testes aprovados** com 100% de sucesso.

### 4.2. Unificação do Canal de Webcam (`TASK-09`, concluída no código):
* `app_tempo_real.py` delega cada frame e sua visibilidade ao `OrquestradorSessao`, que centraliza deltas, FSM, buffer e avaliação DTW.
* O HUD exibe a nota e o feedback da última repetição e a média da sessão. A seleção de exercício e o reset também usam o orquestrador.

---

## 5. Progresso da Sprint (`US-01`) — Concluída

O plano técnico detalhado está registrado em [`PLANO_SPRINT_US01.md`](./PLANO_SPRINT_US01.md). Todas as tasks foram finalizadas com sucesso:

* [x] **`[TASK-00]` Base Documental e Contexto:** `CONTEXTO_IA.md`, `DEVLOG.md`, `DIRETRIZES_DESENVOLVIMENTO.md`, `AGENTS.md` e `PLANO_SPRINT_US01.md` criados e versionados *(Commit `0afd9ee`)*.
* [x] **`[TASK-01]` Dependências e Proteção do Repositório:** `requirements.txt`, `.gitignore` atualizado e criação deste guia didático `EXPLICACAO_IA.md` *(Commit `c340b65`)*.
* [x] **`[TASK-02]` Geometria com Âncora de Ruído:** Função `calcular_deltas_angulares()` em `calculo_angulos.py` e primeiros testes automatizados em `tests/test_pipeline_pontuacao.py` *(Commit `7151ad3`)*.
* [x] **`[TASK-03]` Memória de Erros e Penalidades na FSM:** Evolução de `ExercicioBaseFSM` em `exercicios_fsm.py` com acumulador de erros por repetição, penalidades por exercício e 9 testes no `pytest` *(Commit `f085106`)*.
* [x] **`[TASK-04]` Padronização do DTW Único:** Módulo `dtw_evaluator.py` implementado com vetorização 3D, Sakoe-Chiba, `DTWResult` e 16 testes no `pytest` *(Commit `d02ac24`)*.
* [x] **`[TASK-05]` Recorte Uniforme dos Gabaritos:** Alinhamento dos JSONs com o mesmo segmentador canônico do aluno em `buffer_repeticao.py`, `gabarito.py`, `extrator_video.py` e 21 testes no `pytest` *(Commit `bdb8e02`)*.
* [x] **`[TASK-06]` Motor de Pontuação e Orquestrador Frame a Frame:** Criação de `avaliador_pontuacao.py` unificando notas, feedbacks, gamificação e sessão com 28 testes no `pytest` *(Commit `bdb8e02`)*.
* [x] **`[TASK-07]` Integração no Comparador de Vídeo CLI:** Extração de ângulos/visibilidade e avaliação da CLI pelo orquestrador, com suporte ao catálogo de exercícios *(Commit `76b4c0f`)*.
* [x] **`[TASK-08]` Demonstração Arquitetural:** Cenários sintéticos processados pelo `OrquestradorSessao`, com teste dos vereditos e resumo *(Commit `580cd8e`)*.
* [x] **`[TASK-09]` Integração Webcam em Tempo Real:** Pipeline do `app_tempo_real.py` conectado ao orquestrador e testado *(Commit `8773f75`)*.
* [x] **`[TASK-10]` Bateria de Testes End-to-End:** Validação dos critérios de aceite AC1 a AC7 e extensibilidade OCP *(Commit `af9b3b6`)*.
* [x] **`[TASK-11]` Gestão Viva de Logs e Contexto:** Devlog, contexto e plano da sprint mantidos rigorosamente sincronizados a cada commit *(Concluída)*.

---

## 5.1. Unificação do Back-end e Integração da API de IA (Sprint `US-02`)

Para transformar o motor matemático de IA em um serviço web consumível pelo aplicativo móvel Flutter, unificamos a camada de servidor:

1. **Serviço Central em Memória (`servico_ia_api.py`):**
   * Gerencia instâncias de `OrquestradorSessao` em memória RAM, isolando o estado de cada atleta por seu ID de usuário.
   * Decodifica imagens JPEG enviadas pelo celular diretamente na memória (sem salvar arquivos temporários no disco), garantindo resposta rápida e sem gargalo de I/O.
   * Oferece simulação canônica de repetições ideais ou com erros posturais para demonstrações imediatas.
2. **Rotas REST no FastAPI (`BD/api.py`):**
   * `POST /ia/reiniciar-sessao`: Inicializa a série para o exercício indicado.
   * `POST /ia/processar-frame`: Recebe fotogramas por multipart e retorna as métricas para o HUD (repetições, fase motora, alerta postural).
   * `POST /ia/simular-repeticao`: Executa uma repetição canônica instantânea para demonstrações da banca.
   * `GET  /ia/resumo-sessao`: Devolve o laudo completo e a pontuação técnica da série (`pontos_gamificacao`).
   * `POST /ia/finalizar-serie-e-pontuar`: Conecta diretamente os pontos da IA à tabela `usuarios` do Supabase, atualizando a sequência diária (*Streak*) e subindo a posição no *Leaderboard*.
3. **Guia Completo para o Front-end (`GUIA_INTEGRACAO_FRONT_IA.md`):**
   * Criado documento com exemplos prontos em Dart/Flutter para que a equipe de telas conecte a câmera e o HUD facilmente.
4. **Suíte Total de Testes:**
   * A suíte de pipeline avançou para **89 testes automatizados** em `test_pipeline_pontuacao.py` e **96 testes no total do motor de IA** aprovados com 100% de sucesso.

---

## 5.2. Como Eliminamos as Repetições Fantasma e Implementamos a Proteção de Hiperextensão

Durante testes reais com webcam, foram identificados dois problemas comuns em sistemas de visão computacional:
1. A IA incrementava repetições falsas ("fantasmas") mesmo com a pessoa parada em frente à câmera ou saindo do enquadramento;
2. O algoritmo não sabia se o braço/perna estava esticando normalmente ou hiperextendendo no sentido inverso (risco de lesão).

Para resolver isso de forma definitiva e robusta, criamos uma **blindagem em 4 camadas**:

### Camada 1: Portão de Presença e Visibilidade (`PresenceGate`)
* Quando o usuário sai da câmera ou os pontos corporais ficam escondidos, o sistema entra em modo de espera.
* A "memória de posição" (`referencia_deltas.clear()`) é limpa imediatamente. Assim, quando o atleta entra novamente na câmera em outra pose, a IA não compara a pose nova com a antiga de minutos atrás (o que antes gerava um salto fantasma de ângulo).

### Camada 2: Histerese e Zona de Amortecimento nas 7 FSMs
* Ruídos de vídeo e iluminação causam tremores naturais de +- 1.5 graus nos marcos anatômicos.
* Antes, se a pessoa estivesse na posição de repouso, qualquer tremor fazia a máquina de estados achar que o movimento começou e, no tremor seguinte, acusar repetição incompleta e somar repetição!
* Agora, a FSM possui uma **zona de amortecimento de saída**: se o usuário mal se mexeu e recuou, o sistema volta suavemente ao repouso sem gerar erro e sem contar repetição.

### Camada 3: Guardas Biomecânicas no Buffer (`DurationGuard` e `ROMGuard`)
* Uma repetição humana real não acontece em menos de 0.2 segundos e nem com menos de 15 graus de amplitude.
* O buffer avalia a repetição concluída sob duas réguas rígidas:
  1. **`DurationGuard`:** descarta ciclos com duração menor que 6 frames (~0.2s), filtrando estalos de ruído;
  2. **`ROMGuard`:** exige excursão angular real (>= 15 graus). Tremores parados são descartados silenciosamente sem sujar o histórico.

### Camada 4: Ângulos Orientados e Detecção de Hiperextensão Articular
* Usando o produto vetorial 2D no intervalo [-180 graus, +180 graus], a IA monitora o alinhamento das articulações.
* Se o praticante "travar" violentamente os cotovelos (no Tríceps Corda, Flexão Diamante e Remada) ou os joelhos (no Agachamento) além do alinhamento natural seguro (> 175 graus ou desvio retrógrado negativo), a IA emite o alerta imediato no HUD:  
  `ALERTA POSTURAL: Evite travar/hiperextender a articulação!`  
  aplicando uma penalidade pedagógica de 15 pontos para ensinar o praticante a manter a tensão nos músculos e proteger ligamentos e cartilagens.

---

## 6. Glossário Rápido de Termos

* **Landmark (Marco Anatômico):** Ponto cartesiano $(x, y, z)$ estimado no corpo humano (ex.: ponto 14 é o cotovelo direito).
* **FSM (Máquina de Estados Finitos):** Lógica matemática que organiza o movimento em etapas bem definidas (repouso, subida, pico, descida) e só transita quando certos ângulos são atingidos.
* **DTW (Dynamic Time Warping):** Algoritmo que compara séries temporais com velocidades diferentes, encontrando o menor caminho de divergência entre elas.
* **Janela de Sakoe-Chiba:** Restrição matemática no DTW que impede distorções de tempo absurdas (ex.: comparar o início de um movimento do aluno com o final do especialista).
* **Gabarito (Template Padrão Ouro):** Sequência temporal de referência gravada por um profissional, usada como a "resposta certa" do exercício.
* **ROM (Range of Motion / Amplitude Articular):** A variação em graus entre o ponto mínimo e o ponto máximo atingido por uma articulação durante o exercício.

---

## 7. Mapeamento dos Documentos do Projeto

| Documento | Para que serve? |
| :--- | :--- |
| **`EXPLICACAO_IA.md`** *(este documento)* | Guia didático de leitura humana sobre funcionamento, estado atual e planejamento. |
| **[`CONTEXTO_IA.md`](./CONTEXTO_IA.md)** | Documento técnico detalhado com especificações de classes, contratos e débitos técnicos. |
| **[`PLANO_SPRINT_US01.md`](./PLANO_SPRINT_US01.md)** | Plano de implementação técnica e divisão de tasks da sprint de pontuação (concluída). |
| **[`PLANO_SPRINT_US02_DEMO.md`](./PLANO_SPRINT_US02_DEMO.md)** | Plano técnico e tasks para a demo integrada Front + Backend + IA. |
| **[`DIRETRIZES_DESENVOLVIMENTO.md`](./DIRETRIZES_DESENVOLVIMENTO.md)** | Protocolo de Engenharia de Software (SOLID, testes, commits incrementais). |
| **[`DEVLOG.md`](./DEVLOG.md)** | Diário de bordo cronológico com histórico de alterações e decisões tomadas. |
| **[`AGENTS.md`](./AGENTS.md)** | Ponto de entrada e regras obrigatórias para agentes autônomos de IA. |
