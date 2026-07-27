# modules/content_analyzer/analyzer.py
import os
import sys
import json
from pypdf import PdfReader
import google.generativeai as genai
import config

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
        try:
            config_saida = {"response_mime_type": "application/json"}
            response = self.model.generate_content(prompt, generation_config=config_saida)
            
            resposta_limpa = response.text.strip()
            if resposta_limpa.startswith("```"):
                resposta_limpa = resposta_limpa.split("\n", 1)[1].rsplit("\n", 1)[0].strip()
                if resposta_limpa.startswith("json"):
                    resposta_limpa = resposta_limpa[4:].strip()

            return json.loads(resposta_limpa, strict=False)
            
        except Exception as e:
            print(f"❌ Erro ao processar resposta do Gemini: {e}")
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

        # Define os caminhos de template de forma consistente com a classe
        caminho_raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        caminho_template = os.path.join(caminho_raiz, "templates", f"{template}.txt")
        
        if not os.path.exists(caminho_template):
            raise FileNotFoundError(f"❌ O template '{template}.txt' não foi encontrado em: {caminho_template}")
            
        with open(caminho_template, "r", encoding="utf-8") as f:
            prompt_base = f.read()

        # Injeta o conteúdo extraído do PDF do Giro diretamente no template
        prompt_final = prompt_base.replace("{ARQUIVO_PRINCIPAL}", texto_giro)

        # Envia para processamento usando o motor de envio único que organizamos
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