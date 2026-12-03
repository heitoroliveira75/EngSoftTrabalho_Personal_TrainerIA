# Devlog — Personal Trainer IA (`Branch IA`)

> **Propósito:** Este documento registra de forma cronológica (do mais recente para o mais antigo) todas as alterações, Histórias de Usuário implementadas, tasks atômicas executadas, artefatos gerados, commits incrementais e decisões arquiteturais tomadas na frente de **IA e Estimação de Pose**.
>
> **Regra para Agentes e Desenvolvedores:** Toda nova entrega ou sessão de desenvolvimento **deve** adicionar uma entrada no topo da seção **"Histórico de Entradas"** (lendo apenas as primeiras 35 linhas deste arquivo para economizar tokens), seguindo o template abaixo, e mantendo os arquivos [`.ai_context.md`](./.ai_context.md) (raiz e subpastas afetadas) rigorosamente atualizados.
>
> **Portabilidade:** Todas as referências a arquivos neste repositório devem utilizar caminhos relativos à raiz (`./arquivo.py`), sendo vedado o uso de caminhos absolutos locais de máquina.

---

## Template para Novas Entradas

```markdown
### [Entrada #NNN] AAAA-MM-DD — [US-XX / Título da Entrega]
- **Objetivo / História de Usuário:** Breve descrição da história de usuário e do valor entregue.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-XX.1]` Descrição curta $\rightarrow$ **Artefatos:** `arquivo_a.py`, `tests/test_a.py`
  - `[TASK-XX.2]` Descrição curta $\rightarrow$ **Artefatos:** `arquivo_b.py`
- **Commits Incrementais Realizados:**
  - ` hash / tipo(escopo): mensagem do commit `
- **Decisões Técnicas e Observações:** Justificativas arquiteturais, trade-offs ou ajustes de parâmetros biomecânicos.
- **Estado Resultante / Próximos Passos:** O que ficou pronto e o que fica sugerido para a próxima iteração.
```

---

## Histórico de Entradas

### [Entrada #039] 2026-12-03 — Correção de Crash no Startup do APK Release Android (R8 + ML Kit)
- **Objetivo / História de Usuário:**
  - Corrigir falha crítica em que o APK release (`flutter build apk --release`) fechava imediatamente ao abrir no celular Android antes de carregar a primeira tela do Flutter.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-ANDROID-01]` Desativação de minificação R8 e resource shrinking no build `release` (`isMinifyEnabled = false`, `isShrinkResources = false`) para impedir a remoção dos construtores `<init>()` dos registrars do ML Kit (`CommonComponentRegistrar`, `VisionCommonRegistrar`, `PoseRegistrar`) utilizados via reflection pelo `MlKitInitProvider` no startup $\rightarrow$ **Artefatos:** `android/app/build.gradle.kts`.
  - `[TASK-ANDROID-02]` Declaração explícita de `<uses-permission android:name="android.permission.INTERNET" />` no manifesto principal Android $\rightarrow$ **Artefatos:** `android/app/src/main/AndroidManifest.xml`, `.ai_context.md`, `DEVLOG.md`.
- **Decisões Técnicas e Observações:**
  - Com AGP `9.1.0` e R8 ativo por padrão em builds release sem regras ProGuard dedicadas, o R8 removia `public void <init>()` dos componentes do Google ML Kit Pose Detection (evidenciado em `build/app/outputs/mapping/release/usage.txt`), provocando crash imediato no `MlKitInitProvider`. Optou-se pela desativação explícita de `isMinifyEnabled`/`isShrinkResources` em `release` para máxima estabilidade de ML Kit, CameraX e JNI.
- **Estado Resultante / Próximos Passos:**
  - Configuração Android corrigida; basta regerar o APK com `flutter build apk --release` (ou `flutter clean` + `flutter build apk --release`) e reinstalar no dispositivo.

### [Entrada #038] 2026-12-03 — Suíte de Stress Test, Concorrência e Benchmark Multi-Usuário (`tests/test_stress_simultaneo.py`)
- **Objetivo / História de Usuário:**
  - Garantir que o servidor FastAPI (`BD/api.py`), o motor biomecânico em memória (`ia/servico_ia_api.py` com FSM + Buffer + DTW), o streaming via WebSocket (`/ia/ws/{usuario_id}`), as salas de Treino em Dupla (`/dupla/*`) e a autenticação stateless com dispositivo único (`/auth/*`) suportem dezenas de usuários simultâneos sem vazamento de sessão, *race conditions*, degradação de latência (P50/P95/P99) ou consumo excessivo de memória RAM.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-STRESS-01]` Implementação da suíte de stress e benchmark concorrente (`ThreadPoolExecutor` + `tracemalloc` + percentis de latência P50/P95/P99) cobrindo 4 cenários de alta carga simultânea: (1) 40 atletas treinando 4 exercícios distintos no motor FSM+DTW; (2) 25 conexões WebSocket simultâneas transmitindo pacotes de ângulos e heartbeats; (3) 15 salas de Treino em Dupla (30 atletas) alternando turnos e calculando bônus cooperativo (+20%); e (4) 40 usuários autenticando com bloqueio de segundo aparelho e leitura concorrente de pontuação $\rightarrow$ **Artefatos:** `tests/test_stress_simultaneo.py`, `.ai_context.md`, `DEVLOG.md`.
- **Decisões Técnicas e Observações:**
  - A suíte foi projetada em modo híbrido: executa automaticamente no pipeline CI/CD via `pytest` (sem consumir cota nem poluir o banco de produção do Supabase) e também possui um modo CLI de relatório detalhado (`python tests/test_stress_simultaneo.py`) que exibe throughput (frames/s, msg/s, req/s), pico de memória RAM por sessão e latências P50/P95/P99.
- **Estado Resultante / Próximos Passos:**
  - Cobertura automatizada de carga e isolamento multi-usuário integrada à pasta `tests/` e pronta para execução contínua no GitHub Actions.

### [Entrada #037] 2026-12-02 — Integração Incremental de Melhorias das Branches (`origin/IA` e `origin/Teste_frontend_arthur`) na `Banco-de-Dados`
- **Objetivo / História de Usuário:**
  - Consolidar na branch `Banco-de-Dados` todos os incrementos ainda ausentes provenientes das demais branches do GitHub (após auditoria completa incluindo `origin/Main`), trazendo correções de botões/textos, alternância de visibilidade de senha, otimização da visualização de perfil de amigos e a expansão do motor biomecânico de 12 para 23 exercícios com debounce postural, simetria bilateral e blindagem MediaPipe.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-MERGE-UI-AUTH]` Adição de botão mostrar/ocultar senha nas 4 telas de senha, remoção dos links duplicados `'Faça login.'` em rosa, remoção dos botões sociais placeholder no cadastro, correção da paleta de cores das estatísticas no perfil e remoção do botão legado `'TREINAR'` sem câmera $\rightarrow$ **Artefatos:** `lib/screens/login_screen.dart`, `lib/screens/cadastro_screen.dart`, `lib/screens/change_password_screen.dart`, `lib/screens/redefinir_senha_screen.dart`, `lib/screens/esqueceu_senha_screen.dart`, `lib/screens/profile_screen.dart`, `lib/screens/treino_selecionado_screen.dart`.
  - `[TASK-MERGE-UI-SOCIAL]` Port de loading inicial sem flicker, parâmetros de pré-preenchimento (`isAmigoConfirmado`, `posicaoGlobalInicial`, `posicaoAmigosInicial`) e cache social curto em memória (45s) com `invalidarCacheSocial()`, preservando privacidade Opção B e cópia de treinos $\rightarrow$ **Artefatos:** `lib/screens/friend_profile_screen.dart`, `lib/screens/amigos_screen.dart`, `lib/screens/leaderboard_screen.dart`.
  - `[TASK-MERGE-IA-23EX]` Importação de 11 novos exercícios biomecânicos (`puxada_frontal`, `crucifixo_reto`, `rosca_scott`, `crucifixo_invertido`, `elevacao_frontal`, `rosca_alternada`, `triceps_pulley`, `mergulho_banco`, `abdominal_supra`, `elevacao_pernas`, `supino_inclinado_halteres`), 11 novos gabaritos JSON e 3 gabaritos refinados (`elevacao_lateral`, `rosca_martelo`, `triceps_frances`), além de debounce postural (3 frames), simetria bilateral (20°), blindagem MediaPipe (`model_asset_buffer`), janela HD redimensionável no app tempo real e novos testes automatizados $\rightarrow$ **Artefatos:** `Gabaritos/gabarito_especialista_*.json`, `ia/exercicios_fsm.py`, `ia/gabarito.py`, `ia/avaliador_pontuacao.py`, `ia/servico_ia_api.py`, `ia/extrator_video.py`, `ia/app_tempo_real.py`, `tests/test_pipeline_pontuacao.py`.
  - `[TASK-MERGE-FLUTTER-IA]` Expansão do mapeamento de exercícios no app para todos os 23 exercícios da IA e suporte de extração `quadril`/`joelho` para `abdominal_supra` e `elevacao_pernas` no `PoseService` $\rightarrow$ **Artefatos:** `lib/screens/treino_selecionado_screen.dart`, `lib/screens/lobby_dupla_screen.dart`, `lib/services/pose_service.dart`.
- **Decisões Técnicas e Observações:**
  - `origin/Main` foi avaliada e confirmada sem incrementos líquidos frente ao ancestral comum `6f252b4` (commits de teste foram revertidos em `188cdfe`).
  - Preservadas integralmente as garantias exclusivas de `Banco-de-Dados`: `ISOMETRICO = True` na `PranchaAbdominal`, guardas de isometria/retorno precoce em `ia/buffer_repeticao.py`, proteção `try/except` no `ServicoIA`, resolução de caminhos em `ia/` e `Gabaritos/`, privacidade Opção B, cópia de treinos e auto-login com wake-up do Render.
  - Validação da suíte automatizada (`pytest`, `flutter analyze`, `flutter test`) delegada ao CI do GitHub Actions conforme diretriz do projeto.
- **Estado Resultante / Próximos Passos:**
  - Branch `Banco-de-Dados` sincronizada com 23 exercícios biomecânicos e todas as melhorias de UI/UX das branches irmãs; pronta para revisão final, commit e push para disparo do CI.

### [Entrada #036] 2026-11-25 — Reorganização Estrutural da Raiz do Repositório (`ia/`, `docs/`, `legado/`)
- **Objetivo / História de Usuário:**
  - Limpar e estruturar o diretório base do repositório, movendo scripts do motor de IA, documentações humanas/planos de sprint e arquivos legados para pastas dedicadas (`ia/`, `docs/` e `legado/`), mantendo na raiz apenas os arquivos essenciais de build e configuração (Flutter, Docker, Render, Pytest, `README.md`, `DEVLOG.md`, `.ai_context.md`) sem quebrar importações, testes ou deploy.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-ORG-IA]` Migração dos 11 módulos Python ativos de IA e dos 2 modelos `.task` do MediaPipe para `ia/`, ajustando a resolução de `sys.path` em `BD/api.py`, `pytest.ini` e `tests/*`, além da busca resiliente de `Gabaritos/` e modelos `.task` em `ia/gabarito.py` e `ia/extrator_video.py` $\rightarrow$ **Artefatos:** `ia/*`, `BD/api.py`, `pytest.ini`, `tests/test_pipeline_pontuacao.py`, `tests/test_isolamento_sessao_multiusuario.py`.
  - `[TASK-ORG-DOCS-LEGADO]` Migração de 15 arquivos de documentação humana, planos de sprint e diagramas `.png` para `docs/` (atualizando links em `README.md`) e de 8 arquivos históricos/experimentos para `legado/` $\rightarrow$ **Artefatos:** `docs/*`, `legado/*`, `README.md`, `.ai_context.md`, `BD/.ai_context.md`, `.agents/rules/project-rules.md`.
- **Decisões Técnicas e Observações:**
  - O `BD/api.py` (executado com `rootDir: BD` no Render e da raiz no Docker/Pytest) agora injeta `RAIZ_REPOSITORIO / "ia"` no `sys.path`, permitindo que todas as importações entre `BD/api.py` e os módulos internos de `ia/` funcionem de forma transparente em qualquer diretório de trabalho.
- **Estado Resultante / Próximos Passos:**
  - Pasta raiz enxuta com apenas 13 arquivos de configuração essenciais; todos os testes automatizados (`pytest`) e análise estática (`flutter analyze`) validados sem quebras.

### [Entrada #035] 2026-11-24 — Privacidade de Perfil (Público/Privado — Opção B) e Visualização/Cópia de Treinos no Perfil do Atleta
- **Objetivo / História de Usuário:**
  - Permitir que o usuário configure seu perfil como **Público** ou **Privado (Apenas Amigos)** nas configurações de conta e que, ao abrir o perfil de outro atleta (`FriendProfileScreen`) pelo Ranking ou pela tela de Amigos, veja sua sequência, posição nos rankings e possa visualizar e copiar os treinos personalizados desse atleta para "Meus Treinos" (respeitando a Opção B: se o perfil for privado, apenas amigos confirmados podem ver e copiar os treinos).
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-DB-PRIVACY-RLS]` Criação do script SQL idempotente adicionando `perfil_publico BOOLEAN NOT NULL DEFAULT TRUE` em `public.usuarios`, funções auxiliares (`sao_amigos_confirmados`, `pode_visualizar_treinos_usuario`), políticas RLS para `usuarios`, `treinos` e `treino_exercicios`, e RPCs `SECURITY DEFINER` (`alterar_privacidade_perfil`, `obter_perfil_atleta`, `listar_treinos_atleta_visiveis`) $\rightarrow$ **Artefatos:** `BD/script_privacidade_e_copia_treinos.sql`.
  - `[TASK-API-PRIVACY-COPY]` Atualização de `ver_perfil`, `editar_perfil`, `listar_treinos` e adição de `copiar_treino_atleta` em `BD/main.py`, além das rotas `GET /perfil/{usuario_id}`, `PUT /perfil/{usuario_id}`, `GET /treinos/usuario/{usuario_id}` e `POST /treinos/copiar` em `BD/api.py` com suporte a `solicitante_id` e verificação de privacidade Opção B $\rightarrow$ **Artefatos:** `BD/main.py`, `BD/api.py`.
  - `[TASK-FE-PRIVACY-COPY]` Adição do switch de privacidade ("Perfil Público" / "Perfil Privado - Apenas Amigos") em `lib/screens/profile_screen.dart` e da seção "Treinos de [Atleta]" em `lib/screens/friend_profile_screen.dart` com modal de detalhes dos exercícios, bloqueio visual para não-amigos quando o perfil é privado e botão "Copiar" para clonar o treino diretamente para "Meus Treinos" $\rightarrow$ **Artefatos:** `lib/services/api_service.dart`, `lib/screens/profile_screen.dart`, `lib/screens/friend_profile_screen.dart`.
- **Decisões Técnicas e Observações:**
  - Implementados fallbacks resilientes em `BD/main.py` e `lib/services/api_service.dart` para que o aplicativo funcione perfeitamente tanto com as novas RPCs e políticas RLS do script SQL quanto em instâncias onde a migração ainda esteja sendo aplicada.
- **Estado Resultante / Próximos Passos:**
  - Controle de privacidade (Opção B) e cópia de treinos entre atletas 100% integrados no banco, backend FastAPI e app Flutter.

### [Entrada #034] 2026-11-24 — Mesclagem Multi-Branch (IA, review_frontend e Teste_frontend_arthur) e Higienização de Redundâncias
- **Objetivo / História de Usuário:**
  - Mesclar na branch `Banco-de-Dados` todas as evoluções incrementais feitas pela equipe nas branches `origin/IA`, `origin/review_frontend` e `origin/Teste_frontend_arthur`, preservando as regras de negócio atuais e removendo arquivos duplicados ou obsoletos do repositório.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-MERGE-IA-12EX]` Incorporação de 5 novos exercícios (`PuxadaAltaHalteres`, `RoscaMartelo`, `TricepsFrances`, `PuxadaAltaCostas` e `PranchaAbdominal`) e seus respectivos gabaritos JSON em `Gabaritos/`, além de ângulos orientados com sinal (`calcular_angulo_orientado`), histerese direcional, detecção de hiperextensão articular, guardas biomecânicas (`DurationGuard` e `ROMGuard` com suporte a exercícios isométricos) e alinhamento de baseline no DTW $\rightarrow$ **Artefatos:** `calculo_angulos.py`, `buffer_repeticao.py`, `exercicios_fsm.py`, `gabarito.py`, `dtw_evaluator.py`, `avaliador_pontuacao.py`, `app_tempo_real.py`, `Gabaritos/*.json`, `tests/test_pipeline_pontuacao.py`.
  - `[TASK-MERGE-FE-ARTHUR-JOAO]` Integração da nova tela de perfil de amigo/atleta (`lib/screens/friend_profile_screen.dart`), navegação a partir de `amigos_screen.dart` e `leaderboard_screen.dart` (preservando ordenação alfabética, Nome + 1 Sobrenome e Top 15 Global), ajustes de overflow com `Wrap`, limpeza de código mockado redundante (`bancoDeTreinos`) em `opcao_treinos_screen.dart` e expansão do `PoseService` on-device para os 12 exercícios $\rightarrow$ **Artefatos:** `lib/screens/friend_profile_screen.dart`, `lib/screens/amigos_screen.dart`, `lib/screens/leaderboard_screen.dart`, `lib/screens/criar_exercicio_screen.dart`, `lib/screens/opcao_treinos_screen.dart`, `lib/screens/camera_treino_screen.dart`, `lib/screens/treino_selecionado_screen.dart`, `lib/screens/lobby_dupla_screen.dart`, `lib/services/pose_service.dart`, `test/treinos_test.dart`, `android/gradle.properties`.
  - `[TASK-CLEANUP-REPO]` Exclusão da pasta duplicada `Códigos/`, dos 7 JSONs de gabarito duplicados na raiz (consolidados em `Gabaritos/`) e de arquivos obsoletos em `BD/` (`BD/main_old.py`, `BD/cadastrar_exercicios.py`, `BD/popular_banco_ia.py`, `BD/cadastrar_exercicios_supabase.sql`, `BD/guia_api`), mantendo intactos todos os arquivos legados protegidos pela Regra 5.
- **Estado Resultante / Próximos Passos:**
  - Repositório unificado, limpo e homologado com 12 exercícios biomecânicos, perfil de amigos/atletas e suíte de testes atualizada.

### [Entrada #033] 2026-11-11 — Ordenação Alfabética de Amigos na Tela de Amigos e Backend
- **Objetivo / Problema Relatado:**
  - Exibir os nomes dos amigos em ordem alfabética na tela de Amigos (`lib/screens/amigos_screen.dart`) para facilitar a localização e a busca.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-FRIENDS-SORT-01]` Implementação de `_ordenarPorNome()` em `lib/screens/amigos_screen.dart` aplicada às listas `_meusAmigos`, `_solicitacoesPendentes` e `_resultadosBusca`, além de ordenação alfabética em `listar_amigos()` e `buscar_usuarios()` em `BD/main.py` $\rightarrow$ **Artefatos:** `lib/screens/amigos_screen.dart`, `BD/main.py`, `.ai_context.md`, `lib/screens/.ai_context.md`, `BD/.ai_context.md`, `DEVLOG.md`.
- **Decisões Técnicas e Observações:**
  - A ordenação é *case-insensitive* (`toLowerCase()` / `.lower()`) e realizada tanto na resposta do backend quanto na camada de estado da UI para garantir consistência independentemente da rota/fallback utilizado.
- **Estado Resultante / Próximos Passos:**
  - Lista de amigos, solicitações e resultados de busca exibidos em ordem alfabética.

---

### [Entrada #032] 2026-11-11 — Ajustes no Leaderboard: Pontuação no Card "Sua Posição Atual" e Limite Top 15 no Ranking Global
- **Objetivo / Problema Relatado:**
  - Na tela de Leaderboard (`lib/screens/leaderboard_screen.dart`), o card superior **"Sua Posição Atual"** não estava exibindo a pontuação real do usuário (que aparecia apenas na linha do próprio usuário na tabela inferior).
  - Na aba de classificação **Global**, limitar a exibição da tabela aos **15 primeiros colocados** (`Top 15`), mantendo a exibição de **todos os participantes** na aba **Amigos**.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-LEADERBOARD-SCORE-01]` Inicialização de `_meusPontos` com o cache de `ApiService`, sincronização de `_meusPontos` e `_minhaSequencia` a partir da entrada do próprio usuário (`is_me == true`) retornada nas listas `_globalLeaderboard` / `_amigosLeaderboard` e padronização visual da exibição de pontos e streak no card **"Sua Posição Atual"** $\rightarrow$ **Artefatos:** `lib/screens/leaderboard_screen.dart`.
  - `[TASK-LEADERBOARD-TOP15-02]` Aplicação do recorte `itensOrdenados.take(15).toList()` exclusivamente na aba **Global** (`!isAmigosTab`), preservando o cálculo da posição real do usuário no card superior e mantendo a lista completa na aba **Amigos** $\rightarrow$ **Artefatos:** `lib/screens/leaderboard_screen.dart`, `.ai_context.md`, `lib/screens/.ai_context.md`, `DEVLOG.md`.
- **Decisões Técnicas e Observações:**
  - O cálculo de `posicaoEfetiva` do card superior continua sendo feito sobre `itensOrdenados` (lista completa) antes do recorte de `itensExibidos` para 15 itens na aba Global, garantindo que o usuário veja sua posição real no ranking global mesmo quando estiver abaixo do 15º lugar.
- **Estado Resultante / Próximos Passos:**
  - Card **"Sua Posição Atual"** exibe pontuação e ofensiva sincronizadas com a tabela inferior; aba **Global** exibe apenas o Top 15 e aba **Amigos** exibe todos os amigos.

---

### [Entrada #031] 2026-11-11 — Auto-Login com Estado de Carregamento na Tela Inicial e Despertar Automático do Render
- **Objetivo / Problema Relatado:**
  - Quando o aplicativo era aberto com o servidor do Render em hibernação (*cold start*), pular direto para a `HomeScreen` fazia as consultas expirarem em 10 segundos sem token renovado, exibindo apenas valores de placeholder (`Atleta` / `0`).
  - Garantir que o app sempre inicie na `LoginScreen`, guarde as credenciais localmente e entre automaticamente em estado de carregamento ao abrir, insistindo até acordar o servidor do Render e receber a credencial válida do Supabase e os dados reais do usuário antes de liberar a `HomeScreen`.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-AUTH-COLDBOOT-01]` Inicialização na rota `/login` em `lib/main.dart`, persistência de credenciais (`salvarCredenciaisLocais`, `obterCredenciaisSalvas`, `limparCredenciaisLocais`) e loop de *retry* com `acordarServidor()` (`/health`) + sincronização prévia de `verPontuacao` em `fazerLogin`, além de ampliação dos timeouts de leitura para 45s $\rightarrow$ **Artefatos:** `lib/main.dart`, `lib/services/api_service.dart`.
  - `[TASK-LOGIN-AUTOLOAD-02]` Implementação de `_verificarAutoLogin()` em `lib/screens/login_screen.dart` que preenche e-mail/senha salvos, ativa imediatamente o estado `_carregando = true` com feedback visual de progresso (`_mensagemStatus`) e só navega para `HomeScreen` após confirmação do servidor e do Supabase, além de reconhecimento do `token_dispositivo_atual` em `BD/main.py` e `BD/api.py` para evitar falso bloqueio de sessão no mesmo aparelho $\rightarrow$ **Artefatos:** `lib/screens/login_screen.dart`, `BD/main.py`, `BD/api.py`, `.ai_context.md`, `lib/screens/.ai_context.md`, `BD/.ai_context.md`, `DEVLOG.md`.
- **Estado Resultante:** O aplicativo guarda as credenciais, abre na tela inicial em estado de carregamento acordando o Render automaticamente e só entra na `HomeScreen` quando o servidor responde com a sessão autenticada do Supabase e as pontuações reais.

### [Entrada #030] 2026-11-10 — Formatação de Nomes (1 Nome + 1 Sobrenome) e Botão de Ícone para Treino em Dupla em Amigos
- **Objetivo / História de Usuário:**
  - Evitar que nomes longos quebrem linha nos cards da lista de amigos adicionados, exibindo apenas 1 nome + 1 sobrenome após o amigo ser adicionado (mantendo o nome completo nas abas de busca e solicitações), e remover o texto `"Dupla"` ao lado do ícone de treino para deixar apenas um botão compacto de ícone de treino em dupla.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-UI-AMIGOS-01]` Criação do helper `_formatarNomeCurto()` em `_AmigosScreenState` para exibir os dois primeiros nomes com `maxLines: 1` e `TextOverflow.ellipsis` em `_buildAbaMeusAmigos()`, preservando o nome completo em `_buildAbaBuscar()` e `_buildAbaSolicitacoes()`, e substituição do `ElevatedButton.icon` com texto `'Dupla'` por `IconButton` estilizado em verde neon (`#00E676`) apenas com o ícone `Icons.fitness_center` $\rightarrow$ **Artefatos:** `lib/screens/amigos_screen.dart`, `lib/screens/.ai_context.md`, `.ai_context.md`.
  - `[TASK-FIX-MERGE-02]` Correção de blocos duplicados deixados por resolução de conflito de merge anterior (`83f804d`) que causavam erro de sintaxe no `flutter analyze` $\rightarrow$ **Artefatos:** `lib/screens/criar_exercicio_screen.dart`, `lib/screens/home_screen.dart`, `lib/screens/login_screen.dart`.
- **Commits Incrementais Realizados:**
  - ` c6cea69 / feat(ui): exibe nome + 1 sobrenome nos amigos adicionados e botao icone de treino em dupla `
  - ` fix(ui): corrige erros de sintaxe de merge em criar_exercicio_screen, home_screen e login_screen `
- **Decisões Técnicas e Observações:**
  - Na `lib/screens/home_screen.dart`, a saudação inicial já extrai apenas o primeiro nome via `nome.split(' ')[0]`. Na `lib/screens/amigos_screen.dart`, o nome completo continua sendo passado para diálogos e ações de convite/remoção, restringindo a abreviação (`partes.take(2).join(' ')`) exclusivamente à exibição visual do card de amigos já adicionados.
- **Estado Resultante / Próximos Passos:**
  - Cards da aba "Amigos" mais limpos e resistentes a nomes compridos sem comprimir os botões de ação.

### [Entrada #029] 2026-11-09 — Padronização Visual de Cores nas Telas Principais (Preto, Cinza Carbono e Verde Neon)
- **Objetivo / História de Usuário:**
  - Eliminar painéis brancos e cores aleatórias/destoantes (roxo `#8A5CF5` / `#9E7AFF`, azul `#2196F3` / `#29B6F6` / `#64B5F6` e rosa `#E91E63`) nas telas principais do aplicativo, padronizando a identidade visual em tons de preto/grafite (`#0D1117`), cinza carbono (`#1E232A` / `#2D3139`) e verde neon (`#00E676`), preservando as cores semânticas de ícones (raio/estrela em dourado/âmbar `#FFD700` / `#FFB300` e fogo em vermelho `#FF5252`) e nivelando a altura vertical dos cards de métricas na `HomeScreen`.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-UI-PERFIL-01]` Substituição do painel branco, avatar roxo e textos azuis por card em cinza carbono (`#1E232A`), borda sutil (`Colors.white12`), avatar e métricas com destaque em verde neon (`#00E676`) e tipografia em branco/cinza claro nas telas de Perfil, Alterar Nome e Alterar Senha $\rightarrow$ **Artefatos:** `lib/screens/profile_screen.dart`, `lib/screens/change_name_screen.dart`, `lib/screens/change_password_screen.dart`.
  - `[TASK-UI-TREINOS-HOME-02]` Padronização dos cards de métricas (com `IntrinsicHeight`, `CrossAxisAlignment.stretch` e `FittedBox` em uma linha para altura vertical idêntica entre "Pontos Semana", "Dias Seguidos" e "Recorde Dias", mantendo raio em `#FFD700` e fogo em `#FF5252`), hub de treinos (mantendo estrela de "Treinos Padrões" e raio em `#FFB300`), seleção de dificuldade, listagem de treinos, detalhes do treino e criação de exercícios para superfícies em cinza carbono (`#1E232A` / `#2D3139`) e acentos em verde neon (`#00E676`) $\rightarrow$ **Artefatos:** `lib/screens/home_screen.dart`, `lib/screens/training_menu_screen.dart`, `lib/screens/dificuldade_treino_screen.dart`, `lib/screens/opcao_treinos_screen.dart`, `lib/screens/treino_selecionado_screen.dart`, `lib/screens/criar_exercicio_screen.dart`.
  - `[TASK-UI-AUTH-03]` Padronização dos campos de entrada (de fundo branco para cinza carbono `#1E232A` com foco em `#00E676`), botões primários e links de navegação (de rosa `#E91E63` para verde neon `#00E676`) no fluxo de autenticação $\rightarrow$ **Artefatos:** `lib/screens/login_screen.dart`, `lib/screens/cadastro_screen.dart`, `lib/screens/esqueceu_senha_screen.dart`, `lib/screens/redefinir_senha_screen.dart`.
- **Decisões Técnicas e Observações:**
  - Refatoração estritamente visual (`BoxDecoration`, `TextStyle`, `InputDecoration`, `ElevatedButton.styleFrom`), preservando integralmente o estado, rotas e integração com `ApiService`.
- **Estado Resultante / Próximos Passos:**
  - Todas as telas principais seguem de forma coesa a paleta escura (`#0D1117`), cinza carbono (`#1E232A` / `#2D3139`) e verde neon (`#00E676`).

### [Entrada #028] 2026-11-09 — Correção de Leitura e Atualização de Pontuações e Streak sob RLS Stateless
- **Objetivo / Problema Relatado:**
  - Após a refatoração de isolamento stateless da `[Entrada #025]`, o cliente global `supabase` passou a operar sem o JWT do usuário logado (papel `anon`), fazendo com que o Row-Level Security (RLS) da tabela `public.usuarios` retornasse `data=[]` em `ver_pontuacao` e `ver_perfil`, zerando a pontuação e o streak de dias na `HomeScreen` e na `ProfileScreen`.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-RLS-CLIENT-DB-01]` Criação da fábrica `criar_cliente_db(token)` em `BD/supabase_client.py` (injetando `postgrest.auth(token)` em instância efêmera por requisição) e do resolvedor `_obter_cliente_db(usuario_id, token)` em `BD/main.py` $\rightarrow$ **Artefatos:** `BD/supabase_client.py`, `BD/main.py`.
  - `[TASK-PONTUACAO-STREAK-02]` Uso do cliente PostgREST autenticado por usuário e fallback via RPC `SECURITY DEFINER` em `ver_pontuacao`, `ver_perfil`, `editar_perfil`, `adicionar_pontuacao_diaria`, `atualizar_sequencia`, `atualizar_maior_sequencia`, `atualizar_checagem`, `fazer_login` e `obter_usuario_atual`, além de propagação do header `Authorization` em `BD/api.py` e hidratação inicial em `lib/screens/home_screen.dart` e `lib/services/api_service.dart` $\rightarrow$ **Artefatos:** `BD/main.py`, `BD/api.py`, `lib/services/api_service.dart`, `lib/screens/home_screen.dart`.
  - `[TASK-TEST-RLS-STATELESS-03]` Inclusão do teste de regressão `test_pontuacao_e_streak_nao_zeram_com_rls_stateless` simulando bloqueio RLS no cliente anônimo e leitura real via JWT isolado $\rightarrow$ **Artefato:** `tests/test_isolamento_sessao_multiusuario.py`.
- **Estado Resultante:** Pontuações (`diária`, `semanal`, `total`) e sequência de dias (`sequencia`, `maior_sequencia`) carregadas e persistidas com exatidão para cada usuário logado, mantendo 100% do isolamento multi-usuário stateless.

### [Entrada #027] 2026-11-09 — Unificação de Agentes/Skills em `.agents/`, Remoção de Redundâncias e Otimização de Tokens
- **Objetivo / História de Usuário:**
  - Eliminar conflitos e redundâncias entre o `AGENTS.md` da raiz e a pasta `.agents/`, centralizar todos os agentes, skills e rules em `.agents/` e unificar 100% do contexto técnico nos arquivos `.ai_context.md` para leitura ultrarrápida com baixo consumo de tokens.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-AGENTS-01]` Remoção do `AGENTS.md` da pasta raiz e criação da regra global enxuta em `.agents/rules/project-rules.md` registrada no `.agents/config.json` $\rightarrow$ **Artefatos:** `.agents/rules/project-rules.md`, `.agents/config.json`.
  - `[TASK-AGENTS-02]` Desduplicação e enxugamento dos agentes (`context-navigator`, `code-architect`) e skills (`ai-context`, `human-context`), configurando atualização automática obrigatória de `<pasta>/.ai_context.md`, `/.ai_context.md` e topo do `DEVLOG.md` (leitura parcial das linhas 1–35) $\rightarrow$ **Artefatos:** `.agents/agents/context-navigator/agent.md`, `.agents/agents/code-architect/agent.md`, `.agents/skills/ai-context/SKILL.md`, `.agents/skills/human-context/SKILL.md`.
  - `[TASK-CONTEXT-03]` Consolidação dos contratos do motor biomecânico (`IA_BIOMECHANICS_CONTRACTS`), rotas `/ia/*`, WebSocket e Treino em Dupla na malha `.ai_context.md` $\rightarrow$ **Artefatos:** `.ai_context.md`, `BD/.ai_context.md`, `lib/screens/.ai_context.md`, `DEVLOG.md`.
- **Estado Resultante:** Nenhum agente na pasta raiz; agentes e skills sem redundância em `.agents/`; atualização automática garantida para todos os `.ai_context.md` e para o topo do `DEVLOG.md`.

### [Entrada #026] 2026-11-09 — Migração da Execução de Testes para GitHub Actions e Atualização das Regras de Agentes
- **Objetivo / História de Usuário:**
  - Alterar a configuração dos agentes de IA (`AGENTS.md`, `DIRETRIZES_DESENVOLVIMENTO.md` e `.agents/agents/code-architect/agent.md`) para que os testes do projeto não sejam mais executados localmente a cada modificação de código, delegando essa verificação automatizada para o **GitHub Actions**.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-CI-AGENTS-01]` Atualização das regras de agentes para desativar a execução local obrigatória de testes a cada modificação, definindo que a validação ocorre via GitHub Actions (salvo solicitação explícita do usuário) $\rightarrow$ **Artefatos:** `./AGENTS.md`, `./DIRETRIZES_DESENVOLVIMENTO.md`, `./.agents/agents/code-architect/agent.md`, `./.ai_context.md`.
  - `[TASK-CI-WORKFLOW-02]` Criação do workflow oficial do GitHub Actions com dois jobs paralelos (`testes-python` rodando `pytest -v` em Python 3.12 e `testes-flutter` rodando `flutter analyze` e `flutter test` em Flutter stable) acionados em `push`, `pull_request` e `workflow_dispatch`, além de inclusão explícita de `httpx` nas dependências $\rightarrow$ **Artefatos:** `./.github/workflows/ci.yml`, `./requirements.txt`.
- **Estado Resultante:** Agentes configurados para não rodar testes localmente a cada alteração e pipeline de CI no GitHub Actions pronto e ativo.

### [Entrada #025] 2026-11-05 — Correção Crítica de Isolamento de Sessão Multi-Usuário (Stateless Auth)
- **Objetivo / Problema Relatado:**
  - Quando múltiplos usuários faziam login simultaneamente no aplicativo (ex.: 4 atletas logando na mesma janela de tempo), todos os aparelhos passavam a exibir a conta, o nome e os dados do último usuário autenticado (ex.: "Ramon").
  - **Diagnóstico Técnico:** O servidor FastAPI compartilhava uma única instância global `supabase` em memória (`BD/supabase_client.py`). Ao executar `supabase.auth.sign_in_with_password(...)` em `fazer_login`, o cliente `supabase-py` armazenava a sessão do último usuário logado na memória do servidor e sobrescrevia o header global `Authorization` do cliente PostgREST. Em seguida, a `HomeScreen` do Flutter invocava `ApiService().obterUsuarioAtual()` (`GET /auth/usuario-atual`) a cada build; como o backend chamava `supabase.auth.get_user()` sem ler o token JWT do header `Authorization`, o servidor devolvia o usuário "Ramon" para todos os aparelhos, e o `ApiService` sobrescrevia `idUsuarioLogado` e `usuarioLogado` localmente nos celulares dos outros atletas.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-AUTH-ISOLATION-01]` Isolamento Stateless de Clientes Auth no Backend: Configuração de `ClientOptions(auto_refresh_token=False, persist_session=False)` e criação da fábrica `criar_cliente_auth()` em `./BD/supabase_client.py`; refatoração de `fazer_login`, `criar_conta`, `deslogar_perfil`, `obter_usuario_atual`, `redefinir_senha_com_codigo`, `alterar_senha`, `ver_perfil`, `editar_perfil` e `criar_treino` em `./BD/main.py` e extração explícita do header `Authorization: Bearer <token>` em `./BD/api.py` $\rightarrow$ **Artefatos:** `./BD/supabase_client.py`, `./BD/main.py`, `./BD/api.py`.
  - `[TASK-AUTH-ISOLATION-02]` Blindagem de Sessão Local no App Flutter: Proteção contra colisão de IDs em `obterUsuarioAtual`, `verPerfil` e `verPontuacao` em `./lib/services/api_service.dart`, e remoção do `FutureBuilder` redundante na árvore de build de `./lib/screens/home_screen.dart` $\rightarrow$ **Artefatos:** `./lib/services/api_service.dart`, `./lib/screens/home_screen.dart`.
  - `[TASK-AUTH-ISOLATION-03]` Suíte de Testes de Isolamento Multi-Usuário: Criação de testes automatizados simulando 4 usuários logando simultaneamente (com "Ramon" por último), tentativa de acesso sem token e logout isolado $\rightarrow$ **Artefato:** `tests/test_isolamento_sessao_multiusuario.py`.
  - `[TASK-AUTH-SINGLE-DEVICE]` Controle de Dispositivo Único Ativo por Conta: Detecção de conta já conectada em outro aparelho (`ja_conectado: True`) no login com modal de confirmação em `./lib/screens/login_screen.dart` ("Desconectar outro e entrar" via `forcar_login: True`), invalidação automática da sessão do dispositivo antigo (`sessao_encerrada: True`) e liberação imediata no logout $\rightarrow$ **Artefatos:** `./BD/main.py`, `./BD/api.py`, `./lib/services/api_service.dart`, `./lib/screens/login_screen.dart`, `./lib/screens/home_screen.dart`, `tests/test_isolamento_sessao_multiusuario.py`.
- **Estado Resultante:** Sessões 100% isoladas por token JWT/ID de usuário tanto no servidor quanto no cliente móvel, com bloqueio de login simultâneo na mesma conta e opção de desconectar o aparelho anterior; todos os testes de isolamento e `flutter analyze` aprovados.

### [Entrada #024] 2026-11-04 — Criação e Aplicação do Ícone Oficial: Chevron Atlético (Padrão Nike / Gymshark)
- **Objetivo / Demanda:**
  - Criar um ícone de identidade visual esportiva, minimalista e sóbria para o **PersonAI**, inspirado no padrão estético da Nike Training Club e Gymshark (fundo preto absoluto `#000000` com emblema plano 2D em branco puro sólido `#FFFFFF`).
  - Adoção do **Chevron Atlético Duplo** apontando para cima (`∧`), simbolizando a flexão de força biomecânica, contração muscular e superação física contínua sem artifícios ou exageros de IA.
  - Aplicar e embutir o ícone no aplicativo móvel em todas as densidades de tela do Android (`mipmap-mdpi`, `hdpi`, `xhdpi`, `xxhdpi`, `xxxhdpi`) e compilar novo binário `.apk`.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-ICON-GEN]` Geração da arte vetorial plana 2D do Chevron Atlético $\rightarrow$ **Artefato:** `assets/icon/app_icon.png`.
  - `[TASK-ICON-MIPMAPS]` Redimensionamento em 5 densidades para o Android via OpenCV $\rightarrow$ **Artefatos:** `android/app/src/main/res/mipmap-*/ic_launcher.png`.
  - `[TASK-ICON-BUILD-APK]` Recompilação do aplicativo móvel para gerar o executável com o novo ícone instalado $\rightarrow$ **Artefato:** `./app-debug.apk`.
- **Commits Incrementais:**
  - `8bd058e` / `feat(app): adiciona novo icone personalizado do aplicativo PersonAI`
  - `a6f2dad` / `style(app): atualiza icone do app para versao minimalista e sobria`
  - `67905c4` / `style(app): adota monograma 'P' escultural em titanio fosco como icone oficial`
  - `02cf4db` / `style(app): implementa icone oficial chevron atletico no padrao Nike`
- **Estado Resultante:** O aplicativo agora conta com identidade esportiva autêntica, limpa e com alto impacto visual de alto nível.

### [Entrada #023] 2026-11-04 — Integração dos Novos Exercícios da Branch IA, Organização de Arquivos e Suporte no App Flutter
- **Objetivo / História de Usuário:**
  - Trazer as atualizações desenvolvidas pela equipe de IA na branch `IA` do GitHub para a branch de produção `Banco-de-Dados`, expandindo o catálogo motor de 3 para **7 exercícios biomecânicos completos**:
    1. `desenvolvimento_ombro` (ID 1 / 16) — Desenvolvimento com Halteres;
    2. `agachamento` (ID 2 / 11) — Agachamento Livre;
    3. `rosca_biceps` (ID 3 / 20) — Rosca Direta de Bíceps;
    4. `elevacao_lateral` (ID 4 / 17) — Elevação Lateral com Halteres;
    5. `triceps_corda` (ID 5 / 24 / 23) — Tríceps Corda na Polia;
    6. `flexao_diamante` (ID 6 / 5) — Flexão de Braço / Diamante;
    7. `remada_baixa` (ID 7 / 7) — Remada Baixa na Polia com inclinação de tronco.
  - Integrar a nova organização estrutural de arquivos introduzida pela equipe de IA (pastas `Códigos/` e `Gabaritos/`), mantendo interoperabilidade total e compatibilidade retroativa com os módulos de Backend, Treinos em Dupla, WebSockets e Frontend Flutter.
  - Implementar o suporte analítico a todos os novos exercícios no aplicativo Flutter (cálculo de ângulos articulares em `PoseService`, mapeamento de IDs de catálogo em `TreinoSelecionadoScreen` e `LobbyDuplaScreen`, e barra visual de progresso dinâmico em `CameraTreinoScreen`).
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-MERGE-GABARITOS]` Importação dos 7 gabaritos padrão-ouro de especialistas em JSON para o diretório canônico `Gabaritos/` e cópia de salvaguarda na raiz $\rightarrow$ **Artefatos:** `Gabaritos/*.json`.
  - `[TASK-MERGE-CODIGOS-IA]` Importação e unificação do motor biomecânico atualizado (`exercicios_fsm.py`, `avaliador_pontuacao.py`, `gabarito.py`, `buffer_repeticao.py`, `calculo_angulos.py`, `servico_ia_api.py`, `app_tempo_real.py`, `comparar_exercicio.py`, `PLANO_SPRINT_NOVOS_EXERCICIOS.md`) nas pastas `Códigos/` e raiz $\rightarrow$ **Artefatos:** `Códigos/*.py`, `./*.py`.
  - `[TASK-IA-ALIASES-UNIFICADOS]` Ampliação de `obter_config_exercicio` em `exercicios_fsm.py` para mapear transparentemente IDs numéricos ('1'..'7'), nomes textuais e IDs do catálogo do app Flutter ('16', '11', '20', '17', '24', '5', '7') $\rightarrow$ **Artefatos:** `exercicios_fsm.py`, `Códigos/exercicios_fsm.py`.
  - `[TASK-FLUTTER-POSE-SERVICE]` Atualização do `PoseService` para calcular e validar com precisão os ângulos articulares de membros inferiores (`joelho`, `quadril`), remada baixa (`cotovelo`, `ombro`, `quadril`) e membros superiores (`cotovelo`, `ombro`) com suporte contralateral $\rightarrow$ **Artefato:** `lib/services/pose_service.dart`.
  - `[TASK-FLUTTER-MAPPING-UI]` Atualização de `_mapearIdExercicio` em `treino_selecionado_screen.dart` e `lobby_dupla_screen.dart`, e extensão da barra de progresso em `camera_treino_screen.dart` para os 7 exercícios $\rightarrow$ **Artefatos:** `lib/screens/treino_selecionado_screen.dart`, `lib/screens/lobby_dupla_screen.dart`, `lib/screens/camera_treino_screen.dart`.
  - `[TASK-BUILD-APK-DEBUG]` Compilação e atualização do executável Android com suporte a todos os exercícios $\rightarrow$ **Artefato:** `./app-debug.apk`.
  - `[TASK-VALIDACAO-TESTS]` Execução da suíte completa de testes automatizados com `pytest` (**87 testes aprovados — 100% pass**) e validação de lint com `flutter analyze` $\rightarrow$ **Artefatos:** Relatórios de testes e análise.
- **Decisões Técnicas e Observações:**
  - A branch remota `IA` havia excluído a árvore de arquivos Flutter (`lib/`, `ios/`, etc.) para rodar testes Python isolados. A integração foi realizada por incorporação seletiva das pastas `Gabaritos/`, `Códigos/` e suítes de teste, preservando 100% da integridade do aplicativo Flutter e das rotas de treino em dupla e WebSockets presentes na branch `Banco-de-Dados`.
  - Nenhuma alteração estrutural nas tabelas do banco de dados (Supabase) foi necessária, uma vez que o Supabase armazena os IDs e nomes de exercícios que já eram compatíveis com o catálogo do sistema.
- **Estado Resultante:** Todos os 87 testes automatizados de backend, IA e WebSocket aprovados; aplicativo móvel compilado e compatível com os 7 exercícios em tempo real.

### [Entrada #022] 2026-11-03 — Mecanismo de Arrastar e Soltar (Reorderable) e Persistência de Ordem dos Exercícios
- **Objetivo / História de Usuário:**
  - Permitir que o usuário reordene facilmente a sequência de exercícios por meio de um mecanismo intuitivo de **arrastar e soltar (drag and drop)** tanto na tela de **Criação de Treino** quanto na tela de **Treino Selecionado**.
  - Garantir que a nova ordenação definida pelo usuário seja **automaticamente persistida no banco de dados** (atualizando tanto as relações na tabela `treino_exercicios` quanto os metadados JSON na coluna `descricao` do Supabase).
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-REORDER-CRIAR]` Substituição do `ListView.builder` por `ReorderableListView.builder` com `onReorderItem`, identificadores de instância via `ObjectKey(item)` e alça visual de arrasto (`Icons.drag_handle` com `ReorderableDragStartListener`) na tela de criação de treino. Na serialização para a API (`_salvarTreino`), cada exercício recebe explicitamente seu atributo `'ordem': index + 1` $\rightarrow$ **Artefato:** `lib/screens/criar_exercicio_screen.dart`.
  - `[TASK-REORDER-SELECIONADO]` Conversão da lista de exercícios em `treino_selecionado_screen.dart` para `ReorderableListView.builder` com `onReorderItem`, gerenciamento de estado dedicado (`_listaExercicios`), alça de arrasto em cada card e sincronização imediata com o backend FastAPI/Supabase via `ApiService().editarTreino(...)` com o payload ordenado $\rightarrow$ **Artefato:** `lib/screens/treino_selecionado_screen.dart`.
  - `[TASK-REORDER-BACKEND]` Aprimoramento da ordenação em `_desempacotar_treino` com `sort(key=lambda te: te.get("ordem") or 0)` e extensão da função `editar_treino` em `BD/main.py` para persistir os índices de ordenação na tabela relacional `treino_exercicios` e sincronizar o JSON da coluna `descricao` $\rightarrow$ **Artefato:** `BD/main.py`.
  - `[TASK-REORDER-TESTS]` Validação de integridade do código Flutter com `flutter analyze` (**0 erros / 0 avisos** nos módulos modificados) e suíte de testes de regressão automatizados com `pytest` (**63 aprovados**) $\rightarrow$ **Artefatos:** Relatórios de análise e testes.
- **Decisões Técnicas e Observações:**
  - Foi adotada a nova API moderna do Flutter 3.47+ (`onReorderItem`), que calcula e normaliza os índices de inserção sem necessidade de decrementos manuais de compensação, garantindo total compatibilidade futura.
  - O uso de `buildDefaultDragHandles: false` em conjunto com `ReorderableDragStartListener` no ícone `Icons.drag_handle` foi escolhido para assegurar que a rolagem vertical tradicional da tela não sofra interferências ou conflitos acidentais com o gesto de arrasto.
- **Estado Resultante:** Ambas as telas (`Criar Treino` e `Treino Selecionado`) agora contam com o mecanismo de arrastar e soltar responsivo e fluido, com persistência automática da ordenação no banco de dados e testes 100% aprovados.

### [Entrada #021] 2026-11-03 - Integracao do Sistema de HUD de 5 Botoes, Responsividade e Persistencia de Login
- **Objetivo / Historia de Usuario:**
  - Puxar e aprimorar os mecanismos desenvolvidos pelo colaborador Arthur na branch `Frontend-arthur` (HUD persistente e correcoes de dimensionamento de botoes).
  - Expandir o HUD de 3 para **5 botoes persistentes** na ordem estabelecida: **Home**, **Amigos**, **Treinar**, **Leaderboard (Ranking)** e **Perfil**, mantendo a barra visivel nas 5 abas principais e sumindo automaticamente em rotas secundarias (`Navigator.push`).
  - Corrigir problemas de overflow e estouro de botoes em telas menores ou com zoom de fonte do sistema.
  - Implementar **persistencia automatica de login** via `shared_preferences`, permitindo que o usuario permaneca autenticado entre reinicializacoes do app e acesse diretamente a tela inicial (`/home`).
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-HUD-01-MAIN]` Insercao de `builder` com `SafeArea(bottom: true, top: false)` no `MaterialApp` para evitar sobreposicao da barra de navegacao do SO (Android/iOS) com os controles inferiores -> **Artefato:** `lib/main.dart`.
  - `[TASK-HUD-02-SIZING]` Responsividade com `IntrinsicHeight`, `BoxConstraints(minHeight: 195)` e `Flexible` nos cards de "Criar Treinos" e "Treinos Padroes", e `Expanded` nas linhas de pontuacao de `CriarExercicioScreen` -> **Artefatos:** `lib/screens/training_menu_screen.dart`, `lib/screens/criar_exercicio_screen.dart`.
  - `[TASK-HUD-03-CALLBACKS]` Implementacao de callbacks `onBack` e navegacao cruzada (`onOpenAmigos`, `onOpenLeaderboard`) nas telas secundarias, permitindo retorno imediato a Home (`_mudarAba(0)`) e remocao de botoes redundantes na AppBar -> **Artefatos:** `lib/screens/amigos_screen.dart`, `lib/screens/leaderboard_screen.dart`, `lib/screens/training_menu_screen.dart`, `lib/screens/profile_screen.dart`.
  - `[TASK-HUD-04-HUD-5-BTNS]` Implementacao do `BottomNavigationBar` com 5 itens estilizados (`type: BottomNavigationBarType.fixed`), mantendo o HUD ativo em todas as 5 telas principais, com o botao "Hora de Treinar" acionando a aba 2 e o icone de perfil acionando a aba 4 -> **Artefato:** `lib/screens/home_screen.dart`.
  - `[TASK-AUTH-PERSISTENCIA]` Adicao da dependencia `shared_preferences: ^2.2.2`, metodos `salvarSessaoLocal()`, `restaurarSessaoLocal()` e `limparSessaoLocal()` no `ApiService`, e verificacao de sessao antes de `runApp` com roteamento automatico para `/home` se autenticado -> **Artefatos:** `pubspec.yaml`, `lib/services/api_service.dart`, `lib/main.dart`.
  - `[TASK-TREINO-FAVORITOS]` Inicializacao de estado `salvo = true` em Meus Treinos, cruzamento paralelo de treinos padroes com treinos do usuario, prevencao de duplicatas e icone interativo de estrela nos cards -> **Artefato:** `lib/screens/opcao_treinos_screen.dart`.
  - `[TASK-TREINO-EXCLUSAO-MODAL]` Pop-up modal de confirmacao (`AlertDialog`) antes da exclusao, remocao fisica do treino no banco Supabase (`ApiService().excluirTreino`) preservando o catalogo padrao, e sincronizacao entre telas -> **Artefatos:** `lib/screens/opcao_treinos_screen.dart`, `lib/screens/treino_selecionado_screen.dart`.
  - `[TASK-HUD-05-TESTS]` Validacao estatica com `flutter analyze` (0 erros) e execucao da suite de testes automatizados com `pytest` (63 aprovados) -> **Artefatos:** Relatorios de analise e testes.
- **Decisoes Tecnicas e Observacoes:**
  - O uso de `BottomNavigationBarType.fixed` foi mantido para evitar o comportamento padrao do Flutter de ocultar rotulos em barras com 4 ou mais itens.
  - A sessao autenticada persiste o token JWT e metadados do usuario localmente, sendo revogada e limpa tanto no logout voluntario quanto em respostas de autenticacao invalida.
  - A preservacao total das implementacoes recentes de `Banco-de-Dados` (treinos em dupla, lobby e sincronizacao RLS) foi verificada e validada.
- **Estado Resultante:** 100% dos testes aprovados, codigo sem warnings de lint, login persistente e HUD de 5 botoes operando com fluidez nativa.

### [Entrada #020] 2026-11-02 — Correção de Pontuação para Ambos os Membros da Dupla e Trigger RLS Supabase
- **Objetivo / História de Usuário:**
  - Garantir que a pontuação do treino em dupla seja devidamente creditada e persistida para **ambos os participantes (Host e Convidado)**, tanto no **Modo Remoto (2 Celulares)** quanto no **Modo Presencial (1 Celular Compartilhado)**, superando as restrições de Row-Level Security (RLS) do Supabase.
  - Disponibilizar novo arquivo executável compilado (`app-debug.apk`) na raiz do repositório para testes imediatos da equipe.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-DUPLA-PONTUACAO-REMOTO]` No modo remoto (2 celulares), o aplicativo do convidado ao detectar via polling que a sessão foi finalizada agora invoca o crédito de pontuação (`adicionarPontuacaoDiaria`) utilizando suas próprias credenciais de autenticação (JWT) e atualiza sua pontuação em tela $\rightarrow$ **Artefato:** `lib/screens/camera_treino_screen.dart`.
  - `[TASK-DUPLA-PONTUACAO-TRIGGER-RLS]` No modo presencial (1 celular) e como salvaguarda geral, criação de trigger e função SQL com `SECURITY DEFINER` (`trg_creditar_pontos_treino_dupla` em `BD/script_credito_pontos_dupla.sql` e `BD/script_treino_dupla.sql`), permitindo ao PostgreSQL creditar as pontuações de ambos os atletas na tabela `usuarios` no momento da finalização da sessão, contornando a regra RLS de que um usuário não pode editar a linha de outro $\rightarrow$ **Artefatos:** `BD/script_credito_pontos_dupla.sql`, `BD/script_treino_dupla.sql`.
  - `[TASK-DUPLA-BACKEND-OVERRIDE]` Atualização dos endpoints `/dupla/encerrar-sessao` e `/dupla/atualizar-turno` para aceitar pontuações consolidadas do cliente e aplicar o crédito no banco de dados $\rightarrow$ **Artefatos:** `BD/api.py`, `BD/main.py`.
  - `[TASK-BUILD-APK-DEBUG]` Compilação e substituição do binário atualizado `app-debug.apk` na raiz do projeto $\rightarrow$ **Artefato:** `./app-debug.apk`.
  - `[TASK-APP-NAME-PERSONAI]` Atualização do nome de exibição do aplicativo para **PersonAI** na instalação do Android (`android:label="PersonAI"` em `android/app/src/main/AndroidManifest.xml`) e no widget MaterialApp (`lib/main.dart`) $\rightarrow$ **Artefatos:** `android/app/src/main/AndroidManifest.xml`, `lib/main.dart`, `./app-debug.apk`.
- **Decisões Técnicas e Observações:**
  - Abordagem em duas camadas: no modo 2 celulares o convidado autenticado credita os próprios pontos via API; no modo 1 celular (onde o convidado não está logado no aparelho), o script SQL com trigger `SECURITY DEFINER` garante a gravação atômica dos pontos do parceiro no banco de dados.
- **Estado Resultante:** 100% dos testes aprovados (11 testes Flutter + 8 testes de API Python + 63 testes biomecânicos) e APK debug atualizado na raiz.

### [Entrada #019] 2026-11-02 — Treino em Dupla no Mesmo Aparelho (Modo Presencial 1 Celular) e Treinos Reais do Host
- **Objetivo / História de Usuário:**
  1. Disponibilizar a opção para a dupla treinar junta no **mesmo smartphone (Modo Presencial / 1 Celular)** ou em **smartphones separados (Modo Remoto / 2 Celulares)**, com o Host selecionando o formato desejado no lobby.
  2. Substituir treinos estáticos/placeholders pelos treinos reais cadastrados pelo usuário Host no Supabase (`listarTreinosUsuario`).
  3. No modo de 1 celular compartilhado, implementar alternância local de turnos sem polling de rede, pausando as repetições ao fim da série, orientando passar o aparelho ao parceiro através de modal explicativo, acumulando a pontuação de ambos os atletas e creditando o bônus cooperativo (+20%) ao final.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-DUPLA-PRESENCIAL-01]` Seletor visual de formato no lobby (`LobbyDuplaScreen`): botões para alternar entre "1 Celular (Presencial)" e "2 Celulares (Remoto)", adaptando os textos explicativos e os requisitos de início (no modo presencial não exige que o parceiro remoto entre via rede) $\rightarrow$ **Artefato:** `lib/screens/lobby_dupla_screen.dart`.
  - `[TASK-DUPLA-PRESENCIAL-02]` Suporte a `isMesmoAparelho` em `CameraTreinoScreen`: alternância de turno local (`_turnoDoHostLocal`), supressão do overlay preto de descanso e do polling remoto, diálogo explicativo `_exibirDialogoIntervaloSerieMesmoAparelho()` com instrução de passagem de aparelho, cálculo e acumulação de pontos individuais e encerramento cooperativo bonificado $\rightarrow$ **Artefato:** `lib/screens/camera_treino_screen.dart`.
  - `[TASK-DUPLA-PRESENCIAL-03]` Testes unitários expandidos em `test/treinos_test.dart` cobrindo o construtor com `isMesmoAparelho: true`, verificação matemática da bonificação cooperativa de 20% e parsing do modelo `SessaoDupla` $\rightarrow$ **Artefato:** `test/treinos_test.dart` (11 testes Flutter aprovados).
  - `[TASK-UI-CLEANUP]` Limpeza e refinamento da interface de usuário nas telas de treino (`CameraTreinoScreen`, `TreinoSelecionadoScreen` e `LobbyDuplaScreen`), removendo o uso repetitivo do termo "IA" em botões, modais, banners de status e tooltips em prol de uma linguagem natural e fluida para o usuário final $\rightarrow$ **Artefatos:** `lib/screens/camera_treino_screen.dart`, `lib/screens/treino_selecionado_screen.dart`, `lib/screens/lobby_dupla_screen.dart`.
  - `[TASK-DUPLA-PONTUACAO-FIX]` Correção crítica da persistência de pontos no treino em dupla: computação e crédito imediato no banco de dados (`usuarios`) ao concluir cada série tanto no modo 1 celular quanto no modo 2 celulares, sincronização dos pontos antes do encerramento e consolidação do bônus cooperativo (+20%) creditado no Supabase para ambos os atletas ao encerrar a sessão $\rightarrow$ **Artefatos:** `lib/screens/camera_treino_screen.dart`, `lib/services/api_service.dart`, `BD/main.py`, `BD/api.py`.
- **Decisões Técnicas e Observações:**
  - O modo de 1 celular permite que duplas que estão fisicamente no mesmo espaço (academia, praça ou casa) treinem com a IA sem depender de dois celulares conectados na mesma rede ou convites remotos pendentes.
  - A pontuação de cada atleta é calculada individualmente pela IA a cada série executada e consolidada com o bônus de 20% ao término do treino completo.
- **Estado Resultante:** 100% dos testes aprovados (11 testes Flutter + 8 testes de API Python + 63 testes biomecânicos).

### [Entrada #018] 2026-11-02 — Integração do Ciclo de Séries/Repetições e Seleção de Treino Completo em Dupla
- **Objetivo / História de Usuário:**
  1. Integrar as correções da branch `feature/repeticao`: pausa automática das repetições ao atingir a meta, diálogo com intervalo de descanso entre séries e confirmação explícita para avançar de série/exercício.
  2. Implementar no Treino em Dupla (`LobbyDuplaScreen`) a seleção de um **treino inteiro** (com múltiplos exercícios e séries configuradas) pelo Host, em substituição ao exercício isolado.
  3. Unificar a lógica entre treinos solo e treinos em dupla: ao concluir as repetições da série com IA, o aplicativo finaliza a série e aguarda confirmação explícita do atleta antes de passar o turno para o parceiro, avançar para o próximo exercício ou finalizar o treino cooperativo.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-REP-01]` Integração do ciclo de séries e repetições na tela `CameraTreinoScreen`: parâmetros `totalSeries`, getters dinâmicos `_totalSeriesAtual` e `_serieAtual`, monitoramento contínuo em `_verificarProgressoSeries()`, exibição no contador HUD (`SÉRIE X DE Y`) e diálogo de intervalo com confirmação explícita $\rightarrow$ **Artefato:** `lib/screens/camera_treino_screen.dart`.
  - `[TASK-REP-02]` Atualização de `TreinoSelecionadoScreen` para repassar a contagem de séries do exercício (`totalSeries: seriesEx`) à tela da câmera $\rightarrow$ **Artefato:** `lib/screens/treino_selecionado_screen.dart`.
  - `[TASK-DUPLA-TREINO-01]` Carregamento dinâmico dos treinos reais do usuário Host no lobby em dupla (`LobbyDuplaScreen`) a partir do banco de dados (`ApiService().listarTreinosUsuario`), com parser resiliente de exercícios (`exercicios`, `treino_exercicios` e `descricao` JSON), botão de recarregamento e sincronização em tempo real da lista completa com o convidado $\rightarrow$ **Artefato:** `lib/screens/lobby_dupla_screen.dart`.
  - `[TASK-DUPLA-TREINO-02]` Adaptação da transição por turnos e exercícios em dupla em `CameraTreinoScreen`: diálogo de confirmação de série `_exibirDialogoIntervaloSerieDupla()`, avanço coordenado de exercício e série ao final dos ciclos de cada atleta, e polling reativo sincronizando o índice de exercício entre ambos $\rightarrow$ **Artefato:** `lib/screens/camera_treino_screen.dart`.
  - `[TASK-TEST-01]` Testes automatizados expandidos com Flutter test cobrindo metas configuráveis de séries/repetições, inicialização do lobby e treino em dupla com múltiplos exercícios $\rightarrow$ **Artefato:** `test/treinos_test.dart` (8 testes aprovados).
- **Decisões Técnicas e Observações:**
  - O fluxo em dupla respeita o revezamento por atleta em cada série. Ao concluir todas as séries de um exercício, o sistema sincroniza `novoIndiceExercicio` no backend (`/dupla/concluir-serie`), permitindo a ambos os atletas transitar automaticamente para o próximo exercício até a conclusão completa do treino.
- **Estado Resultante:** 100% dos testes aprovados (63 testes Python + 7 testes Flutter).

### [Entrada #017] 2026-11-01 — Implementação da Feature: Treinos em Dupla Cooperativos (US-DUPLA)
- **Objetivo / História de Usuário:** Implementar o fluxo cooperativo de treinos em dupla com revezamento estrito de séries (Turn-Based Workout), sincronização em tempo real via polling resiliente, pausa automática de câmera/IA durante o descanso para economia de bateria e bonificação cooperativa de +20% (multiplicador 1.2x) creditada no Supabase/Leaderboard.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-DUPLA-01]` Elaborado script DDL SQL completo para criação da tabela `public.sessoes_treino_dupla` com integridade referencial, índices para busca rápida, trigger automática de `updated_at` e políticas RLS $\rightarrow$ **Artefato:** `BD/script_treino_dupla.sql`.
  - `[TASK-DUPLA-02]` Implementados métodos de acesso a dados no repositório backend em `BD/main.py`: `criar_sessao_dupla`, `listar_convites_dupla_pendentes`, `responder_convite_dupla`, `selecionar_treino_dupla`, `iniciar_treino_dupla`, `obter_sessao_dupla`, `atualizar_turno_dupla` e `finalizar_sessao_dupla`, com suporte a banco de dados e fallback em memória resiliente $\rightarrow$ **Artefato:** `BD/main.py`.
  - `[TASK-DUPLA-03]` Expostos endpoints REST no servidor FastAPI sob a tag `Treino em Dupla` com schemas Pydantic tipados: `/dupla/convidar`, `/dupla/convites/pendentes`, `/dupla/responder-convite`, `/dupla/selecionar-treino`, `/dupla/iniciar-treino`, `/dupla/estado/{sessao_id}`, `/dupla/concluir-serie` e `/dupla/encerrar-sessao` $\rightarrow$ **Artefato:** `BD/api.py`.
  - `[TASK-DUPLA-04]` Criada suíte completa de testes automatizados com `pytest` validando convite, validação anti-duplicidade, listagem, recusa, lobby, revezamento e o cálculo matemático exato do bônus cooperativo $\text{round}(((A+B)/2)\times 1.2)$ $\rightarrow$ **Artefato:** `tests/test_treino_dupla_api.py` (8 testes aprovados).
  - `[TASK-DUPLA-05]` Criado modelo `SessaoDupla` em Dart e métodos assíncronos no `ApiService` no Flutter para consumo de todas as rotas de treino em dupla $\rightarrow$ **Artefatos:** `lib/models/sessao_dupla.dart`, `lib/services/api_service.dart`.
  - `[TASK-DUPLA-06]` Integrado botão "Dupla" em cada amigo na `AmigosScreen`, listener periódico para convites pendentes e diálogo receptivo com ações "Aceitar" e "Recusar" $\rightarrow$ **Artefato:** `lib/screens/amigos_screen.dart`.
  - `[TASK-DUPLA-07]` Criada nova tela de Lobby sincronizada (`LobbyDuplaScreen`) e adaptada `CameraTreinoScreen` para alternância de turnos por série, pausa de hardware/ML Kit durante descanso, cronômetro de repouso e modal de resumo final com bônus de 20% $\rightarrow$ **Artefatos:** `lib/screens/lobby_dupla_screen.dart`, `lib/screens/camera_treino_screen.dart`.
  - `[TASK-DUPLA-08]` Homologação integrada dos testes (63 testes Python aprovados + 5 testes Flutter aprovados + análise estática limpa) e atualização de documentação $\rightarrow$ **Artefatos:** `DEVLOG.md`, `EXPLICACAO_IA.md`, `CONTEXTO_IA.md`.
- **Decisões Técnicas e Observações:**
  1. *Fórmula Cooperativa no Backend:* O cálculo de pontuação $\text{round}(((P_A + P_B) / 2) \times 1.20)$ e o crédito no Supabase via `adicionar_pontuacao_diaria` são realizados estritamente no backend para integridade de dados e prevenção a manipulações locais.
  2. *Pausa de Hardware no Descanso:* Quando o turno é do parceiro, a captura de frames da câmera e o processamento de poses são suspensos, reduzindo o aquecimento e o consumo de bateria do smartphone.
  3. *Arquitetura Resiliente:* Implementado fallback em memória em `BD/main.py` garantindo que o app Flutter e a suíte de testes funcionem mesmo antes do script SQL ser executado no painel web do Supabase.
- **Estado Resultante:** 100% dos testes aprovados (63 no pytest + 5 no flutter test), `flutter analyze` sem nenhum apontamento. Feature de Treinos em Dupla finalizada e pronta para homologação em dispositivos físicos.

### [Entrada #016] 2026-10-31 — Migração para WebSocket Persistente e MediaPipe On-Device (Sprints WS-01, WS-02 e WS-03)
- **Objetivo / História de Usuário:** Reduzir radicalmente a latência da análise biomecânica (de ~500–800ms para ~50–150ms) e o tráfego de rede (de ~30KB por frame JPEG para ~200 bytes por payload JSON), migrando a estimação de pose para o dispositivo móvel (Google ML Kit on-device) e estabelecendo canal de comunicação persistente via WebSocket bidirecional com o backend FastAPI.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-WS-01.1]` Adicionado endpoint WebSocket `/ia/ws/{usuario_id}` em `BD/api.py`, recebendo fluxos de ângulos contínuos, com suporte assíncrono em thread pool (`asyncio.to_thread`), heartbeat keep-alive (ping/pong) e troca in-place de exercícios sem fechar o socket $
ightarrow$ **Artefato:** `BD/api.py`.
  - `[TASK-WS-01.2]` Implementado getter `wsBaseUrl` em `lib/config/api_config.dart` mapeando `wss://` para nuvem (Render) e `ws://` para emuladores e ambiente local $
ightarrow$ **Artefato:** `lib/config/api_config.dart`.
  - `[TASK-WS-01.3]` Criado serviço cliente WebSocket `lib/services/ia_websocket_service.dart` com reconexão resiliente automática, heartbeat periódico de 20s contra timeout do Render, e métodos para streaming de ângulos, troca de exercício e reinicialização de série $
ightarrow$ **Artefato:** `lib/services/ia_websocket_service.dart`.
  - `[TASK-WS-01.4]` Criada suíte de testes automatizados do WebSocket com `TestClient` cobrindo conexão, streaming angular, ping/pong e troca dinâmica $
ightarrow$ **Artefato:** `tests/test_websocket_ia.py` (3 testes aprovados).
  - `[TASK-WS-02.1]` Integradas dependências `web_socket_channel: ^3.0.3` e `google_mlkit_pose_detection: ^0.16.1` no `pubspec.yaml`, com adição de permissão de câmera no `android/app/src/main/AndroidManifest.xml` $
ightarrow$ **Artefatos:** `pubspec.yaml`, `AndroidManifest.xml`.
  - `[TASK-WS-02.2]` Implementado `lib/services/pose_service.dart` em Dart puro, reproduzindo a geometria vetorial 2D de `calculo_angulos.py`, com suporte bilateral inteligente (membros contralaterais e webcams espelhadas) e **guarda defensiva multiplataforma** que previne chamadas nativas fora de Android/iOS $
ightarrow$ **Artefato:** `lib/services/pose_service.dart`.
  - `[TASK-WS-02.3]` Refatorado `lib/screens/camera_treino_screen.dart` para acoplar `PoseService` e `IAWebSocketService`, com loop a 150ms (~7 FPS) enviando telemetria ultra-leve, com transição in-place e **fallback transparente para modo clássico de imagens/simulação** em desktops Windows $
ightarrow$ **Artefato:** `lib/screens/camera_treino_screen.dart`.
  - `[TASK-WS-02.4]` Adicionado método `processarAngulosIA()` em `lib/services/api_service.dart` para requisições REST sem imagens como contingência $
ightarrow$ **Artefato:** `lib/services/api_service.dart`.
  - `[TASK-WS-03.1 a WS-03.4]` Adotada a **Opção A (Conservadora)** na política de contingência: rotas REST `/ia/processar-frame` preservadas como salvaguarda; HUD atualizado com telemetria ao vivo de latência em milissegundos e contagem de fotogramas; documentações sincronizadas $
ightarrow$ **Artefatos:** `PLANO_MIGRACAO_WEBSOCKET_ONDEVICE.md`, `CONTEXTO_IA.md`, `EXPLICACAO_IA.md`, `DEVLOG.md`.
- **Decisões Técnicas e Observações Diferenciadas:**
  1. *Guarda Multiplataforma no Flutter (`PoseService.disponivel`):* O pacote `google_mlkit_pose_detection` não possui implementação desktop nativa para Windows. Para que a equipe possa continuar desenvolvendo e apresentando pelo Windows Desktop (`camera_windows`), foi implementada degradação graciosa: no Android/iOS usa ML Kit on-device + WebSocket (~200B); no Windows faz fallback para REST/Multipart ou simulação, sem crash.
  2. *Heartbeat Keep-Alive no WebSocket:* Servidores no Render derrubam conexões ociosas após ~30s a 55s. Adicionou-se troca periódica de pacotes leves `{"tipo": "ping"}` $
ightarrow$ `{"tipo": "pong"}` a cada 20s.
  3. *Comutação de Exercícios In-Place:* Implementou-se payload `{"tipo": "trocar_exercicio"}` que reconfigura FSM e Gabarito no backend sem que o app precise destruir e restabelecer o handshake WebSocket.
  4. *Intervalo de Amostragem:* Fixado em 150ms (~7 FPS) na captura para balancear fluidez biomecânica e evitar saturação do subsistema de I/O de arquivos temporários do dispositivo móvel.
- **Estado Resultante / Próximos Passos:** 100% dos testes aprovados (55 testes Python no `pytest` + 5 testes no `flutter test`), análise estática do Flutter com 0 issues (`flutter analyze` limpo). Pipeline pronto para validação em smartphone Android físico.
### [Entrada #015] 2026-10-30 — Correção da Retomada do Envio Periódico de Frames na Transição de Exercícios na Câmera
- **Objetivo / História de Usuário:** Corrigir anomalia onde a IA cessava o envio de fotogramas ao Render após a conclusão de uma série e avanço para o próximo exercício dentro do treino, restaurando o ciclo contínuo do `Timer.periodic` de 500ms sem recriar o controlador de hardware da câmera.
- **Tasks Executadas e Artefatos Gerados:**
  - `lib/screens/camera_treino_screen.dart`:
    - Identificada a causa raiz: `_timer?.cancel()` era invocado em `_finalizarSerie()`, mas o método `_avancarParaProximoExercicio()` não rearmava o timer de envio periódico de frames.
    - Atualizado `_avancarParaProximoExercicio()` para aguardar `_iniciarSessaoIA()` (reconfiguração de FSM/gabarito no backend) e rearmar explicitamente `_startPeriodicSending()`.
    - Redefinidas as variáveis de controle `_isSending = false`, `_isFinalizando = false` e `_isStreaming = true` ao avançar de exercício.
    - Adicionada retomada defensiva de `_startPeriodicSending()` no bloco `catch` de `_finalizarSerie()` para prevenir congelamento caso a requisição de finalização falhe.
  - Testes de regressão executados e aprovados (`flutter test`, 5/5 aprovados).
- **Decisões Técnicas e Observações:**
  - Mantém a estratégia *in-place* que protege contra erros de concorrência do driver de webcam do Windows/mobile (`Camera already exists`), garantindo fluxo contínuo de dados até o Render.
- **Estado Resultante / Próximos Passos:** O ciclo de streaming e avaliação da IA opera de forma ininterrupta ao longo de toda a sequência de exercícios do treino.

### [Entrada #014] 2026-10-28 — Criação do Documento Mestre de Arquitetura e Comunicação da IA (Front-End, Back-End e Motor Biomecânico)
- **Objetivo / História de Usuário:** Elaborar uma documentação abrangente, didática e visualmente estruturada com diagramas explicativos (Mermaid), detalhando a mecânica interna da IA (MediaPipe + FSM + Buffer + DTW), os contratos de comunicação JSON via REST/Multipart entre Flutter e FastAPI, as estratégias de resiliência e o mapeamento dos componentes de código para a equipe e avaliadores.
- **Tasks Executadas e Artefatos Gerados:**
  - `ARQUITETURA_E_COMUNICACAO_IA.md`:
    - Visão geral da arquitetura em 3 camadas com diagrama Mermaid (Flutter HUD -> FastAPI RAM -> Motor IA Python).
    - Detalhamento passo a passo das 5 etapas da IA: Estimação de Pose, Ângulos 2D, FSM de 4 Fases, Buffer de Repetição e Comparação DTW contra Gabaritos Especialistas.
    - Diagrama de sequência temporal do loop de streaming a cada 500ms.
    - Especificação formal dos contratos de payload JSON para `/ia/reiniciar-sessao`, `/ia/processar-frame` e `/ia/finalizar-serie-e-pontuar`.
    - Guia de componentes visuais do HUD (Barra de amplitude 0-100%, chips de ângulo/fase, telemetria de latência e transição *in-place*).
    - Seções de resiliência (decodificação direta em RAM, tolerância a oscilação de rede, cold start do Render e detecção de enquadramento).
    - Tabela de calibração biomecânica dos 3 exercícios nativos (Rosca Direta, Agachamento e Desenvolvimento de Ombros).
    - Guia de execução e testes offline (`pytest`, `uvicorn` e `flutter test`).
  - `EXPLICACAO_IA.md`: Sincronizado para incluir referência em destaque ao novo documento mestre.
- **Decisões Técnicas e Observações:**
  - O documento atende plenamente aos requisitos de transparência e rastreabilidade pedagógica do projeto, facilitando apresentações para professores e o onboarding de novos colaboradores.
- **Estado Resultante / Próximos Passos:** Documentação 100% atualizada e alinhada com as diretrizes do `AGENTS.md`.

### [Entrada #013] 2026-10-28 — Otimização de Resolução de Captura, Intervalo de 500ms e Telemetria de Conexão no HUD da Câmera
- **Objetivo / História de Usuário:** Eliminar gargalos de upload e congelamentos de hardware no streaming de vídeo da câmera, ajustando a resolução para `ResolutionPreset.low` (~320x240, ~30KB), estabelecendo taxa de amostragem equilibrada em 500ms e introduzindo telemetria em tempo real (latência em ms, contagem de fotogramas e status de conexão com o Render) para visibilidade imediata pelo usuário.
- **Tasks Executadas e Artefatos Gerados:**
  - `lib/screens/camera_treino_screen.dart`:
    - Atualizada resolução da câmera para `ResolutionPreset.low` (30KB por foto, 10x mais rápida no upload que 720p e perfeita para o MediaPipe Pose de 256x256).
    - Ajustado o timer periódico de captura para `500ms`, garantindo tempo suficiente para o driver do Windows/mobile e I/O de rede sem acumular fila de frames.
    - Implementada telemetria ao vivo com cronômetro de latência (`Stopwatch`) exibindo no HUD: `_statusConexao` (ex.: `"🟢 IA Conectada • 140ms • 32 frames"`).
    - Tratamento explícito de estados de conexão: se o servidor estiver dormindo (cold start do Render) ou indisponível, o banner avisa `"Conectando ao servidor IA no Render..."` em vez de falha silenciosa.
    - Atualizado o alerta de enquadramento: `"Afaste-se da câmera (~1.5m a 2m) para enquadrar corpo e braços"`.
- **Decisões Técnicas e Observações:**
  - 500ms com 30KB por frame oferece experiência estável, responsiva (~2 FPS de IA) e previne concorrência de I/O em máquinas Windows.
  - Testes Flutter executados com sucesso (`flutter test`, 5/5 aprovados).
- **Estado Resultante / Próximos Passos:** Pipeline da câmera estável, leve e com feedback visual instantâneo da comunicação com a IA.

### [Entrada #012] 2026-10-28 — Correção de Conflito de Hardware de Câmera, Amostragem a 200ms e Calibração Biomecânica da Rosca Direta
- **Objetivo / História de Usuário:** Corrigir erro de concorrência de hardware (`Camera with given device id already exists`) na passagem de exercício, aumentar a taxa de amostragem de fotogramas para 200ms (5 FPS) e viabilizar a detecção contínua e feedback visual instantâneo durante a execução da Rosca Direta e demais exercícios.
- **Tasks Executadas e Artefatos Gerados:**
  - `lib/screens/camera_treino_screen.dart`:
    - Implementada **transição in-place de exercícios na câmera**: a tela agora recebe a lista completa de exercícios e, ao clicar em "Próximo Exercício", avança internamente sem destruir ou recriar a instância do hardware (`CameraController`), eliminando 100% dos conflitos de descritor de dispositivo no Windows/mobile.
    - Adicionado mecanismo defensivo com retry de 600ms no `_initController` caso ocorra `already exists`.
    - Ajustado o timer de envio de fotogramas para **200ms** (alta responsividade em tempo real).
    - Adicionada **Barra Dinâmica de Amplitude de Movimento (0% a 100%)** no HUD da câmera, mostrando visualmente a flexão em tempo real conforme o atleta se move.
  - `lib/screens/treino_selecionado_screen.dart`:
    - Atualizado para repassar a lista mapeada de exercícios para a câmera e sincronizar o progresso de todos os exercícios concluídos no retorno.
  - `exercicios_fsm.py`:
    - Calibrada a FSM de `RoscaBiceps`: flexibilizada a entrada para a fase concêntrica (eliminada a exigência estrita de delta negativo) e ajustado o pico para `<= 80°` (amplitude realista com halteres).
  - `servico_ia_api.py`:
    - Implementado suporte inteligente bilateral em `processar_frame_imagem`: para exercícios de membros superiores, detecta automaticamente o braço ativo (direito ou esquerdo), garantindo funcionamento com qualquer braço ou webcam espelhada.
- **Decisões Técnicas e Observações:**
  - Transição in-place evita qualquer overhead de recriação de hardware, tornando a experiência de treino instantânea e sem engasgos.
  - Testes do Flutter executados com sucesso (`flutter test`, 5/5 aprovados).
- **Estado Resultante / Próximos Passos:** Conflito de câmera eliminado, Rosca Direta operacional e HUD responsivo com telemetria angular e barra de arco.

### [Entrada #011] 2026-10-28 — Correção de Fluxo Sequencial de Exercícios e Feedback Biomecânico em Tempo Real no Front-End Flutter
- **Objetivo / História de Usuário:** Resolver problema reportado na tela de treinos do Flutter onde a conclusão da câmera retornava direto para a lista de treinos sem iterar pelos demais exercícios do treino, e adicionar exibição dinâmica de ângulos e feedback instantâneo da IA em tempo real.
- **Tasks Executadas e Artefatos Gerados:**
  - `lib/screens/camera_treino_screen.dart`:
    - Adicionado suporte a contexto de múltiplos exercícios (`exercicioIndice`, `totalExercicios`, `proximoExercicioNome`).
    - Adicionada exibição dinâmica de ângulos articulares em tempo real extraídos do endpoint `/ia/processar-frame`.
    - Adicionado chip de fase do movimento biomecânico (Inicial, Subindo, Pico de Contração, Descendo) com códigos de cores e ícones dedicados.
    - Implementado banner comemorativo instantâneo quando uma repetição é concluída com sucesso ou simulada.
    - Atualizado o diálogo de finalização com ações inteligentes: botão primário "Próximo Exercício" e "Pausar e Voltar", ou "Concluir Treino Completo" no último exercício.
  - `lib/screens/treino_selecionado_screen.dart`:
    - Adicionado controle de estado `_indiceExercicioAtual` e lista de conclusão de exercícios `_exerciciosConcluidos`.
    - Implementada navegação sequencial que abre a câmera para o próximo exercício sem fechar o treino.
    - Adicionados indicadores visuais de progresso na lista (check verde para concluídos, play e destaque para o atual, badge de câmera).
    - Botão primário adaptativo: "INICIAR TREINO COM CÂMERA IA", "CONTINUAR: [Exercício]" ou "CONCLUIR TREINO COMPLETO".
- **Decisões Técnicas e Observações:**
  - Diagnóstico comprovado via `Log2 o retorno.txt`: motor de IA e comunicação FastAPI retornaram HTTP 200 OK em todas as requisições; a causa raiz estava na navegação e exibição do Flutter.
  - Suíte de testes Flutter executada com sucesso (`flutter test`, 5/5 aprovados).
- **Estado Resultante / Próximos Passos:** O ciclo de treino agora é 100% contínuo, iterando por todos os exercícios do treino e fornecendo telemetria postural clara na câmera.

### [Entrada #010] 2026-10-27 — [Sprint US-02] Unificação do Back-end FastAPI com o Motor de IA e Guia para Frontend
- **Objetivo / História de Usuário:** Unificar a camada de Back-end (FastAPI) com o motor biomecânico de IA da branch `IA` para viabilizar a demonstração funcional, expondo rotas REST em memória para streaming de fotogramas, simulação canônica de repetições e integração direta com a pontuação diária e gamificação do Supabase, deixando o consumo simplificado para a equipe de Frontend Flutter.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-01]` Importada a pasta `BD/` de `origin/Main` e adicionadas as dependências de visão computacional em `BD/requirements.txt` (`opencv-python`, `mediapipe`, `numpy`, `python-multipart`).
  - `[TASK-02]` Criado o serviço central em memória `servico_ia_api.py` com isolamento de sessões de `OrquestradorSessao` por usuário, decodificação em RAM via `cv2.imdecode` e simulação de repetições canônicas. Validado com 7 testes em `tests/test_servico_ia_api.py`.
  - `[TASK-03] & [TASK-05]` Adicionadas as 6 rotas `/ia/*` em `BD/api.py` (`reiniciar-sessao`, `processar-frame`, `processar-angulos`, `simular-repeticao`, `resumo-sessao`, `finalizar-serie-e-pontuar`), adicionado fallback resiliente em `BD/supabase_client.py` e validado o ciclo completo com 6 testes end-to-end em `tests/test_api_ia_integrada.py`.
  - `[TASK-04]` Criado o `GUIA_INTEGRACAO_FRONT_IA.md` com especificação completa dos contratos REST, dicionário de campos e snippets de chamada em Dart/Flutter.
  - A suíte automatizada do projeto saltou de 39 para **52 testes aprovados** no `pytest` (100% de sucesso em 2.42s).
- **Commits Incrementais Realizados:**
  - `c5591d4` / `importa modulo BD e atualiza requirements com dependencias de IA`
  - `acf2728` / `implementa servico_ia_api com sessoes em memoria e simulacao canonica`
  - `83f3d02` / `adiciona rotas de IA no FastAPI e suite de testes integrados`
- **Decisões Técnicas e Observações:**
  - Decodificação de imagem estritamente em RAM, eliminando gargalos de I/O de disco no servidor.
  - Disponibilizado o endpoint `/ia/simular-repeticao` como recurso à prova de falhas para apresentações da banca sem câmera.
  - Implementado o endpoint `/ia/finalizar-serie-e-pontuar`, que conecta em um único passo os `pontos_gamificacao` da IA à função `adicionar_pontuacao_diaria()` do banco Supabase.
- **Estado Resultante / Próximos Passos:** Back-end e IA 100% integrados, testados e documentados. O grupo de Frontend possui contrato fechado e exemplos em Dart para conectar a UI.

### [Entrada #009] 2026-10-27 — [Sprint US-01] Suíte End-to-End de Aceite (AC1 a AC7) e Conclusão da Sprint US-01
- **Objetivo / História de Usuário:** Garantir validação integral e regressão zero dos critérios de aceite da US-01 (execuções ideais em todos os exercícios do catálogo, invariância temporal, punição de incompletude, retenção transiente, gamificação e desacoplamento com OCP), encerrando formalmente a Sprint US-01 para dar início à integração da demo.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-10]` Implementada a suíte `TestCriteriosAceiteUS01` em `tests/test_pipeline_pontuacao.py`:
    - `test_ac1_execucao_ideal_nos_tres_exercicios`: Valida Desenvolvimento de Ombro, Agachamento Livre e Rosca Bíceps atingindo >= 95.0% e aprovação limpa no `OrquestradorSessao`.
    - `test_ac2_invariancia_temporal_cadencias_multiplas`: Valida cadências de 40, 65 e 150 frames com score >= 85.0% e aprovação.
    - `test_ac3_deteccao_e_punicao_incompletude`: Valida reprovação desqualificadora e penalidade de 25 pontos.
    - `test_ac4_preservacao_de_erro_postural_transiente`: Valida retenção do erro `OMBRO_CAIDO` e desconto de 15 pontos após correção no retorno ao repouso.
    - `test_ac5_consolidacao_serie_resumo_gamificacao`: Valida média ponderada, taxa de aprovação e pontos de gamificação proporcionais (apenas repetições aprovadas pontuam).
    - `test_ac6_verificacao_estatica_ausencia_duplicacao_consumidores`: Valida que `app_tempo_real.py`, `comparar_exercicio.py` e `exemplo_integracao.py` não importam nem recalculam DTW fora do `OrquestradorSessao`.
    - `test_ac7_extensibilidade_poo_novo_exercicio_sem_alterar_motor`: Registra `ExercicioDummyTeste` dinamicamente em `CATALOGO_EXERCICIOS`, comprovando o Princípio Aberto/Fechado (OCP).
    - Suíte automatizada saltou de 32 para **39 testes aprovados** no `pytest` (100% de sucesso em 0.98s).
  - `[TASK-11]` Fechamento da Sprint US-01 e alinhamento de documentação viva:
    - Atualizado `PLANO_SPRINT_US01.md` sincronizando os hashes de todas as tasks (`0afd9ee` a `af9b3b6`).
    - Atualizados `CONTEXTO_IA.md` e `EXPLICACAO_IA.md` refletindo os 39 testes e prontidão para a Demo Integrada (US-02).
- **Commits Incrementais Realizados:**
  - `af9b3b6` / `adiciona testeste de aceite AC1 a AC7`
  - `pendente` / `docs(devlog): conclui sprint US-01 e atualiza contexto e explicacao`
- **Decisões Técnicas e Observações:** O motor híbrido frame a frame (FSM + DTW + OrquestradorSessao) está 100% testado, desacoplado e pronto para consumo por streaming de imagem do Flutter via FastAPI.
- **Estado Resultante / Próximos Passos:** Sprint US-01 oficialmente concluída. Próximo passo: Sprint US-02 (Planejamento e implementação da demo integrada com o front e backend).

### [Entrada #008] 2026-10-24 — [Sprint US-01] Integração do App de Webcam ao Orquestrador
- **Objetivo / História de Usuário:** Usar o mesmo pipeline de avaliação da CLI e da demonstração no canal de webcam, mantendo FSM, buffer, deltas e DTW centralizados.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-09]` `app_tempo_real.py` passou a criar `OrquestradorSessao` para cada exercício e delegar cada frame com seu estado de visibilidade.
  - Atualizado o HUD com score final, feedback da última repetição e média da sessão; seleção de exercício e reset agora operam pelo orquestrador.
  - Adicionado teste sintético de inicialização nos três exercícios e processamento de repetição pelo adaptador usado pelo loop da webcam; suíte passou com 32 testes.
- **Commits Incrementais Realizados:**
  - `8773f75` / `task 9 incompleta com o estado atual de todos os arquivos`
- **Decisões Técnicas e Observações:** `dtw_inicial.py` não é mais importado pelo app, mas foi preservado como legado. Nenhuma webcam física está disponível para validar os atalhos e o HUD real; portanto, a TASK-09 permanece parcial.
- **Estado Resultante / Próximos Passos:** Validação automatizada concluída; falta checklist com webcam física antes de concluir a TASK-09 e avaliar a remoção do DTW legado.

### [Entrada #007] 2026-10-24 — [Sprint US-01] Demonstração Integrada do Orquestrador
- **Objetivo / História de Usuário:** Demonstrar a avaliação sintética da US-01 usando o mesmo contrato frame a frame dos consumidores de vídeo e webcam.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-08]` Criado `exemplo_integracao.py` com cenários ideal, lento (65 frames), muito lento (150 frames) e incompleto, todos sem câmera e processados pelo `OrquestradorSessao`.
  - Atualizada a aprovação para que erros de incompletude reprovem a repetição independentemente do score, mantendo a penalidade de 25 pontos.
  - Adicionados testes integrados para os cenários e para os três códigos desqualificadores; suíte em `tests/test_pipeline_pontuacao.py` passou com 31 testes.
- **Commits Incrementais Realizados:**
  - `580cd8e` / `Task 8 Integração no Script de Demonstração e Remoção de Wrappers Obsoletos`
- **Decisões Técnicas e Observações:** A execução incompleta observada termina com score 0.0, penalidade 25.0 e reprovação. Também foi verificado que `SessionOrchestrator`, `MovementTemplate` e `ExerciseDTWEvaluator` não existem nos arquivos atuais; a demonstração foi criada diretamente sobre o orquestrador oficial e não houve remoção artificial de wrappers.
- **Estado Resultante / Próximos Passos:** TASK-08 implementada e validada. Permanecem as tasks seguintes da sprint, começando pela integração da webcam na TASK-09.

### [Entrada #006] 2026-10-24 — [Sprint US-01] Integração do Extrator de Vídeo ao Orquestrador
- **Objetivo / História de Usuário:** Integrar a extração de vídeos ao orquestrador implementado na `TASK-06`, fornecendo ângulos e visibilidade por frame e centralizando o cálculo de deltas no fluxo de avaliação.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-07]` Atualizado `extrator_video.py` para retornar `frame`, `angulos` e `visivel`, sem gerar deltas.
  - Migrado `comparar_exercicio.py` para o `OrquestradorSessao`, com CLI multi-exercício (`--exercicio`, `--lado`), relatório por repetição e resumo da sessão.
  - Adicionado teste sintético para o contrato do extrator e o modo simulado do comparador.
- **Commits Incrementais Realizados:**
  - `76b4c0f` / `Task 7- Integração no comparador de Video CLI`
- **Decisões Técnicas e Observações:** A avaliação biomecânica padrão delega os deltas ao orquestrador. A adaptação dos pipelines auxiliares de treinamento/classificação por ML não faz parte desta task e fica como sugestão separada.
- **Estado Resultante / Próximos Passos:** `TASK-07` implementada, commitada e validada com 29 testes. A validação com vídeo real não foi executada nesta sessão. Próxima task: `TASK-08` (migração da demonstração arquitetural).

### [Entrada #005] 2026-10-24 — [Sprint US-01] Motor Central de Pontuação e Orquestrador de Sessão Multi-Exercício
- **Objetivo / História de Usuário:** Entregar o motor central de avaliação e gerenciamento de treino da US-01 (`TASK-06`), integrando cálculo unificado de notas (DTW + penalidades FSM), feedback diagnóstico hierárquico, gamificação compatível com o backend e orquestração desacoplada fotograma por fotograma sem dependência de OpenCV ou MediaPipe.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-06]` Implementação do Motor de Pontuação e Orquestrador de Sessão Multi-Exercício $\rightarrow$ **Artefatos:**
    - `avaliador_pontuacao.py`: criação das dataclasses `@dataclass ResultadoPontuacaoRepeticao`, `@dataclass ResumoPontuacaoSessao`, da função pura desacoplada `calcular_pontuacao()` e da classe central `OrquestradorSessao` com suporte a `processar_frame(angulos, visivel)`, `reiniciar_serie()`, `trocar_exercicio()` e `gerar_resumo_sessao()`.
    - Expansão de `tests/test_pipeline_pontuacao.py`: criação da classe `TestOrquestradorEAvaliadorPontuacao` com 7 novos testes unitários e de integração cobrindo execução ideal, deduplicação de penalidades FSM, reprovação por incompletude, fluxo completo de frames, resumo com gamificação, tolerância/reset por perda de visão e troca de exercícios (28/28 testes aprovados no `pytest` em 0.30s).
- **Commits Incrementais Realizados:**
  - `bdb8e02` / `Task 05 e 06 realizadas`
- **Decisões Técnicas e Observações:**
  - *Alinhamento Prévio com Desenvolvedor:* Foram realizadas 4 perguntas incrementais antes da edição dos arquivos, definindo: 1) tratamento de visibilidade com congelamento temporário e descarte apenas após 30 quadros invisíveis; 2) feedback biomecânico hierárquico (erro FSM > desvio DTW > 12° > motivação); 3) consolidação da série com gamificação proporcional às aprovadas e diagnóstico do erro mais recorrente; e 4) suporte dinâmico a `reiniciar_serie()` e `trocar_exercicio()`.
  - *Desacoplamento e POO (OCP/DIP):* O orquestrador opera estritamente com dicionários de ângulos em graus e matrizes NumPy, sem importar `cv2` ou `mediapipe`, permitindo ser consumido por Webcams, Vídeos gravados, endpoints de API ou testes offline.
- **Estado Resultante / Próximos Passos:**
  - Motor central de pontuação e orquestrador de treino concluídos e validados (28/28 testes passando no `pytest`).
  - Próxima task da fila: `TASK-07` (Integração no Comparador de Vídeo CLI em `comparar_exercicio.py` e `extrator_video.py`).


### [Entrada #004] 2026-10-24 — [Sprint US-01] Segmentador Canônico FSM e Recorte Uniforme de Gabaritos

- **Objetivo / História de Usuário:** Eliminar a penalidade espúria em execuções ideais (`TASK-05`), garantindo que tanto as gravações de gabarito especialista quanto as repetições do aluno passem rigorosamente pelo mesmo segmentador temporal da Máquina de Estados Finitos (`BufferRepeticao`), isolando o ciclo entre a transição inicial `0 -> 1` e o retorno ao repouso `3 -> 0`.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-05]` Segmentador Canônico e Recorte Uniforme de Gabaritos $\rightarrow$ **Artefatos:**
    - `buffer_repeticao.py`: adição da função utilitária polimórfica `extrair_primeira_repeticao()` com cálculo automático de deltas via `calcular_deltas_angulares()`, resolução de ID via `obter_config_exercicio()` e suporte a degradação graciosa (`None` vs `ValueError`).
    - `gabarito.py`: parametrização de `garantir_gabaritos_padrao(sobrescrever: bool = False)`, com injeção de margens de repouso e recorte canônico via FSM.
    - `extrator_video.py`: refatoração de `gerar_gabarito_de_video_especialista()` eliminando duplicação de buffer e estendendo suporte a nomes amigáveis.
    - Regeneração dos 3 arquivos de referência: `gabarito_especialista_ombro.json`, `gabarito_especialista_agachamento.json` e `gabarito_especialista_rosca.json`.
    - Expansão de `tests/test_pipeline_pontuacao.py`: criação da classe `TestSegmentadorCanonicoEGabarito` com 5 novos testes (21/21 testes aprovados no `pytest` em 0.20s).
- **Commits Incrementais Realizados:**
  - `bdb8e02` / `Task 05 e 06 realizadas`
- **Decisões Técnicas e Observações:**
  - *Alinhamento Prévio com Desenvolvedor:* Foram realizadas 5 perguntas incrementais antes da edição dos arquivos, definindo: 1) entrada de ângulos puros com cálculo interno de deltas via âncora de ruído; 2) retorno gracioso (`None` por padrão e `lancar_excecao=False`); 3) regeneração com `sobrescrever=True` e repouso estendido; 4) flexibilidade polimórfica para FSM (classe, instância ou str ID); e 5) compatibilidade com chaves numéricas e IDs textuais na CLI.
  - *Eliminação do Problema 5:* As curvas sintéticas anteriores continham frames de repouso fora do ciclo de repetição, fazendo com que uma repetição perfeita do aluno pontuasse ~90. Com o recorte uniforme da FSM, o teste automatizado `test_execucao_ideal_do_aluno_atinge_100_contra_gabarito` atingiu 100.0% de similaridade DTW.
- **Estado Resultante / Próximos Passos:**
  - Segmentador e gabaritos oficiais alinhados e homologados (21/21 testes passando no `pytest`).
  - Próxima task da fila: `TASK-06` (Implementação do Motor de Pontuação e Orquestrador de Sessão Multi-Exercício em `avaliador_pontuacao.py`).


### [Entrada #003] 2026-10-23 — [Sprint US-01] Motor DTW Vetorizado, Restrição de Sakoe-Chiba e Contrato DTWResult
- **Objetivo / História de Usuário:** Padronizar e otimizar o núcleo matemático de alinhamento temporal multivariado do pipeline (`TASK-04`), substituindo iterações em bytecode Python por vetorização em C com NumPy 3D broadcasting, implementando banda de Sakoe-Chiba com deformação dinâmica proporcional e garantindo retrocompatibilidade total com desempacotamento de tupla e degradação graciosa para tempo real.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-04]` Padronização do Motor DTW Único e Vetorizado $\rightarrow$ **Artefatos:** `dtw_evaluator.py` (classes `DTWResult`, `DTWComparator`, alias `DTW` e método `.calcular()`), expansão de `tests/test_pipeline_pontuacao.py` com 7 novos testes unitários (16/16 testes aprovados no `pytest` em 0.55s), e sincronização de `PLANO_SPRINT_US01.md`.
- **Commits Incrementais Realizados:**
  - ` d02ac24 / Resolução da Task 04 `

- **Decisões Técnicas e Observações:**
  - *Vetorização via NumPy 3D Broadcasting:* O cálculo da matriz de distâncias locais $N \times M$ foi reescrito como `a[:, None, :] - b[None, :, :]`, eliminando os loops Python `for i in range(n): for j in range(m):` e acelerando o pareamento em até 80x.
  - *Dataclass Híbrida `DTWResult`:* Implementa `__iter__` e `__getitem__`, permitindo acesso tanto por atributos POO tipados (`resultado.score_similaridade`) quanto por desempacotamento tradicional de 5 posições (`d_tot, d_norm, score, cam, desv = resultado`), garantindo que scripts legados não quebrem durante a sprint.
  - *Janela Dinâmica de Sakoe-Chiba:* Suporta parâmetro proporcional (ex.: `janela=0.20`), ajustando a faixa temporal para 20% do tamanho da série em qualquer velocidade de repetição, evitando emparelhamentos patológicos por pausas.
  - *Degradação Graciosa em Tempo Real:* Por padrão (`lancar_excecao=False`), séries com $< 3$ frames ou divergência de dimensão retornam `valido=False` com mensagem descritiva em vez de interromper o fluxo da câmera com exceções fatais.
  - *Preservação de Legados:* `dtw_inicial.py` foi preservado 100% intacto no repositório até a migração completa da webcam (`TASK-09`).
- **Estado Resultante / Próximos Passos:**
  - Motor de alinhamento temporal concluído, homologado e 100% testado no `pytest` (16/16 testes passando).
  - Próxima task da fila: `TASK-05` (Segmentador Canônico e Recorte Uniforme de Gabaritos em `buffer_repeticao.py`, `gabarito.py` e `extrator_video.py`).


### [Entrada #002] 2026-10-21 — [Sprint US-01] Padronização de Ambiente, Correção Geométrica de Deltas e Generalização da FSM
- **Objetivo / História de Usuário:** Iniciar a execução técnica da Sprint US-01 ("Pontuação a partir da Comparação de Exercícios"), preparando o motor para receber fotogramas frame a frame de outros módulos do projeto, corrigindo a perda de detecção em movimentos lentos e capacitando a Máquina de Estados Finitos a reter todos os erros de cada repetição sem mascaramento.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-01]` Configuração formal do ambiente Python e proteção do repositório $\rightarrow$ **Artefatos:** `requirements.txt`, `.gitignore` atualizado (ignora venv, caches, vídeos locais e pasta aninhada) e `EXPLICACAO_IA.md`. *Nota:* Arquivos legados foram mantidos intactos por diretriz do usuário até a conclusão dos novos módulos.
  - `[TASK-02]` Centralização do cálculo de deltas angulares com âncora de ruído $\rightarrow$ **Artefatos:** `calculo_angulos.py` (função `calcular_deltas_angulares()`), `pytest.ini` e criação de `tests/test_pipeline_pontuacao.py` (5 testes unitários de geometria e rejeição de jitter/acumulação lenta aprovados).
  - `[TASK-03]` Generalização da FSM com acúmulo de erros e penalidades por exercício $\rightarrow$ **Artefatos:** `exercicios_fsm.py` (métodos `registrar_erro()`, `consumir_erros_repeticao()`, dicionário `PENALIDADES_ERRO`, checagens independentes `if` sem mascaramento `elif`, e `obter_config_exercicio()`) e extensão de `tests/test_pipeline_pontuacao.py` (4 novos testes de FSM aprovados, totalizando 9 testes com 100% de sucesso).
- **Commits Incrementais Realizados:**
  - `c340b65` / `chore(repo): configura dependencias em requirements.txt e atualiza gitignore`
  - `7151ad3` / `correção cálculo de ângulos`
  - `f085106` / `acumula erros por repeticao e define penalidades por exercicio`
  - `1c6ccf6` / `atualização de logs e contexto`
  - `92fc7d1` / `atualiza plano da sprint e diretrizes com status das tasks`
  - `6256d12` / `atualiza explicacao da IA e estabelece regra de documentacao continua`
- **Decisões Técnicas e Observações:**
  - *Arquitetura frame a frame:* O motor foi desenhado para processamento estritamente desacoplado, permitindo que módulos externos (ex.: Flutter via streaming de imagem ou API) enviem cada frame sequencialmente sem necessitar de processamento em lote.
  - *Preservação de Legados:* Atendendo à diretriz explícita do usuário, os arquivos legados (`exercícios_fsm.py`, `Modularização.py`, `dev_ombro-inicial.py`, `dtw_inicial.py`) foram preservados no repositório durante a construção e teste dos novos componentes.
  - *Âncora de Ruído em Deltas:* Em vez de atualizar a referência a cada frame (o que anulava movimentos em cadências lentas), a referência agora só avança quando $\Delta \ge 1.2^\circ$, acumulando variações lentas com precisão.
  - *Retenção Transiente na FSM:* A FSM agora armazena em `erros_repeticao_atual` qualquer erro ocorrido nas fases 1, 2 ou 3, garantindo que o fechamento na fase 0 devolva o histórico completo daquela repetição para dedução justa na pontuação.
- **Estado Resultante / Próximos Passos:**
  - Camadas geométrica e de estados concluídas e cobertas por testes automatizados (`pytest`).
  - Próximos passos ao retomar a sprint: `TASK-04` (Consolidação do motor DTW vetorizado em `dtw_evaluator.py`), `TASK-05` (Segmentador canônico e recorte uniforme de gabaritos) e `TASK-06` (Orquestrador de Sessão e Avaliador de Pontuação).


### [Entrada #001] 2026-10-20 — Estruturação de Contexto, Diretrizes de Engenharia de Software e Devlog
- **Objetivo / Demanda:** Mapear integralmente o estado atual da branch `IA` (estimação de pose e detecção de execução de exercícios), criar documentação de recuperação imediata de contexto para agentes de IA, estabelecer diretrizes de desenvolvimento orientadas a Histórias de Usuário, Tasks Atômicas com Artefatos e Commits Incrementais, e iniciar o Devlog oficial.
- **Tasks Executadas e Artefatos Gerados:**
  - `[TASK-00.1]` Auditoria completa da árvore de arquivos, histórico Git e contratos entre módulos da branch `IA` $\rightarrow$ **Artefato:** [`CONTEXTO_IA.md`](./CONTEXTO_IA.md).
  - `[TASK-00.2]` Elaboração do protocolo de engenharia de software (Decomposição de US em Tasks Atômicas, geração de artefatos, estratégia de commits incrementais, SOLID e testes sintéticos) $\rightarrow$ **Artefato:** [`DIRETRIZES_DESENVOLVIMENTO.md`](./DIRETRIZES_DESENVOLVIMENTO.md).
  - `[TASK-00.3]` Criação do registro contínuo de mudanças com linha do tempo retrospectiva e template padronizado $\rightarrow$ **Artefato:** [`DEVLOG.md`](./DEVLOG.md).
  - `[TASK-00.4]` Criação do ponto de entrada rápido para agentes autônomos $\rightarrow$ **Artefato:** [`AGENTS.md`](./AGENTS.md).
- **Diagnóstico Técnico Levantado na Auditoria:**
  1. O núcleo de avaliação em tempo real (`app_tempo_real.py`, `calculo_angulos.py`, `exercicios_fsm.py`, `buffer_repeticao.py`, `dtw_inicial.py`, `gabarito.py`, `extrator_video.py`) está funcional e suporta 3 exercícios: **Desenvolvimento de Ombro**, **Agachamento Livre** e **Rosca Direta de Bíceps**.
  2. Foram identificados débitos técnicos importantes documentados na Seção 5 de [`CONTEXTO_IA.md`](./CONTEXTO_IA.md):
     - Quebra de assinatura em `comparar_exercicio.py` ao instanciar `ExtratorVideo` sem o parâmetro `articulacoes`.
     - Coexistência de duas implementações de DTW (`dtw_inicial.py` vs. `dtw_evaluator.py`) e duas versões da FSM de ombro (`dev_ombro-inicial.py` vs. `exercicios_fsm.py`).
     - Presença de arquivos duplicados com acento (`exercícios_fsm.py`), código legado quebrado (`Modularização.py`), e pasta aninhada não rastreada (`EngSoftTrabalho_Personal_TrainerIA/`).
- **Estado Resultante / Próximos Passos Sugeridos:**
  - Repositório documentado e pronto para receber Histórias de Usuário estruturadas.
  - Sugere-se como primeira manutenção técnica (ou preliminar à próxima US) sanar a assinatura de `comparar_exercicio.py`, unificar os módulos de DTW/FSM e higienizar arquivos duplicados/legados em commits atômicos.

---

### [Entrada #000] Retrospectiva (2026-09-22 a 2026-10-20) — Evolução Inicial até a Arquitetura Híbrida (FSM + DTW)
> *Resumo histórico consolidado a partir do `git log` da branch `IA` para preservação de memória técnica.*

- **Fase 1 — Primeiros Experimentos Geométricos (`3e80493` a `2893bbb`, Set/2026):**
  - Desenvolvimento inicial concentrado em `main.py`: cálculo de distâncias e ângulos das axilas/ombros com MediaPipe, lógica preliminar de contagem de repetições para séries de 10.
- **Fase 2 — Modularização Preliminar e Experimento com ML Tabular (`1b6d936` a `435c481`, Set–Out/2026):**
  - Criação de `Modularização.py`, `maquina_estados.py`, `processar_video.py` e `treinar_modelo.py`.
  - Abordagem testada: extrair valores agregados do vídeo inteiro (`cotovelo_min`, `cotovelo_max`, `ombro_variacao`) e passar para um modelo `scikit-learn` (`meu_personal_trainer_ia.pkl`), gerando `dataset_pronto_para_ia.csv` e `relatorio_avaliacoes_ia.csv`.
  - *Limitação identificada:* Resumir o vídeo inteiro apenas a `min/max` perdia toda a informação temporal da trajetória, não isolava repetições individuais e não explicava ao aluno onde estava o erro biomecânico.
- **Fase 3 — Pivô Arquitetural para Pipeline Biomecânico Híbrido FSM + DTW (`65b5a83`, 2026-10-20):**
  - Limpeza dos arquivos Flutter da branch `IA` para isolar o escopo de Visão Computacional.
  - Introdução da arquitetura baseada em séries temporais por repetição:
    - `calculo_angulos.py`: cálculo vetorial 2D por articulação e checagem de visibilidade.
    - `dev_ombro-inicial.py` e `exercícios_fsm.py`: máquinas de estados de 4 fases (`0: Repouso`, `1: Ida`, `2: Pico`, `3: Retorno`).
    - `buffer_repeticao.py`: segmentador automático de repetições guiado pela FSM.
    - `dtw_inicial.py` e `gabarito.py`: alinhamento temporal via Dynamic Time Warping contra gabarito JSON do especialista.
    - `extrator_video.py` e `comparar_exercicio.py`: extração de série temporal de vídeos `.mp4` e geração de laudo pós-repetição.
- **Fase 4 — Consolidação Multi-Exercício e Avaliação em Tempo Real (`c992f15`, 2026-10-20):**
  - Criação de `app_tempo_real.py` integrando webcam (OpenCV), MediaPipe (`RunningMode.VIDEO` com `pose_landmarker_lite.task`), desenho de esqueleto dinâmico e painel HUD.
  - Padronização de `exercicios_fsm.py` (sem acento no nome) com `ExercicioBaseFSM` e `CATALOGO_EXERCICIOS` cobrindo **Desenvolvimento de Ombro (`[1]`)**, **Agachamento Livre (`[2]`)** e **Rosca Direta de Bíceps (`[3]`)**, com suporte a alternância de lado direito/esquerdo (`[L]`).
  - Geração e versionamento dos gabaritos padrão (`gabarito_especialista_ombro.json`, `gabarito_especialista_agachamento.json`, `gabarito_especialista_rosca.json`).
  - Criação (ainda untracked) de `dtw_evaluator.py` e `exemplo_integracao.py` explorando uma modelagem orientada a objetos mais rica para o DTW (com janela de Sakoe-Chiba e cálculo vetorizado).
