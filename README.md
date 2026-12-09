# Guía Turística de Ecuador — Agente LangChain con RAG

Agente de IA (LangChain `create_agent`) que responde con RAG sobre PDFs propios, usa una
herramienta externa (clima, Open-Meteo), guarda sesiones en Postgres y maneja usuarios.

## Arquitectura
```
Usuario -> Streamlit (login Supabase Auth)
              | user_id + thread_id
              v
        Agente LangChain (system prompt propio)
          |- tool buscar_documentos -> pgvector (Supabase): pasajes + fuente/página
          |- tool clima_actual      -> API Open-Meteo
          v
        PostgresSaver (checkpoints por thread_id)  +  tabla conversaciones (user_id)
```

## Ejecutar en local
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # completa los valores
# 1) Ejecuta schema.sql en Supabase > SQL Editor
# 2) Pon tus PDFs en docs/ y ejecuta:
python ingest.py
# 3) Lanza la app
streamlit run app.py
```

## Variables de entorno (sin valores)
`OPENAI_API_KEY`, `MODEL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `DATABASE_URL`

## Decisiones de chunking
- `RecursiveCharacterTextSplitter`, `chunk_size=800`, `chunk_overlap=100`.
- 800 caracteres ≈ un párrafo largo: conserva una idea completa sin diluir el embedding.
- Solapamiento de ~12 % para no perder contexto en los bordes.
- Cada chunk guarda `source` y `page` para citar la fuente.

## Seguridad
- Claves solo en variables de entorno; `.env` está en `.gitignore`.
- El contenido recuperado va en etiquetas `<documento>` y el prompt lo trata como dato.
- Herramientas de solo lectura; cada usuario solo lista y abre sus `thread_id`
  (filtro por `user_id` + RLS en Supabase).

## Despliegue (Render)
Web Service -> Build: `pip install -r requirements.txt` ->
Start: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`.
Agrega las variables de entorno en el panel de Render.
