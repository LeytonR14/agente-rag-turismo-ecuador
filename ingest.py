"""Ingesta: PDFs en docs/ -> chunks -> embeddings -> pgvector (Supabase).
Uso: python ingest.py
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

CHUNK_SIZE = 800      # ~1 párrafo largo: conserva una idea completa
CHUNK_OVERLAP = 100   # ~12 %: evita cortar frases en el borde del fragmento
COLECCION = "base_conocimiento"


def main() -> None:
    paginas = []
    for pdf in sorted(Path("docs").glob("*.pdf")):
        for p in PyPDFLoader(str(pdf)).load():
            p.metadata = {"source": pdf.name, "page": p.metadata.get("page", 0) + 1}
            paginas.append(p)
    if not paginas:
        raise SystemExit("Coloca al menos un PDF en la carpeta docs/")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(paginas)
    print(f"{len(paginas)} páginas -> {len(chunks)} chunks")

    url = os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1)
    PGVector.from_documents(
        chunks,
        OpenAIEmbeddings(model="text-embedding-3-small"),
        collection_name=COLECCION,
        connection=url,
        use_jsonb=True,
        pre_delete_collection=True,  # re-ejecutar no duplica
    )
    print("Listo: embeddings guardados en pgvector.")


if __name__ == "__main__":
    main()
