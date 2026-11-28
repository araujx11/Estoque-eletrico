# Apresentação final e vídeos — ElectroStock 1.0.0

Plano da Sprint 12: sequência da apresentação, divisão das falas, tempos, roteiro dos dois vídeos e checklist técnico.
Os papéis seguem as responsabilidades de cada integrante desde a Sprint 01.

| Integrante | Papel no projeto | Parte que apresenta |
|---|---|---|
| Paulo Vinicius Feliciano de Souza | Scrum Master / Product Owner; requisitos e documentação | abertura, problema, solução, perfis, encerramento |
| Wagner Vinícius Cassimiro da Silva | back-end, regras de negócio, APIs | arquitetura, tecnologias, demonstração dos módulos |
| Lucas Araújo da Silva | banco, processamento paralelo, concorrência, testes | componente de processamento, diagnóstico, concorrência, testes |

## 1. Sequência da apresentação ao vivo (alvo: 10 minutos)

| # | Tempo | Quem | Conteúdo | O que aparece na tela |
|---|---|---|---|---|
| 1 | 0:00–0:45 | Paulo | Problema: várias obras pedem o mesmo material ao mesmo tempo; sem controle, o estoque é «prometido» duas vezes | slide do problema |
| 2 | 0:45–1:30 | Paulo | Solução e perfis (gestor, almoxarife, engenheiro) | tela de login e menu por perfil |
| 3 | 1:30–2:45 | Wagner | Arquitetura e tecnologias: FastAPI, PostgreSQL, fila + workers, lock no banco, frontend | `docs/img/arquitetura.png` |
| 4 | 2:45–5:00 | Wagner | Módulos: materiais (validação de unidade), obras, **pedido com dois materiais feito ao vivo**, movimentações, relatórios com CSV | sistema rodando |
| 5 | 5:00–6:30 | Lucas | Componente de processamento: prioridade, senhas por material, `SELECT … FOR UPDATE`; **Diagnóstico** com semáforo e «e se…?» | Diagnóstico (API com `N_WORKERS=0`) |
| 6 | 6:30–7:30 | Lucas | Reinicia com `N_WORKERS=1`: os pedidos saem **exatamente como o diagnóstico previu** | Requisições |
| 7 | 7:30–8:30 | Lucas | Cenário do enunciado (`demo_concorrencia.py`: 100 m, 40/30/50 simultâneos, estoque final 0) e resultado do benchmark (sem lock: 2 394 unidades a mais) | terminal + gráfico do benchmark |
| 8 | 8:30–9:15 | Lucas | Qualidade: 502 testes, 96 % de cobertura, matriz de permissões, roteiros de navegador | terminal com `pytest` (resultado salvo) |
| 9 | 9:15–10:00 | Paulo | Resultados, limitações registradas, próximos passos e encerramento | slide final |

Reserva: se algo falhar ao vivo, usar as tomadas gravadas (seção 3) do mesmo trecho.

## 2. Vídeo horizontal (16:9, até 10 minutos)

Segue a mesma sequência da seção 1, com narração de cada integrante sobre as tomadas de tela.

| Bloco | Duração | Imagem | Narração (resumo) |
|---|---|---|---|
| Abertura | 0:30 | logotipo ElectroStock + obra / almoxarifado | «Três obras, 100 metros de cabo, 120 metros pedidos ao mesmo tempo. Quem recebe?» |
| Problema e solução | 1:00 | slides | condição de corrida no estoque; o que o sistema garante |
| Arquitetura | 1:15 | diagrama de arquitetura animado por partes | API, fila, workers, lock no banco, frontend |
| Demonstração | 3:00 | tomada B (pedido ao vivo), telas de materiais, movimentações, relatórios | fluxo do almoxarife e do engenheiro |
| Componente de processamento | 2:30 | tomada A (diagnóstico), terminal do cenário de concorrência, gráficos do benchmark | previsão × resultado real; sem lock × com lock |
| Qualidade e encerramento | 1:15 | resultado dos testes, equipe | 502 testes, cobertura, próximos passos |
| **Total** | **9:30** | | |

Produção: gravar a narração por blocos (cada integrante grava o seu), montar no CapCut ou Clipchamp em 1920×1080, legendas em português,
música baixa sem direitos autorais. Exportar em MP4 (H.264).

## 3. Vídeo vertical (9:16, Instagram, até 60 segundos)

| Cena | Tempo | Imagem | Texto na tela |
|---|---|---|---|
| 1. Gancho | 0–4 s | rolo de cabo + celular com o app | «100 m de cabo. 3 obras pedindo 120 m. E agora?» |
| 2. O pedido | 4–14 s | tomada C: engenheiro faz o pedido pelo celular | «O engenheiro pede pelo celular…» |
| 3. A disputa | 14–26 s | três pedidos chegando ao mesmo tempo (animação) | «…e o sistema decide por prioridade, em paralelo» |
| 4. O resultado | 26–38 s | status Aprovada / Parcial em tempo real | «Ninguém recebe o que não existe. Estoque nunca negativo.» |
| 5. A previsão | 38–50 s | tomada A: semáforo do diagnóstico | «E avisa o déficit antes de acontecer» |
| 6. Fechamento | 50–60 s | equipe + nome do projeto | «ElectroStock · Fábrica de Software · Grupo 9» |

Legenda do post: apresentação do projeto e da equipe, com marcação de **@pryscillabgoncalves** e **@antenorparnaiba**
(e do perfil da instituição). Exportar 1080×1920 MP4; legendas embutidas (muita gente assiste sem som).

## 4. Checklist técnico do dia

- [ ] Docker Desktop aberto e `docker compose up -d` (contêiner `estoque_postgres` em execução)
- [ ] `.env` com `SECRET_KEY` própria; banco com a demonstração carregada (`python -m scripts.seed_demo --reset` na véspera)
- [ ] Subir com `$env:N_WORKERS = "0"` para o Diagnóstico; ter o comando com `N_WORKERS=1` pronto em outro terminal
- [ ] Abrir `http://127.0.0.1:8000/` (não `localhost`) já logado como gestor em uma aba e engenheiro em outra (janela anônima)
- [ ] Gráficos do dashboard aparecem sem internet (Chart.js servido pelo próprio sistema desde a 1.0.0)
- [ ] Terminal com `python demo_concorrencia.py` pronto (rodar com `N_WORKERS=3`)
- [ ] Resultado do `pytest` salvo em arquivo (a suíte leva ~4 min: não rodar ao vivo)
- [ ] Tomadas de vídeo abertas como reserva
- [ ] Zoom do navegador em 110–125 % para o projetor; notificações do sistema desligadas
