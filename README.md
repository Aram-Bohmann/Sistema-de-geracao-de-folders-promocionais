# 🛒 Sistema de Geração de Folders Promocionais

![Status](https://img.shields.io/badge/STATUS-EM%20CONSTRU%C3%87%C3%83O-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/PYTHON-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Poetry](https://img.shields.io/badge/POETRY-DEPEND%C3%8ANCIAS-60A5FA?style=for-the-badge&logo=poetry&logoColor=white)
![Streamlit](https://img.shields.io/badge/STREAMLIT-WEB%20APP-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pillow](https://img.shields.io/badge/PILLOW-IMAGENS-2E7D32?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLITE-BIBLIOTECA-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

> **Gere folders e encartes de ofertas padronizados em segundos, de um produto ou de uma lista inteira**
> Aplicação web em Python para acelerar a divulgação de ofertas e garantir identidade visual consistente.

> [!WARNING]
> 🚧 **Projeto em construção.** Os scripts ainda estão sendo desenvolvidos e serão adicionados ao repositório em breve. Esta documentação descreve o escopo planejado e será atualizada conforme o avanço do projeto.

---

## 📖 Sobre o Projeto

Em uma operação comercial, **tempo é venda**: quanto mais ágil o negócio é em transmitir suas ofertas aos clientes, mais rápido a venda acontece. Hoje, montar folders promocionais costuma ser um processo manual, repetitivo e lento.

Ao mesmo tempo, gerar folders **exclusivamente com IA** traz outro problema: **falta de padronização**. Cada imagem sai com layout, fontes e cores diferentes, o que enfraquece a identidade visual da empresa.

Este projeto resolve os dois problemas com uma aplicação simples e intuitiva, onde o usuário escolhe um modelo, preenche os dados do produto e recebe o folder pronto para baixar ou compartilhar.

## 🎯 Objetivo

Reduzir o tempo entre **decidir uma oferta** e **publicá-la**, entregando folders com padrão visual profissional, de forma individual ou em massa, sem exigir conhecimento de design por parte do usuário.

### ❌ Problemas × ✅ Soluções

| ❌ Problema | ✅ Solução |
|------------|-----------|
| Criação manual de folders consome tempo da equipe comercial | Geração automática a partir de modelos prontos |
| Folders feitos só com IA não seguem padrão visual | Modelos fixos com layout, fontes e cores definidos |
| Muitos produtos em oferta ao mesmo tempo | Geração em massa a partir de planilha Excel ou CSV |
| Fotos de produto com fundos variados | Remoção automática de fundo |
| Retrabalho ao recriar folders já feitos | Biblioteca pesquisável com dados e imagens salvos |
| Etapas extras para divulgar | Compartilhamento pelo menu nativo do celular ou por link |

---

## 🧠 Princípio de Arquitetura: Dados Separados do Visual

A decisão central do projeto é **nunca tratar o PNG como o dado principal**. Cada oferta é salva como **dados estruturados** (nome, preços, descrições, foto), e cada modelo visual é um **arquivo de configuração** (JSON/YAML) com posições, fontes, cores e tamanhos.

```
Dados do produto  +  Configuração do modelo  →  Renderização (Pillow)  →  PNG / JPG / PDF
```

Essa separação é o que torna possível:

- ✅ **Trocar o estilo** depois de gerar, sem redigitar nada
- ✅ **Criar novos modelos** sem alterar o código
- ✅ **Regerar folders antigos** da biblioteca em outro modelo ou tamanho
- ✅ **Pesquisar** por nome, data, modelo ou faixa de preço

---

## ✨ Funcionalidades Planejadas

| # | Funcionalidade | Descrição | Versão |
|---|---------------|-----------|--------|
| 1 | 🎨 **Seleção de modelo** | Usuário escolhe o modelo visual desejado | v0.1 |
| 2 | 📝 **Formulário do produto** | Preenchimento dos dados de cada oferta | v0.1 |
| 3 | 🧩 **Layout dinâmico** | Imagem gerada sem quebrar com campos vazios ou textos longos | v0.1 |
| 4 | 🏷️ **Selo da empresa** | Upload da logo para aplicar como selo nos folders | v0.1 |
| 5 | 💾 **Download** | Download do folder em PNG e JPG | v0.1 |
| 6 | 📋 **Ofertas em massa** | Upload de planilha (Excel ou CSV) + fotos para gerar vários folders | v0.2 |
| 7 | 🗞️ **Encarte** | Encarte único com todos os produtos, em versão minimalista | v0.2 |
| 8 | 📦 **Download em lote** | Todos os folders de uma vez em .zip, encarte em PDF | v0.2 |
| 9 | ✂️ **Remoção de fundo** | Recorte automático da foto do produto | v0.2 |
| 10 | 🔄 **Troca de estilo** | Mudar o modelo após gerar, mantendo os dados | v0.3 |
| 11 | 📐 **Tamanhos por canal** | Post, story e encarte para impressão | v0.3 |
| 12 | 🗂️ **Biblioteca de folders** | Base de ofertas já criadas, com busca e regeração | v0.3 |
| 13 | 📲 **Compartilhamento** | Menu nativo do celular (Web Share API) e link público | v1.0 |
| 14 | ☁️ **Google Drive** | Envio dos folders direto para o Drive | v1.0 |

---

## 🧾 Dados do Produto

Campos que o usuário poderá informar para cada oferta. **Nenhum campo é obrigatório para o sistema funcionar**: o layout se ajusta automaticamente aos dados disponíveis.

| Campo | Tipo | Exemplo | Uso no folder |
|-------|------|---------|---------------|
| Nome do Produto | Texto | Ração Premium 15kg | Título principal |
| Preço Antes da Promoção | Decimal | R$ 189,90 | Preço riscado ("de") |
| Preço na Promoção | Decimal | R$ 149,90 | Preço em destaque ("por") |
| Preço CNPJ com I.E. | Decimal | R$ 139,90 | Preço para empresas com Inscrição Estadual |
| Descrição_01 | Texto | Alta digestibilidade | Benefício 1 |
| Descrição_02 | Texto | Sem corantes | Benefício 2 |
| Descrição_03 | Texto | Para cães adultos | Benefício 3 |
| Foto do Produto | Imagem | `racao.png` | Imagem central |

### 🧩 Regras do Layout Dinâmico

```
Preço Antes vazio      → oculta o preço riscado e centraliza o preço promocional
Preço CNPJ vazio       → remove o bloco de preço para empresas
Descrições vazias      → reorganiza os benefícios existentes, sem espaços em branco
Foto ausente           → usa imagem padrão (placeholder) do modelo
Nome muito longo       → quebra de linha e redução automática da fonte
Preços                 → formatação no padrão brasileiro (R$ 1.299,90)
```

### ⚠️ Validações

```
Preço promocional maior que o preço "de"   → aviso ao usuário
Preço CNPJ maior que o preço promocional   → aviso ao usuário
Foto em formato não suportado               → mensagem de erro amigável
```

---

## 📋 Ofertas em Massa

A planilha (Excel ou CSV) traz uma linha por produto, com as mesmas colunas do formulário. Como planilhas não carregam bem imagens, a **foto é referenciada pela coluna `foto`**, que aceita três formas:

| Forma | Exemplo na coluna `foto` | Como funciona |
|-------|--------------------------|---------------|
| 📦 **Arquivo em .zip** | `racao_premium.png` | Usuário envia a planilha + um .zip com as fotos; o sistema associa pelo nome do arquivo |
| 🔗 **Link** | `https://.../racao.png` | O sistema baixa a imagem pelo endereço |
| 🗂️ **Biblioteca** | *(vazio)* | O sistema procura uma foto já usada para o mesmo produto |

Um modelo de planilha pronto estará disponível em `exemplos/planilha_modelo.xlsx`.

---

## 📐 Formatos de Saída

| Saída | Dimensão | Arquivo | Indicado para |
|-------|----------|---------|---------------|
| **Post** | 1080 × 1080 | PNG / JPG | Feed do Instagram e Facebook |
| **Story** | 1080 × 1920 | PNG / JPG | Stories e status do WhatsApp |
| **Encarte** | A4 | PDF / PNG | Impressão e visão geral das ofertas |

| Tipo | Conteúdo |
|------|----------|
| **Folder individual** | Todos os campos, incluindo os benefícios (Descrição_01 a 03) |
| **Encarte** | Nome, foto e preços, sem os benefícios |

---

## 🔄 Fluxo da Aplicação

```mermaid
flowchart LR
    A[Usuário] --> B{Entrada}
    B -->|Formulário| C[Produto único]
    B -->|Planilha + fotos| D[Lista de produtos]
    C --> E[(Dados salvos)]
    D --> E
    E --> F[Modelo escolhido<br/>JSON/YAML]
    F --> G[Renderização Pillow<br/>+ selo da empresa]
    G --> H{Trocar estilo?}
    H -->|Sim| F
    H -->|Não| I[Saída]
    I --> J[💾 Download<br/>individual / .zip / PDF]
    I --> K[📲 Compartilhar]
    I --> L[☁️ Google Drive]
    E --> M[🗂️ Biblioteca<br/>pesquisável]
    M --> F
```

---

## 🛠 Stack Tecnológica

| Tecnologia | Função no Projeto |
|------------|-------------------|
| 🐍 **Python** | Linguagem base do sistema |
| 📦 **Poetry** | Gerenciamento de dependências e ambiente virtual |
| 🌐 **Streamlit** | Interface web (site-app) amigável e intuitiva |
| 🖼️ **Pillow** | Leitura das imagens e composição dos folders (textos, preços, fotos, selo) |
| ✂️ **rembg** | Remoção automática do fundo das fotos dos produtos |
| 📊 **openpyxl** | Leitura das planilhas Excel para ofertas em massa |
| 📄 **csv** *(biblioteca padrão)* | Leitura de planilhas CSV |
| 🗄️ **SQLite** | Armazenamento dos dados da biblioteca (versão local) |
| ✅ **pytest** | Testes das combinações de campos vazios e textos longos |

> **Sobre o OpenCV:** foi considerado no início, mas o Pillow já lê os formatos de imagem necessários e o `rembg` cobre o tratamento das fotos. O OpenCV só será adicionado se surgir uma necessidade específica; nesse caso, na versão `opencv-python-headless`, mais leve para servidores.

> **Sobre a publicação online:** o armazenamento de arquivos do Streamlit Community Cloud é temporário. Para a biblioteca funcionar online, os dados e imagens serão migrados para um serviço externo (ex.: Supabase), a definir.

---

## 📁 Estrutura Prevista

> Estrutura inicial planejada, sujeita a alterações durante o desenvolvimento.

```
sistema-folders-promocionais/
├── app.py                    # Ponto de entrada do Streamlit
├── pyproject.toml            # Dependências (Poetry)
├── README.md
├── src/
│   ├── dados/                # Modelo do produto e validações
│   ├── leitura/              # Leitura de Excel, CSV, .zip e links de imagem
│   ├── renderizacao/         # Geração das imagens com Pillow
│   ├── tratamento/           # Remoção de fundo e ajuste das fotos
│   ├── exportacao/           # Download, .zip, PDF, compartilhamento e Drive
│   └── biblioteca/           # Banco de dados e busca
├── modelos/                  # Configurações dos estilos (JSON/YAML)
├── assets/
│   ├── bases/                # Fundos e molduras dos modelos
│   ├── fontes/               # Fontes utilizadas
│   └── placeholders/         # Imagens padrão para campos vazios
├── tests/                    # Testes automatizados
└── exemplos/
    └── planilha_modelo.xlsx  # Modelo de planilha para ofertas em massa
```

---

## 🚀 Como Executar

Requer Python 3.11+ e [Poetry](https://python-poetry.org/docs/#installation) 2.0+.

```bash
# 1. Clonar o repositório
git clone https://github.com/Aram-Bohmann/Sistema-de-geracao-de-folders-promocionais.git
cd Sistema-de-geracao-de-folders-promocionais

# 2. Instalar as dependências com Poetry
poetry install

# 3. Executar a aplicação
poetry run streamlit run app.py

# 4. Rodar os testes
poetry run pytest
```

---

## 🗺️ Roadmap

**✅ Planejamento**
- [x] Definição do escopo e requisitos
- [x] Criação do repositório
- [x] Revisão da arquitetura e da stack

**🎯 v0.1: MVP**
- [x] Configuração do ambiente com Poetry
- [ ] Modelo de dados do produto
- [ ] Primeiro modelo visual em JSON/YAML
- [ ] Interface Streamlit com formulário
- [ ] Layout dinâmico (campos vazios, textos longos, preços em R$)
- [ ] Inserção da logo como selo
- [ ] Download em PNG e JPG

**📋 v0.2: Volume**
- [ ] Geração em massa via Excel e CSV
- [ ] Associação de fotos por .zip e por link
- [ ] Encarte minimalista
- [ ] Download em lote (.zip) e encarte em PDF
- [ ] Remoção automática de fundo

**🎨 v0.3: Flexibilidade**
- [ ] Novos modelos visuais
- [ ] Troca de estilo após a geração
- [ ] Tamanhos de post e story
- [ ] Biblioteca com busca e regeração

**🌐 v1.0: Integrações**
- [ ] Compartilhamento pelo menu nativo do celular e por link
- [ ] Integração com Google Drive
- [ ] Publicação online com armazenamento externo

---

## 💡 Resultados Esperados

| Métrica | Processo Manual | Com o Sistema |
|---------|-----------------|---------------|
| Tempo para criar um folder | Vários minutos | Segundos |
| Ofertas em massa | Uma a uma | Lote via planilha |
| Padronização visual | Variável | 100% nos modelos |
| Troca de layout | Refazer do zero | Um clique |
| Reaproveitamento | Recriação do zero | Busca na biblioteca |

---


## 📞 Contato

**Desenvolvedor:** Aram Bohmann Leite da Luz

[![GitHub](https://img.shields.io/badge/GITHUB-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Aram-Bohmann)
[![LinkedIn](https://img.shields.io/badge/LINKEDIN-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](#)
[![Email](https://img.shields.io/badge/EMAIL-D14836?style=for-the-badge&logo=gmail&logoColor=white)](#)

---

<p align="center">🚧 <b>Em construção</b> · Acompanhe o repositório para ver as atualizações 🚧</p>
