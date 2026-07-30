# main.py
import os
import sys

# Garante o mapeamento de caminhos
caminho_deste_arquivo = os.path.abspath(__file__)
if os.path.dirname(caminho_deste_arquivo) not in sys.path:
    sys.path.insert(0, os.path.dirname(caminho_deste_arquivo))

from modules.content_analyzer.analyzer import ContentAnalyzer
from modules.wordpress_publisher.publisher import WordPressPublisher

# Função menu para escolha de templates
def exibir_menu_templates() -> str:
    print("\n" + "="*50)
    print("🤖 CONFIGURAÇÃO DO PIPELINE DE ARTIGOS")
    print("="*50)
    print("Qual tipo de artigo você gostaria de gerar? Digite o número correspondente:")
    print("1 - Leitura edital")
    print("2 - Edital -> prova objetiva")
    print("3 - Edital -> prova discursiva")
    print("4 - Giro de Atualidades")
    print("5 - Dicas de Português")
    print("="*50)
    
    # Dicionário que mapeia o número digitado para o nome real do arquivo .txt
    mapeamento = {
        "1": "leitura_edital",
        "2": "edital_objetiva",
        "3": "edital_discursiva",
        "4": "giro_atualidades",
        "5": "dicas_portugues"
    }
    
    while True:
        opcao = input("👉 Escolha uma opção (1, 2, 3, 4 ou 5): ").strip()
        if opcao in mapeamento:
            return mapeamento[opcao]
        print("❌ Opção inválida! Por favor, digite apenas o número correspondente.")

# Função iniciar pipeline
def rodar_pipeline_automacao(template_escolhido):
    print("\n🧠 [Módulo Analyzer] Processando conteúdo direto do Analyzer...")

    # 1. Instancia os módulos independentes
    analyzer = ContentAnalyzer(usar_mock=False)
    publisher = WordPressPublisher()

    try:
        # 2. Executa o processamento correto dependendo do template
        try:
            if template_escolhido == "giro_atualidades":
                nome_pdf_giro = input("👉 Digite o nome do PDF do Giro em 'repo_giros' (ex: mercado_carbono.pdf): ").strip()
                print(f"\n⚡ Inicializando análise do Giro com o template: [{template_escolhido}]...")
                
                # Executa apenas a análise do Giro
                resultado = analyzer.analisar_atualidades(
                    arquivo_giro=nome_pdf_giro,
                    template=template_escolhido
                )
            elif template_escolhido == "dicas_portugues":
                print("\n📌 CAPTURA DO TRECHO DO LIVRO")
                print("👉 Cole o trecho do livro abaixo (digite FIM em uma nova linha para encerrar):")
                trecho_livro = analyzer.ler_texto_multilinha()
                
                print(f"\n⚡ Inicializando análise de Dicas de Português [{template_escolhido}]...")
                resultado = analyzer.analisar_dicas_portugues(
                    trecho_livro=trecho_livro,
                    template=template_escolhido
                )
            else:
                # Executa a análise padrão de Editais
                arquivo_alvo = input("👉 Defina o arquivo PDF do Edital alvo (ex: edital.pdf): ").strip()
                print(f"\n⚡ Inicializando análise do Edital com o template: [{template_escolhido}]...")

                resultado = analyzer.analisar_e_estruturar(
                    arquivo_principal=arquivo_alvo,
                    template=template_escolhido
                ) 
            
            print("\n🎉 Conteúdo estruturado com sucesso pelo Gemini!")
            print(f"📌 Título Otimizado Gerado: '{resultado['title']}'")
            print(f"🏷️ Tags recomendadas: {resultado.get('tags')}")

        except Exception as e:
            print(f"❌ Erro ao processar dados com o Gemini: {e}")
            return

        # 3. Transmite o payload final estruturado diretamente para o WordPress
        print("\n📤 [Módulo Publisher] Enviando mídia e artigo estruturado para o WordPress...")
        try:
            link_post = publisher.publicar_artigo(
                titulo=resultado["title"],
                texto_gemini=resultado["content_html"],
                keyword=resultado["keyword"],
                metadesc=resultado["meta_description"]
            )

            print("\n" + "="*60)
            print("🎉 PIPELINE EXECUTADO COM SUCESSO NO MONÓLITO MODULAR!")
            print(f"🔗 Acesse seu rascunho osbtimizado aqui: {link_post}")
            print("="*60)
        except Exception as e:
            print(f"❌ Erro na integração/publicação com o WordPress: {e}")
            
    finally:
        # ISSO AQUI SALVA O BANCO: Garante que o Chroma feche os arquivos no Windows ao encerrar o pipeline!
        if hasattr(analyzer, 'rag_manager') and analyzer.rag_manager:
            analyzer.rag_manager.fechar()
            print("🔒 Conexão com o banco vetorial fechada em segurança.")

# Chamada para execução
if __name__ == "__main__":
    print("=== 🚀 SISTEMA AUTOMATIZADO WORDPRESSER (MODO DIRETO) ===")
    print("🚀 Inicializando Monólito Modular de Automação...")
    template_escolhido = exibir_menu_templates()
    
    rodar_pipeline_automacao(template_escolhido)