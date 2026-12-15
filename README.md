# Potencializador IA

Microsserviço de **Inteligência Artificial** responsável por analisar e aprimorar os cardápios dos restaurantes cadastrados no Appetito.

Utilizando **LangChain + GPT-4o-mini**, o serviço recebe uma lista de produtos e retorna sugestões otimizadas de nomes e descrições com foco em **copywriting gastronômico de alta conversão** — tornando os itens do cardápio mais atrativos e vendedores.

> O serviço opera de forma totalmente independente do backend principal, sem nenhuma dependência direta entre eles.

---

## Índice

- [Visão Geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Pré-requisitos](#pré-requisitos)
- [Variáveis de Ambiente](#variáveis-de-ambiente)
- [Instalação e Execução](#instalação-e-execução)
  - [Desenvolvimento local (sem Docker)](#desenvolvimento-local-sem-docker)
  - [Com Docker Compose](#com-docker-compose)
- [Endpoints da API](#endpoints-da-api)
  - [Root](#root)
  - [Health Check](#health-check)
  - [Analyze Menu](#analyze-menu)
- [Autenticação](#autenticação)
- [Modo Fallback (Mock)](#modo-fallback-mock)
- [Fluxo de Funcionamento](#fluxo-de-funcionamento)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Dependências](#dependências)

---

## Visão Geral

| Atributo         | Valor                                      |
|------------------|--------------------------------------------|
| Porta padrão     | `8001`                                     |
| Framework        | FastAPI + Uvicorn                          |
| IA               | LangChain + OpenAI GPT-4o-mini             |
| Autenticação     | Header `X-User-Id` (injetado pelo proxy)   |
| Python           | 3.12+                                      |

---

## Arquitetura

```
┌─────────────────────────────────────────────────────────────┐
│                     Potencializador IA                      │
│                        (porta 8001)                         │
│                                                             │
│   Frontend (Next.js)                                        │
│       │                                                     │
│       │ POST /api/proxy/services/potencializador/analyze    │
│       ▼                                                     │
│   Next.js API Route (proxy)                                 │
│       │ injeta header X-User-Id                             │
│       │                                                     │
│       ▼                                                     │
│   POST /potencializador/analyze                             │
│       │                                                     │
│       ▼                                                     │
│   ┌──────────────────────────────────────────────────────┐  │
│   │                    router.py                         │  │
│   │                                                      │  │
│   │   Valida X-User-Id → monta prompt → LangChain Chain  │  │
│   │          │                                           │  │
│   │          ▼                                           │  │
│   │   OPENAI_API_KEY válida?                             │  │
│   │    ├── SIM → GPT-4o-mini (structured output)        │  │
│   │    └── NÃO → Fallback mock                          │  │
│   └──────────────────────────────────────────────────────┘  │
│                                                             │
│   Retorna: { suggestions: [...] }                           │
└─────────────────────────────────────────────────────────────┘
```

---

## Pré-requisitos

- Python 3.12 ou superior
- Chave da API da [OpenAI](https://platform.openai.com) com acesso ao modelo `gpt-4o-mini`
  - *(Opcional — sem a chave, o serviço opera em modo fallback/mock)*

---

## Variáveis de Ambiente

Copie o arquivo de exemplo e preencha com suas credenciais:

```bash
cp .env.example .env
```

| Variável          | Obrigatório | Descrição                                                                    |
|-------------------|:-----------:|------------------------------------------------------------------------------|
| `OPENAI_API_KEY`  | ⚠️           | Chave da OpenAI. Sem ela, o serviço opera em modo mock automaticamente.     |
| `ALLOWED_ORIGINS` | ❌           | Origens permitidas no CORS, separadas por vírgula (padrão: `http://localhost:3000`) |
| `PORT`            | ❌           | Porta do servidor (padrão: `8001`)                                           |

> A ausência de `OPENAI_API_KEY` **não causa erros** — o serviço simplesmente retorna sugestões de demonstração via modo fallback. Ideal para desenvolvimento sem custo de API.

---

## Instalação e Execução

### Desenvolvimento local (sem Docker)

```bash
# 1. Crie e ative um ambiente virtual
python -m venv venv
source venv/bin/activate       # Linux/macOS
venv\Scripts\activate          # Windows

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env com sua chave OpenAI

# 4. Inicie o servidor com hot reload
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

O serviço estará disponível em: `http://localhost:8001`

Documentação interativa (Swagger): `http://localhost:8001/docs`

Documentação alternativa (ReDoc): `http://localhost:8001/redoc`

### Com Docker Compose

```bash
# Configure o .env antes de subir
cp .env.example .env

# Subir o serviço
docker compose up --build

# Subir em background
docker compose up -d --build

# Ver logs em tempo real
docker compose logs -f

# Parar
docker compose down
```

---

## Endpoints da API

### Root

```http
GET /
```

**Resposta:**
```json
{
  "service": "potencializador_ia",
  "status": "running"
}
```

---

### Health Check

```http
GET /health
```

**Resposta:**
```json
{
  "status": "healthy",
  "service": "potencializador_ia"
}
```

---

### Analyze Menu

```http
POST /potencializador/analyze
```

Analisa e aprimora os produtos do cardápio utilizando IA. Retorna sugestões de nomes e descrições otimizadas para conversão.

**Headers obrigatórios:**

| Header       | Descrição                                                      |
|--------------|----------------------------------------------------------------|
| `X-User-Id`  | ID do usuário autenticado, injetado automaticamente pelo proxy Next.js |

**Body:**
```json
{
  "products": [
    {
      "id": "uuid-do-produto-1",
      "name": "Frango Grelhado",
      "description": "Frango temperado e grelhado"
    },
    {
      "id": "uuid-do-produto-2",
      "name": "Suco de Laranja",
      "description": null
    }
  ]
}
```

| Campo                  | Tipo            | Obrigatório | Descrição                                          |
|------------------------|-----------------|:-----------:|----------------------------------------------------|
| `products`             | `array`         | ✅           | Lista de produtos a serem analisados               |
| `products[].id`        | `string`        | ✅           | ID único do produto (para correlacionar a resposta)|
| `products[].name`      | `string`        | ✅           | Nome atual do produto                              |
| `products[].description` | `string\|null` | ❌           | Descrição atual (pode estar em branco)             |

**Resposta:**
```json
{
  "suggestions": [
    {
      "id": "uuid-do-produto-1",
      "originalName": "Frango Grelhado",
      "suggestedName": "Filé de Frango Grelhado ao Molho de Ervas",
      "originalDescription": "Frango temperado e grelhado",
      "suggestedDescription": "Suculento filé de frango marinado em ervas frescas e grelhado no ponto certo — douradinho por fora, macio e cheio de sabor por dentro. Uma escolha leve e irresistível."
    },
    {
      "id": "uuid-do-produto-2",
      "originalName": "Suco de Laranja",
      "suggestedName": "Suco de Laranja Natural Espremido na Hora",
      "originalDescription": null,
      "suggestedDescription": "Feito com laranjas selecionadas, espremidas na hora para preservar todo o frescor, a doçura e as vitaminas. Refrescante e cheio de vida."
    }
  ]
}
```

| Campo                       | Tipo            | Descrição                                   |
|-----------------------------|-----------------|---------------------------------------------|
| `suggestions`               | `array`         | Lista de sugestões, uma por produto         |
| `suggestions[].id`          | `string`        | ID do produto original (para correlação)    |
| `suggestions[].originalName`| `string`        | Nome original enviado                       |
| `suggestions[].suggestedName`| `string`       | Nome sugerido pela IA                       |
| `suggestions[].originalDescription` | `string\|null` | Descrição original enviada       |
| `suggestions[].suggestedDescription` | `string`  | Descrição sugerida pela IA       |

**Resposta quando lista vazia:**
```json
{
  "suggestions": []
}
```

**Erro de autenticação (sem X-User-Id):**
```json
{
  "detail": "Não autorizado. Header X-User-Id ausente."
}
```

---

## Autenticação

O serviço utiliza um esquema de autenticação simples via header HTTP:

```
X-User-Id: <id-do-usuario>
```

Este header **não é enviado pelo navegador diretamente** — ele é injetado pela rota de proxy do Next.js (`/api/proxy/services/potencializador/...`) após verificar a sessão do usuário autenticado no Supabase.

Isso garante que:
1. O serviço nunca é acessado diretamente por clientes não autenticados
2. A validação de sessão fica centralizada no Next.js
3. O microsserviço não precisa gerenciar JWT ou Supabase Auth diretamente

---

## Modo Fallback (Mock)

O serviço detecta automaticamente se a chave da OpenAI está ausente ou inválida e ativa o **modo mock**, que retorna sugestões de demonstração sem custo algum:

| Condição                                              | Comportamento         |
|-------------------------------------------------------|-----------------------|
| `OPENAI_API_KEY` não configurada                      | → Modo mock           |
| `OPENAI_API_KEY` contém `"sua-chave-openai"`          | → Modo mock           |
| Erro na chamada à API da OpenAI (timeout, cota, etc.) | → Modo mock (fallback)|
| `OPENAI_API_KEY` válida                               | → IA real (GPT-4o-mini)|

> **No modo mock**, apenas os **3 primeiros produtos** da lista recebem sugestões, com o padrão `"[Nome] Premium"` e uma descrição genérica. É ideal para testar a integração do frontend sem custo.

---

## Fluxo de Funcionamento

```
Frontend envia lista de produtos
         │
         ▼
Next.js proxy valida sessão → injeta X-User-Id
         │
         ▼
POST /potencializador/analyze
         │
         ▼
Valida header X-User-Id
  └── Ausente? → 401 Unauthorized
         │
         ▼
Lista de produtos vazia?
  └── SIM → retorna { suggestions: [] }
         │
         ▼
OPENAI_API_KEY válida?
  ├── NÃO → _mock_suggestions() → retorna até 3 sugestões de demonstração
  └── SIM ──▶ Monta prompt LangChain com os produtos em JSON
                    │
                    ▼
              ChatOpenAI (gpt-4o-mini) com structured output
                    │
                    ▼
              Retorna SuggestionsOutput validado pelo Pydantic
                    │
              Erro na chamada?
              └── SIM → _mock_suggestions() (fallback silencioso)
         │
         ▼
Retorna { suggestions: [...] }
```

---

## Estrutura do Projeto

```
potencializador_ia/
├── main.py            # Entrypoint FastAPI — configura app, CORS e inclui o router
├── router.py          # Endpoint /potencializador/analyze, modelos Pydantic e lógica de IA
├── requirements.txt   # Dependências Python
├── Dockerfile         # Imagem Docker (Python 3.12-slim)
├── docker-compose.yml # Configuração Docker Compose para execução isolada
├── .env.example       # Template de variáveis de ambiente
└── README.md          # Esta documentação
```

---

## Dependências

| Biblioteca           | Versão mínima | Uso                                                   |
|----------------------|:-------------:|-------------------------------------------------------|
| `fastapi`            | 0.111.0       | Framework web assíncrono                              |
| `uvicorn[standard]`  | 0.30.1        | Servidor ASGI de produção                            |
| `pydantic`           | 2.7.4         | Validação e structured output da resposta da IA      |
| `python-dotenv`      | 1.0.1         | Carregamento de variáveis do arquivo `.env`           |
| `langchain-core`     | 0.2.10        | Abstrações de chains, prompts e modelos              |
| `langchain-openai`   | 0.1.9         | Integração LangChain com a API da OpenAI             |
| `supabase`           | 2.5.1         | SDK Supabase (disponível para extensões futuras)     |
| `httpx`              | 0.27.0        | Cliente HTTP assíncrono                              |
| `python-multipart`   | 0.0.22        | Suporte a multipart/form-data no FastAPI             |
