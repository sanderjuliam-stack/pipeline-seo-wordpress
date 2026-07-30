import gc
import os
import shutil
import chromadb
from chromadb.config import Settings
from pypdf import PdfReader


class RAGBookManager:

    def __init__(self, db_folder_name="chroma_db", repo_folder_name="repo_livros"):
        self.base_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..")
        )
        self.db_path = os.path.join(self.base_dir, db_folder_name)
        self.repo_livros_path = os.path.join(self.base_dir, repo_folder_name)
        self.client = None
        self.collection = None

        self._conectar_banco()

    def _conectar_banco(self):
        try:
            self.client = chromadb.PersistentClient(
                path=self.db_path,
                settings=Settings(
                    anonymized_telemetry=False, allow_reset=True
                ),
            )
            self.collection = self.client.get_or_create_collection(
                name="dicas_portugues"
            )
        except Exception as e:
            print(
                f"⚠️ [RAG] Erro ao carregar índice HNSW ({e}). Executando recuperação do banco..."
            )
            self._reset_forcado()

    def _reset_forcado(self):
        """Libera referências de memória no Windows e apaga a pasta corrompida."""
        # 1. Solta o objeto no Python e força Garbage Collection para liberar o lock de arquivo no Windows
        self.collection = None
        self.client = None
        gc.collect()

        # 2. Deleta o diretório corrompido do disco
        if os.path.exists(self.db_path):
            shutil.rmtree(self.db_path, ignore_errors=True)

        # 3. Recria a instância limpa
        self.client = chromadb.PersistentClient(
            path=self.db_path,
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )
        self.collection = self.client.get_or_create_collection(
            name="dicas_portugues"
        )
        print("✅ [RAG] Banco vetorial restaurado do zero com sucesso!")

    def fechar(self):
        """Fecha as conexões ativas com o banco para não corromper os arquivos no Windows ao encerrar."""
        if hasattr(self, "client") and self.client:
            try:
                # O método stop/reset assegura o flush nos arquivos HNSW
                self.client._system.stop()
            except Exception:
                pass
        self.collection = None
        self.client = None
        gc.collect()

    def indexar_livros_se_necessario(
        self, chunk_size: int = 800, overlap: int = 100
    ):
        if not os.path.exists(self.repo_livros_path):
            raise FileNotFoundError(
                f"Pasta {self.repo_livros_path} não encontrada."
            )

        arquivos_pdf = [
            f
            for f in os.listdir(self.repo_livros_path)
            if f.lower().endswith(".pdf")
        ]
        if not arquivos_pdf:
            print("⚠️ Nenhum PDF encontrado em repo_livros para indexar.")
            return

        try:
            if self.collection.count() > 0:
                print(
                    f"📚 [RAG] Base vetorial carregada com {self.collection.count()} trechos."
                )
                return
        except Exception:
            # Se falhar ao contar documentos devido a corrupção oculta, reseta
            self._reset_forcado()

        print("🔍 [RAG] Indexando livros em PDF...")

        documents = []
        metadatas = []
        ids = []
        doc_id = 0

        for pdf in arquivos_pdf:
            caminho_pdf = os.path.join(self.repo_livros_path, pdf)
            reader = PdfReader(caminho_pdf)
            texto_completo = ""

            for page in reader.pages:
                t = page.extract_text()
                if t:
                    texto_completo += t + "\n"

            for i in range(0, len(texto_completo), chunk_size - overlap):
                chunk = texto_completo[i : i + chunk_size].strip()
                if len(chunk) > 50:
                    doc_id += 1
                    documents.append(chunk)
                    metadatas.append({"fonte": pdf})
                    ids.append(f"doc_{doc_id}")

        if documents:
            self.collection.add(
                documents=documents, metadatas=metadatas, ids=ids
            )
            print(
                f"✅ [RAG] Sucesso! {len(documents)} trechos indexados no ChromaDB."
            )

    def buscar_contexto_relevante(
        self, trecho_foco: str, top_k: int = 4
    ) -> str:
        print(
            f"🔎 [RAG] Buscando os {top_k} trechos teóricos mais relevantes..."
        )

        try:
            results = self.collection.query(
                query_texts=[trecho_foco], n_results=top_k
            )
        except Exception as e:
            print(
                f"⚠️ [RAG] Erro na leitura do índice durante a busca ({e}). Recriando base..."
            )
            self._reset_forcado()
            self.indexar_livros_se_necessario()
            results = self.collection.query(
                query_texts=[trecho_foco], n_results=top_k
            )

        contexto_encontrado = ""
        if results and "documents" in results and results["documents"]:
            for idx, doc in enumerate(results["documents"][0]):
                fonte = results["metadatas"][0][idx]["fonte"]
                contexto_encontrado += f"\n--- TRECHO DE REFERÊNCIA {idx+1} (Livro: {fonte}) ---\n{doc}\n"

        return contexto_encontrado