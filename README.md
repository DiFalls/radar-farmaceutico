# Radar Farmacêutico

Agente de monitoramento de concursos, seleções públicas, residências, bolsas e oportunidades profissionais para a área farmacêutica.

## Arquitetura gratuita

- **GitHub Actions:** execução agendada na nuvem (sem depender do computador do usuário).
- **Supabase Free:** PostgreSQL permanente para oportunidades, histórico e compromissos.
- **Google News RSS:** descoberta inicial de notícias e publicações sem chave de API.
- **Telegram Bot API:** canal opcional de notificação no celular.
- **Painel web:** será adicionado nesta base; a publicação gratuita será configurada em etapa separada.

> Não cadastrar cartão, não ativar serviços pagos e não habilitar upgrades automáticos. O uso dos planos gratuitos depende dos limites e das políticas dos provedores, que podem mudar.

## Preferências do monitoramento

### Concursos e seleções públicas
Abrangência nacional. Priorizar editais que permitam realizar a prova no Ceará. Quando o local de prova ainda não estiver confirmado, registrar como pendência de verificação, sem afirmar que há prova no Ceará.

### Oportunidades profissionais
- Presenciais: Ceará.
- Híbridas e remotas: todo o Brasil.
- 12x36: remuneração mínima de R$ 2.000.
- Outras escalas: remuneração estritamente superior a R$ 2.000.
- Remuneração ou escala não informadas: manter para análise, sinalizando a informação ausente.
- Descartar apenas quando as informações disponíveis comprovarem que a vaga não atende aos limites.

### Categorias
Concursos públicos; seleções temporárias; residências; bolsas e pesquisa; indústria farmacêutica; farmácia clínica e hospitalar; docência; assuntos regulatórios; documentação técnica; trabalho remoto compatível.

## Configuração do GitHub Actions

No repositório, abra **Settings → Secrets and variables → Actions → New repository secret** e cadastre:

| Secret | Valor |
|---|---|
| `SUPABASE_URL` | URL do projeto Supabase |
| `SUPABASE_SERVICE_ROLE_KEY` | Chave secreta de servidor do Supabase (nunca publicar no código) |

Notificação opcional pelo Telegram:

| Secret | Valor |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token criado no BotFather |
| `TELEGRAM_CHAT_ID` | ID do chat autorizado |

**Nunca** use a service-role key no frontend, no README, em commits, screenshots ou mensagens. Ela ignora RLS e deve existir somente como GitHub Actions Secret.

## Execução

O workflow `.github/workflows/daily-monitor.yml` executa diariamente às 10:00 UTC (07:00 em Fortaleza, UTC−3), além de permitir execução manual.

Agendamentos do GitHub Actions podem atrasar em períodos de alta demanda. O cron não é garantia de execução exatamente às 07:00.

## Estado atual

Este repositório inicia com descoberta por feeds RSS de notícias. O pipeline classifica por regras, deduplica e armazena resultados no Supabase. Isso é uma primeira camada automatizada, não um modelo generativo autônomo: os registros precisam ser conferidos no edital ou anúncio oficial antes de qualquer decisão.

Painel autenticado, cadastro de candidatura, geração efetiva dos lembretes e publicação do painel serão etapas seguintes. Até que o painel esteja implantado e testado, não considerar essas funcionalidades prontas.
