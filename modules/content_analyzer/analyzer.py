# modules/content_analyzer/analyzer.py
import os
import sys
import json
import re
from pypdf import PdfReader
import google.generativeai as genai
import config
from json_repair import repair_json
from modules.content_analyzer.rag_manager import RAGBookManager

# Garante o mapeamento de caminhos a partir da raiz do projeto para evitar falhas de importacao
caminho_deste_arquivo = os.path.abspath(__file__)
pasta_raiz_do_projeto = os.path.dirname(os.path.dirname(os.path.dirname(caminho_deste_arquivo)))
if pasta_raiz_do_projeto not in sys.path:
    sys.path.insert(0, pasta_raiz_do_projeto)

class ContentAnalyzer:
    def __init__(self, usar_mock: bool = True):
        """
        usar_mock=True  -> Roda localmente sem gastar API (Perfeito para testar HTML/WordPress).
        usar_mock=False -> Ativa a conexao real com a API do Gemini na internet.

        """
        self.usar_mock = usar_mock
        self.rag_manager = RAGBookManager()
        if not self.usar_mock:
            print("🧠 [ANALYZER] Inicializando a API Real do Gemini...")
            try:
                genai.configure(api_key=config.GEMINI_API_KEY)
                self.model = genai.GenerativeModel('gemini-2.5-flash')
            except Exception as e:
                print(f"❌ Falha ao conectar na API do Gemini: {e}")
                self.model = None
        else:
            print("🤖 [MODO AVIAO] Mock ativo. Retornos locais configurados de forma estatica.")

    def ler_texto_multilinha(self):
        linhas = []
        while True:
            linha = input()
            if linha.strip().upper() == "FIM":
                break
            linhas.append(linha)
        return "\n".join(linhas)

    def _extrair_texto_pdf(self, caminho_pdf: str) -> str:
        """Le um arquivo PDF local e extrai todo o texto contido nele."""
        print(f"📄 [PYPDF] Extraindo texto de: {os.path.basename(caminho_pdf)}...")
        try:
            reader = PdfReader(caminho_pdf)
            texto_completo = ""
            for pagina in reader.pages:
                texto_pagina = pagina.extract_text()
                if texto_pagina:
                    texto_completo += texto_pagina + "\n"
            return texto_completo
        except Exception as e:
            print(f"❌ Erro ao ler o arquivo PDF: {e}")
            return ""
        
    def _enviar_para_gemini(self, prompt: str) -> dict:
        """
        Método interno centralizado para enviar o prompt ao Gemini, 
        tratar a resposta e decodificar o JSON com segurança.
        """
        config_saida = {"response_mime_type": "application/json"}

        try:
            response = self.model.generate_content(
                prompt, generation_config=config_saida
            )
            resposta_limpa = response.text.strip()

            # Remove delimitadores de markdown (```json ... ``` ou ``` ... ```) de forma segura
            resposta_limpa = re.sub(
                r"^```(?:json)?\s*", "", resposta_limpa, flags=re.IGNORECASE
            )
            resposta_limpa = re.sub(r"\s*```$", "", resposta_limpa)

            # 1. Tenta fazer o parse nativo direto (mais rápido e limpo)
            try:
                return json.loads(resposta_limpa)
            except json.JSONDecodeError:
                # 2. Se falhar, usa o repair_json como fallback para corrigir aspas/vírgulas
                string_reparada = repair_json(resposta_limpa)
                return json.loads(string_reparada)

        except Exception as e:
            print(
                f"❌ Falha crítica no processamento da resposta do Gemini. Erro: {e}"
            )
            raise e

    def analisar_e_estruturar(self, arquivo_principal: str, diretorio: str = None, template: str = "leitura_edital") -> dict:
        """
        Analisa o arquivo principal (PDF de Edital) para extrair as informações reais 
        e solicita o conteúdo programático do terminal se o template exigir.
        """
        if diretorio is None:
            BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            diretorio = os.path.join(BASE_DIR, "repo_text")

        caminho_completo_principal = os.path.join(diretorio, arquivo_principal)

        # ----------------------------------------------------------------------
        # CAMADA 1: INTERRUPTOR DO MOCK (Ambiente de Testes Isolado)
        # ----------------------------------------------------------------------
        if self.usar_mock:
            print(f"\n⚡ [MOCK ACTIVE] Simulando template de Edital: {template}")
            return {
                "title": f"Análise Focada ({template}): {arquivo_principal.replace('.pdf', '')}",
                "keyword": f"Estudo focado {template}",
                "meta_description": "Mock de descrição de SEO para o template selecionado.",
                "tags": "concurso, simulado, estudo",
                "content_html": "<p>Conteúdo simulado localmente para o ambiente de testes.</p>"
            }

        # ----------------------------------------------------------------------
        # CAMADA 2: MOTOR DE PRODUÇÃO REAL (EDITAL / PDF)
        # ----------------------------------------------------------------------
        print(f"\n📖 [ANALYZER] Lendo dados do edital principal: {arquivo_principal}")
        
        if not os.path.exists(caminho_completo_principal):
            raise FileNotFoundError(f"O arquivo principal '{arquivo_principal}' não existe em {diretorio}.")
            
        texto_principal = self._extrair_texto_pdf(caminho_completo_principal)

        # Captura o conteúdo programático do terminal (apenas se o template exigir)
        texto_edital = ""
        if template in ["leitura_edital", "edital_objetiva", "edital_discursiva"]:
            print("=" * 60)
            print("📌 CAPTURA DE CONTEÚDO DO EDITAL")
            print("=" * 60)
            print("👉 Cole o conteúdo de Português/Disciplinas do Edital abaixo (digite FIM para encerrar):\n")
            texto_edital = self.ler_texto_multilinha()

        # Carrega o template de prompt externo
        caminho_raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        caminho_template = os.path.join(caminho_raiz, "templates", f"{template}.txt")
        
        if not os.path.exists(caminho_template):
            raise FileNotFoundError(f"❌ O template '{template}.txt' não foi encontrado em: {caminho_template}")
            
        with open(caminho_template, "r", encoding="utf-8") as f:
            prompt_base = f.read()

        # Monta o prompt específico de editais
        prompt_final = (
            f"--- INFORMACOES REAIS DO ARTIGO (Arquivo PDF) ---\n{texto_principal}\n\n"
            f"--- CONTEÚDO PROGRAMÁTICO ---\n{texto_edital}\n\n"
            f"{prompt_base}"
        )

        # Envia para processamento usando o motor unificado
        return self._enviar_para_gemini(prompt_final)
    
    def analisar_atualidades(self, arquivo_giro: str, diretorio: str = None, template: str = "giro_atualidades") -> dict:
        """
        Método dedicado para processar Giros de Atualidades diretamente de arquivos PDF.
        Extrai o texto do PDF de forma nativa e injeta no prompt de atualidades.
        """
        if diretorio is None:
            BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            diretorio = os.path.join(BASE_DIR, "repo_giros")

        caminho_completo_giro = os.path.join(diretorio, arquivo_giro)

        # ----------------------------------------------------------------------
        # CAMADA 1: INTERRUPTOR DO MOCK (Ambiente de Testes Isolado)
        # ----------------------------------------------------------------------
        if self.usar_mock:
            print(f"\n⚡ [MOCK ACTIVE] Simulando template de Atualidades: {template}")
            return {
                "title": f"Mock Giro: O Futuro das Atualidades ({template})",
                "keyword": "mock atualidades redação",
                "meta_description": "Mock de descrição de SEO para o Giro de Atualidades.",
                "tags": "atualidades, redacao, debate",
                "content_html": "<p>Conteúdo simulado de atualidades localmente para o ambiente de testes.</p>"
            }

        # ----------------------------------------------------------------------
        # CAMADA 2: MOTOR DE PRODUÇÃO REAL (ATUALIDADES / PDF)
        # ----------------------------------------------------------------------
        print(f"\n📰 [ANALYZER] Lendo dados do Giro de Atualidades (PDF): {arquivo_giro}")
        
        if not os.path.exists(caminho_completo_giro):
            raise FileNotFoundError(f"❌ O arquivo de Giro '{arquivo_giro}' não existe em: {diretorio}")
            
        # Extrai de forma limpa o conteúdo textual do PDF
        texto_giro = self._extrair_texto_pdf(caminho_completo_giro)

        # Define os caminhos de template
        caminho_raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        caminho_template = os.path.join(caminho_raiz, "templates", f"{template}.txt")
        
        if not os.path.exists(caminho_template):
            raise FileNotFoundError(f"❌ O template '{template}.txt' não foi encontrado em: {caminho_template}")
            
        with open(caminho_template, "r", encoding="utf-8") as f:
            prompt_base = f.read()

        # Injeta o conteúdo extraído do PDF do Giro diretamente no template
        prompt_final = prompt_base.replace("{ARQUIVO_PRINCIPAL}", texto_giro)

        return self._enviar_para_gemini(prompt_final)

    def analisar_dicas_portugues(self, trecho_livro: str, template: str = "dicas_portugues") -> dict:
        """
        Processa artigos de Dicas de Português usando a pasta 'repo_livros' como fonte teórica 
        e o 'trecho_livro' como tema central.
        """
        # ----------------------------------------------------------------------
        # CAMADA 1: MOCK
        # ----------------------------------------------------------------------
        if self.usar_mock:
            print(f"\n⚡ [MOCK ACTIVE] Simulando Dicas de Português: {template}")
            return {
                "title": "Mock: 5 Dicas de Português para Redação e Concursos",
                "keyword": "dicas de portugues",
                "meta_description": "Mock de descrição de SEO para artigo de Dicas de Português.",
                "tags": "portugues, gramatica, flavia rita",
                "content_html": "<p>Conteúdo simulado de dicas de português para o ambiente de testes.</p>"
            }

        # ----------------------------------------------------------------------
        # CAMADA 2: PRODUÇÃO REAL
        # ----------------------------------------------------------------------
        # 1. Garante que os PDFs em repo_livros estejam indexados no banco vetorial usando a instância GLOBAL
        self.rag_manager.indexar_livros_se_necessario()

        # 2. Busca RAG: Traz apenas os 4 parágrafos mais parecidos com o trecho colado
        texto_livros_filtrado = self.rag_manager.buscar_contexto_relevante(
            trecho_foco=trecho_livro, 
            top_k=4
        )
        
        # 3. Localiza a pasta de templates na raiz do projeto
        caminho_atual = os.path.abspath(__file__)
        while os.path.basename(caminho_atual) != "wordpresser-seo-pipeline":
            caminho_atual = os.path.dirname(caminho_atual)
        
        caminho_template = os.path.join(caminho_atual, "templates", f"{template}.txt")
        
        if not os.path.exists(caminho_template):
            raise FileNotFoundError(f"❌ O template '{template}.txt' não foi encontrado em: {caminho_template}")
            
        with open(caminho_template, "r", encoding="utf-8") as f:
            prompt_base = f.read()

        # 4. Injeta APENAS o contexto enxuto recuperado via RAG e o trecho foco
        prompt_final = prompt_base.replace("{TEXTO_LIVROS}", texto_livros_filtrado)
        prompt_final = prompt_final.replace("{TRECHO_FOCO}", trecho_livro)

        print("🚀 [ANALYZER] Enviando prompt enxuto (via RAG) para o Gemini...")
        return self._enviar_para_gemini(prompt_final)
# ==============================================================================
# 🧪 Bloco de Execucao de Teste Isolado
# ==============================================================================
if __name__ == "__main__":
    print("\n🧪 [TESTE ISOLADO] Inicializando o teste do analisador...")
    
    # IMPORTANTE: Altere para usar_mock=False quando quiser fazer testes reais na API do Gemini!
    analisador = ContentAnalyzer(usar_mock=False)
    
    # Defina aqui o arquivo PDF principal da sua pasta que quer processar individualmente
    arquivo_alvo = input("defina o arquivo alvo: ")
    
    try:
        resultado_teste = analisador.analisar_e_estruturar(
            arquivo_principal=arquivo_alvo,
            diretorio=None  # Utilizara o caminho padrao configurado no metodo
        )
        
        print("\n" + "="*60)
        print("🎉 LEITURA E PARSING CONCLUIDOS COM SUCESSO:")
        print(f"📌 TITULO CRIADO: {resultado_teste.get('title')}")
        print(f"🔑 PALAVRA-CHAVE: {resultado_teste.get('keyword')}")
        print("-"*60)
        print("📝 CORPO HTML EXTRAIDO:")
        print(resultado_teste.get('content_html'))
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Ocorreu um erro durante o teste isolado: {e}")