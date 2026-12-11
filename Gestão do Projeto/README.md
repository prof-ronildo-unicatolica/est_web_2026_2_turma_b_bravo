# Gestão de Projeto e Documentação Interna — Equipe Bravo

Bem-vindo à central de gestão da **Equipe Bravo (7 Integrantes)** na disciplina de **Estágio II em Desenvolvimento Web (2026.2)**.

Este diretório contém todos os documentos de governança, padrões de código, divisão de papéis, roteiro diário e acompanhamento do backlog da equipe ao longo das Sprints do semestre.

---

## 📁 Estrutura de Documentos de Gestão

* 🏷️ **[01. Padronização de Nomenclaturas e Git Flow](./01_padroes_nomenclatura.md)**
  * Regras obrigatórias de nomenclatura de branches, convenção de commits (`Conventional Commits`) e processo de revisão de Pull Requests (PRs).
* 👥 **[02. Organização da Equipe e Divisão de Papéis](./02_divisao_atividades_equipe.md)**
  * Composição da Equipe Bravo com os 7 integrantes, divisão por frentes técnicas (Backend, Frontend, Banco de Dados, QA/DevOps) e Matriz RACI.
* 📋 **[03. Backlog de Tasks e Sprints](./03_backlog_tasks_sprints.md)**
  * Detalhamento das tarefas técnicas por Sprint, critérios de aceite (DoD) e acompanhamento de progresso.
* 📦 **[04. Guia de Clone do Repositório](./04_guia_clone_repositorio.md)**
  * Instruções detalhadas para clonar o repositório oficial e configurar remotes no ambiente local.
* 📘 **[05. Playbook de Execução Diária](./05_playbook_execucao_diaria_equipe.md)**
  * Cronograma das 24 tarefas (Sprints 1 a 8), anel fechado de Code Review entre os 7 integrantes, prazos emergenciais e mapeamento de arquivos.
* 🛠️ **[06. Guia Prático de Execução das Tasks](./06_guia_execucao_pratica_tasks.md)**
  * Manual com comandos rápidos de terminal (copiar e colar) para checkout, commit, push e abertura de PRs com revisores definidos (Sprints 1 a 8).
* 🏆 **[07. Plano de Ajustes de Qualidade (7 Integrantes)](./07_plano_ajustes_qualidade_7_integrantes.md)**
  * Divisão das pendências dos relatórios de qualidade (Confiabilidade, Manutenibilidade, Complexidade, Testes e Segurança) para todos os 7 integrantes da equipe, com branches exclusivas e anel fechado de code review.
* ⚡ **[Plano Emergencial de Execução (Sprints 7 e 8)](./PLANO_EMERGENCIAL_SPRINTS_7_E_8.md)**
  * Documento consolidado e executivo para alinhamento rápido da equipe e compartilhamento no Google Drive (Prazo: 25/09/2026 às 23:59).
* 🎯 **[Roteiro Oficial de Apresentação da Banca](./ROTEIRO_APRESENTACAO_BANCA.md)**
  * Roteiro cronometrado de 20 minutos para a banca avaliadora, com credenciais de demonstração, comandos de execução rápida e mapa de arquitetura.

---

## 🎯 Quadro Geral de Acompanhamento (Status Macro)

| Ciclo | Sprint | Tema | Status | Entrega Principal |
| :---: | :---: | :--- | :---: | :--- |
| **MVP** | **S1** | Fundação e Setup do Monorepo | 🟢 Concluído | Docker Compose rodando + Layout Base |
| **MVP** | **S2** | Autenticação & Autorização (JWT/RBAC) ⭐ | 🟢 Concluído | API de Auth segura + Login/Cadastro |
| **MVP** | **S3** | Catálogo: Cidades e Hotéis | 🟢 Concluído | CRUD Admin + Listagem Pública |
| **MVP** | **S4** | Motor de Reservas & Precificação Dinâmica | 🟢 Concluído | Cálculo de diárias e simulação |
| **MVP** | **S5** | Vouchers & Avaliações | 🟢 Concluído | Emissão de voucher e feedback |
| **MVP** | **S6** | Painel Administrativo & Orquestração | 🟢 Concluído | Dashboard Admin e rotas finais |
| **Fase 2** | **S7** | Mensageria Assíncrona, Auditoria & CI/CD | 🟢 Concluído | Worker RabbitMQ/MongoDB + GitHub Actions |
| **Fase 2** | **S8** | Testes E2E, Seed Completo & Release v1.0.0 | 🟡 Em Fase Final | Suíte Pytest Domínio + Seed Banca + Roteiro (PR final em prep.) |
| **Qualidade** | **Ajustes** | Plano de Qualidade (7 Integrantes) | 🟢 Concluído | PRs #59–#68 mesclados nos 5 eixos (issues #54–#58 fechadas; visando Rating A na reanálise) |

---

> *Este diretório é mantido e atualizado pela equipe durante as reuniões de planejamento e revisão de Sprints.*
