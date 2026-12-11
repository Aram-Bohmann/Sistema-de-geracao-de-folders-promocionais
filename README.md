# 🛒 Sistema de Geração de Folders Promocionais

![Status](https://img.shields.io/badge/STATUS-EM%20CONSTRU%C3%87%C3%83O-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/PYTHON-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Poetry](https://img.shields.io/badge/POETRY-DEPEND%C3%8ANCIAS-60A5FA?style=for-the-badge&logo=poetry&logoColor=white)
![Streamlit](https://img.shields.io/badge/STREAMLIT-WEB%20APP-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pillow](https://img.shields.io/badge/PILLOW-PNG-2E7D32?style=for-the-badge)
![OpenCV](https://img.shields.io/badge/OPENCV-IMAGENS-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)

> **Gere folders e encartes de ofertas padronizados em segundos, de um produto ou de uma lista inteira**
> Aplicação web em Python para acelerar a divulgação de ofertas e garantir identidade visual consistente.

> [!WARNING]
> 🚧 **Projeto em construção.** Os scripts ainda estão sendo desenvolvidos e serão adicionados ao repositório em breve. Esta documentação descreve o escopo planejado e será atualizada conforme o avanço do projeto.

---

## 📖 Sobre o Projeto

Em uma operação comercial, **tempo é venda**: quanto mais rápido o negócio consegue transmitir suas ofertas aos clientes, mais rápido a venda acontece. Hoje, montar folders promocionais costuma ser um processo manual, repetitivo e lento.

Ao mesmo tempo, gerar folders **exclusivamente com IA** traz outro problema: **falta de padronização**. Cada imagem sai com layout, fontes e cores diferentes, o que enfraquece a identidade visual da empresa.

Este projeto resolve os dois problemas com uma aplicação simples e intuitiva, onde o usuário escolhe um modelo, preenche os dados do produto e recebe o folder pronto para baixar ou compartilhar.

## 🎯 Objetivo

Reduzir o tempo entre **decidir uma oferta** e **publicá-la**, entregando folders com padrão visual profissional, de forma individual ou em massa, sem exigir conhecimento de design por parte do usuário.

### ❌ Problemas × ✅ Soluções

| ❌ Problema | ✅ Solução |
|------------|-----------|
| Criação manual de folders consome tempo da equipe comercial | Geração automática a partir de modelos prontos |
| Folders feitos só com IA não seguem padrão visual | Modelos fixos com layout, fontes e cores definidos |
| Muitos produtos em oferta ao mesmo tempo | Geração em massa a partir de planilha Excel |
| Retrabalho ao recriar folders já feitos | Biblioteca pesquisável de PNGs já gerados |
| Etapas extras para divulgar (baixar → abrir rede social → enviar) | Compartilhamento direto para as redes sociais |

---

## ✨ Funcionalidades Planejadas

| # | Funcionalidade | Descrição | Status |
|---|---------------|-----------|--------|
| 1 | 🎨 **Seleção de modelo** | Usuário escolhe o modelo de PNG desejado | 🔲 Planejado |
| 2 | 📝 **Formulário do produto** | Preenchimento dos dados de cada oferta | 🔲 Planejado |
| 3 | 🧩 **Layout dinâmico** | Imagem é gerada sem quebrar mesmo com campos vazios | 🔲 Planejado |
| 4 | 📋 **Ofertas em massa** | Upload de lista de produtos (Excel) para gerar vários folders | 🔲 Planejado |
| 5 | 🗞️ **Encarte** | Encarte único com todos os produtos, em versão minimalista | 🔲 Planejado |
| 6 | 🔄 **Troca de estilo** | Mudar o modelo após gerar, sem redigitar os dados | 🔲 Planejado |
| 7 | 🏷️ **Selo da empresa** | Upload da logo para aplicar como selo nos folders | 🔲 Planejado |
| 8 | 💾 **Downloads flexíveis** | Baixar em diferentes formatos, tudo de uma vez ou enviar ao Drive | 🔲 Planejado |
| 9 | 📲 **Compartilhamento** | Enviar direto para redes sociais sem precisar baixar | 🔲 Planejado |
| 10 | 🗂️ **Biblioteca de folders** | Base de PNGs já criados, com busca | 🔲 Planejado |

> **Legenda:** 🔲 Planejado · 🛠️ Em desenvolvimento · ✅ Concluído

---

## 🧾 Dados do Produto

Campos que o usuário poderá informar para cada oferta. **Nenhum campo é obrigatório para o sistema funcionar**: se algum dado não for inserido, o layout se ajusta automaticamente.

| Campo | Tipo | Exemplo | Uso no folder |
|-------|------|---------|---------------|
| Nome do Produto | Texto | Ração Premium 15kg | Título principal |
| Preço Antes da Promoção | Decimal | R$ 189,90 | Preço riscado ("de") |
| Preço na Promoção | Decimal | R$ 149,90 | Preço em destaque ("por") |
| Preço CNPJ com I.E. | Decimal | R$ 139,90 | Preço diferenciado para empresas |
| Descrição_01 | Texto | Alta digestibilidade | Benefício 1 |
| Descrição_02 | Texto | Sem corantes | Benefício 2 |
| Descrição_03 | Texto | Para cães adultos | Benefício 3 |
| Foto do Produto | Imagem | `racao.png` | Imagem central |

### 🧩 Comportamento Dinâmico

```
Preço Antes vazio      → oculta o preço riscado e centraliza o preço promocional
Preço CNPJ vazio       → remove o bloco de preço para empresas
Descrições vazias      → reorganiza os benefícios existentes, sem espaços em branco
Foto ausente           → usa imagem padrão (placeholder) do modelo
```

### 📄 Folder Individual × Encarte

| Formato | Conteúdo | Indicado para |
|---------|----------|---------------|
| **PNG por produto** | Todos os campos, incluindo benefícios (Descrição_01 a 03) | Stories, posts e WhatsApp |
| **Encarte** | Nome, foto e preços (sem os benefícios) | Visão geral das ofertas da semana |

---

## 🔄 Fluxo da Aplicação

```mermaid
flowchart LR
    A[Usuário] --> B{Entrada}
    B -->|Formulário| C[Produto único]
    B -->|Planilha Excel| D[Lista de produtos]
    C --> E[Escolha do modelo]
    D --> E
    E --> F[Geração dos PNGs<br/>+ selo da empresa]
    F --> G{Trocar estilo?}
    G -->|Sim| E
    G -->|Não| H[Saída]
    H --> I[💾 Download<br/>individual / em lote]
    H --> J[☁️ Google Drive]
    H --> K[📲 Redes sociais]
    F --> L[(🗂️ Biblioteca<br/>pesquisável)]
```

---

## 🛠 Stack Tecnológica

| Tecnologia | Função no Projeto |
|------------|-------------------|
| 🐍 **Python** | Linguagem base do sistema |
| 📦 **Poetry** | Gerenciamento de dependências e ambiente virtual |
| 🌐 **Streamlit** | Interface web (site-app) amigável e intuitiva |
| 📊 **openpyxl** | Leitura das planilhas Excel para ofertas em massa |
| 🖼️ **Pillow** | Composição e geração dos PNGs (textos, preços, fotos, selo) |
| 👁️ **opencv-python** | Leitura e tratamento dos demais arquivos de imagem |

---

## 📁 Estrutura Prevista

> Estrutura inicial planejada, sujeita a alterações durante o desenvolvimento.

```
sistema-folders-promocionais/
├── app.py                  # Ponto de entrada do Streamlit
├── pyproject.toml          # Dependências (Poetry)
├── README.md
├── src/
│   ├── gerador/            # Lógica de criação dos PNGs (Pillow)
│   ├── leitura/            # Leitura de Excel (openpyxl) e imagens (OpenCV)
│   ├── modelos/            # Definição dos estilos/layouts
│   ├── exportacao/         # Downloads, Drive e compartilhamento
│   └── biblioteca/         # Armazenamento e busca de folders gerados
├── assets/
│   ├── modelos/            # Bases visuais dos folders
│   ├── fontes/             # Fontes utilizadas
│   └── placeholders/       # Imagens padrão para campos vazios
└── exemplos/
    └── planilha_modelo.xlsx  # Modelo de planilha para ofertas em massa
```

---

## 🚀 Como Executar

> ⚠️ Disponível assim que os scripts forem publicados.

```bash
# 1. Clonar o repositório
git clone https://github.com/Aram-Bohmann/<nome-do-repositorio>.git
cd <nome-do-repositorio>

# 2. Instalar as dependências com Poetry
poetry install

# 3. Executar a aplicação
poetry run streamlit run app.py
```

---

## 🗺️ Roadmap

- [x] Definição do escopo e requisitos
- [x] Criação do repositório
- [ ] Configuração do ambiente com Poetry
- [ ] Primeiro modelo de folder com Pillow
- [ ] Interface Streamlit com formulário de produto
- [ ] Layout dinâmico para campos vazios
- [ ] Inserção da logo como selo
- [ ] Geração em massa via planilha Excel
- [ ] Geração de encarte minimalista
- [ ] Troca de estilo após geração
- [ ] Download em múltiplos formatos e em lote
- [ ] Integração com Google Drive
- [ ] Compartilhamento em redes sociais
- [ ] Biblioteca de folders com busca

---

## 💡 Resultados Esperados

| Métrica | Processo Manual | Com o Sistema |
|---------|-----------------|---------------|
| Tempo para criar um folder | Vários minutos | Segundos |
| Ofertas em massa | Uma a uma | Lote via planilha |
| Padronização visual | Variável | 100% nos modelos |
| Reaproveitamento | Recriação do zero | Busca na biblioteca |

---


## 📞 Contato

**Desenvolvedor:** Aram Bohmann Leite da Luz

[![GitHub](https://img.shields.io/badge/GITHUB-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Aram-Bohmann)
[![LinkedIn](https://img.shields.io/badge/LINKEDIN-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](#)
[![Email](https://img.shields.io/badge/EMAIL-D14836?style=for-the-badge&logo=gmail&logoColor=white)](#)

---

<p align="center">🚧 <b>Em construção</b> · Acompanhe o repositório para ver as atualizações 🚧</p>
