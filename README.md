WordPresser: Multi-Model AI Content & SEO Automation Pipeline
O WordPresser é uma pipeline inteligente de automação de conteúdo e SEO em Python, desenvolvida com uma arquitetura de múltiplos modelos especializados de IA. O sistema transforma materiais factuais brutos (como arquivos PDF de editais, apostilas e manuais) em artigos de blog altamente otimizados para SEO e conversão, publicando-os automaticamente no WordPress via REST API.

Diferente de geradores de texto genéricos, o sistema emprega uma esteira de modelos direcionados para cada pilar do conteúdo e utiliza um sistema de RAG (Retrieval-Augmented Generation) alimentado por um banco de dados vetorial local (ChromaDB), garantindo rigor gramatical normativo baseado em literatura real e eliminando alucinações.

Arquitetura Multi-Modelo e RAG
A inteligência da pipeline é dividida em três pilares especializados de IA que trabalham de forma coordenada:

Plaintext
[ Documento PDF / Matéria ]
         │
         ├───> [ Modelo 1: Especialista em Questões ] (Extração e Didática de Exercícios)
         ├───> [ Modelo 2: Especialista em Atualidades ] (Contextualização e Fatos Recentes)
         └───> [ Modelo 3: Especialista em Gramática ]
                      ▲
                      │ (Consulta Semântica)
               [ ChromaDB (RAG) ] ──> Base Vetorial de Gramática Real (Literatura Normativa)
         │
         ▼
 (ContentAnalyzer / Consolidador de Payload)
         │
         ▼
 (MediaInjector: Injeção de CTAs, Vídeos e Links)
         │
         ▼
 (WordPressPublisher: Envio de Capas + Post via REST API)
Os Três Modelos de IA
Modelo de Questões: Especializado na leitura, estruturação e resolução comentada de questões de exames/provas. Foca na explicabilidade passo a passo do gabarito e fixação de conteúdo.

Modelo de Atualidades: Focado em contextualizar os temas abordados com fatos recentes, cenários socioeconômicos e dados históricos atualizados.

Modelo de Gramática (via RAG + ChromaDB): Responsável pelo refinamento linguístico, correção sintática e estilo do texto. Para evitar alucinações de regras gramaticais, este modelo consulta dinamicamente um banco vetorial no ChromaDB contendo uma base de dados de gramática normativa real. O texto gerado é fundamentado e validado em referências reais.

Módulos do Sistema
ContentAnalyzer: Orquestra as chamadas para as APIs generativas (Google Gemini) e aplica as regras do RAG antes de consolidar os dados em um payload JSON limpo e validado.

MediaInjector: Fatiador dinâmico de HTML que posiciona estrategicamente elementos comerciais (botão de download, chamadas para cursos, vídeos explicativos, banners e links internos de SEO) ao longo dos parágrafos.

WordPressPublisher: Gerencia a comunicação com a API REST do WordPress, cuidando do upload da imagem de destaque (Capa), tratamento de formatos (WEBP/PNG/JPG) e criação do rascunho com metadados de SEO do Yoast.

Diferenciais Técnicos
RAG com ChromaDB: A base vetorial armazena trechos e regras da literatura gramatical real, permitindo resgatar o contexto exato (embeddings) para orientar o modelo de linguagem na revisão do texto.

Pipeline Multi-Modelo Especializada: Em vez de depender de um único prompt genérico, a divisão em modelos específicos para questões, atualidades e gramática garante profundidade técnica em cada seção do post.

Headless & CLI Ready: Construído como uma ferramenta de linha de comando modular, ideal para automações em servidores, rotinas agendadas (Cron) ou esteiras de CI/CD.

Garantia de JSON Semântico: Força o motor generativo a retornar dados estritamente estruturados (Response MIME Type: JSON), eliminando erros de parsing.

Tecnologias Utilizadas
Linguagem Principal: Python 3.10+

Processamento de Linguagem Natural: Google Gemini API (google-generativeai)

Banco de Dados Vetorial / RAG: chromadb

Leitura de Documentos: pypdf (PdfReader)

Comunicação HTTP: requests com autenticação por chave de aplicativo WordPress

Manipulação de Mídias: mimetypes para gestão de uploads dinâmicos

Como Executar o Projeto
1. Configuração do Ambiente
Clone o repositório e instale as dependências:

Bash
git clone https://github.com/victor00romano-lgtm/wordpresser-seo-pipeline.git
cd wordpresser-seo-pipeline
pip install -r requirements.txt
2. Variáveis de Configuração
Crie um arquivo config.py na raiz do projeto contendo suas credenciais e caminhos locais:

Python
# config.py
GEMINI_API_KEY = "SUA_API_KEY_DO_GEMINI"
WP_URL = "https://seu-blog.com"
WP_USER = "seu_usuario"
WP_APP_PASSWORD = "sua_senha_de_aplicativo_wordpress"
PASTA_REPOSITORIO_THUMBS = "repo_thumbs"
CHROMA_DB_DIR = "chroma_db"
3. Executando a Pipeline
Inicie a execução da esteira pelo terminal:

Bash
python main.py
Licença
Este projeto está licenciado sob a Licença MIT - veja o arquivo LICENSE para mais detalhes.


4. Executando a Automação

Execute o script principal e preencha as informações solicitadas no terminal para iniciar o fluxo:

python main.py


Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo LICENSE para detalhes.
