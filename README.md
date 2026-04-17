# llm-job-analyzer
 
Scraper multi-fuente de ofertas de trabajo en México con análisis automático via LLM local (Ollama). Busca posiciones de **DevOps y AWS**, evalúa cada oferta contra tu perfil técnico y genera un reporte HTML rankeado.
 
---
 
## ¿Qué hace?
 
```
Computrabajo ──┐
Indeed        ─┼──► merge + dedup ──► Ollama (mistral:latest) ──► report.html
LinkedIn      ──┘
```
 
1. **Scraping** — extrae título, empresa, salario y URL de tres fuentes
2. **Merge** — combina y deduplica ofertas cross-fuente
3. **Análisis LLM** — por cada oferta evalúa:
   - ¿Salario justo para el mercado mexicano?
   - ¿Red flags? (lenguaje vago, requisitos abusivos, empresa poco clara)
   - ¿Match con tu stack? (porcentaje + brechas)
   - Veredicto: `aplicar` / `considerar` / `descartar`
4. **Reporte HTML** — top 10 ofertas rankeadas, dark mode, barras de match y badges
---
 
## Stack
 
| Componente | Tecnología |
|---|---|
| Scraping | Python + Playwright |
| Anti-bot | Stealth JS, human delays, fingerprint patching |
| LLM | Ollama (local) vía `langchain-ollama` |
| Modelo | `mistral:latest` |
| Orquestación | Docker + Docker Compose |
| Output | JSON + HTML |
 
---
 
## Requisitos
 
- [Docker](https://docs.docker.com/get-docker/) + [Docker Compose](https://docs.docker.com/compose/)
- O bien: Python 3.12+ y [Ollama](https://ollama.com) instalados localmente
---
 
## Inicio rápido
 
### Con Docker (recomendado)
 
```bash
git clone https://github.com/agmtzg/llm-job-analyzer.git
cd llm-job-analyzer
 
cp .env.example .env
 
docker compose up --build
```
 
El reporte queda en `./output/report.html` al terminar.
 
### Sin Docker
 
```bash
git clone https://github.com/agmtzg/llm-job-analyzer.git
cd llm-job-analyzer
 
python3 -m venv ~/.venv && source ~/.venv/bin/activate
pip install -r requirements.txt
playwright install chromium
 
ollama serve &
ollama pull mistral
 
python main.py
```
 
---
 
## Configuración
 
Copia `.env.example` a `.env`:
 
```env
OLLAMA_MODEL=mistral:latest
HEADLESS=true           # false para ver el browser durante el scraping
```
 
### Cambiar modelo
 
Cualquier modelo de Ollama funciona. Recomendados según RAM disponible:
 
| RAM disponible | Modelo sugerido |
|---|---|
| 4 GB | `llama3.2:3b` |
| 8 GB | `mistral:latest` (default) |
| 16 GB+ | `llama3.1:8b`, `mixtral` |
 
```bash
OLLAMA_MODEL=llama3.1:8b docker compose up
```
 
---
 
## Estructura del proyecto
 
```
llm-job-analyzer/
├── main.py                   # Orquestador — corre el pipeline completo
├── config.py                 # Variables de entorno y constantes
├── scraper_computrabajo.py   # Scraper Computrabajo con retry logic
├── scraper_indeed.py         # Scraper Indeed con stealth
├── scraper_linkedin.py       # Scraper LinkedIn público con stealth
├── merger.py                 # Merge + deduplicación cross-fuente
├── analyzer.py               # Prompt de análisis LLM
├── pipeline.py               # Loop: ofertas → LLM → JSON enriquecido
├── report.py                 # Generador de reporte HTML
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── output/                   # Generado al correr (gitignoreado)
    ├── jobs.json             # Computrabajo raw
    ├── jobs_indeed.json      # Indeed raw
    ├── jobs_linkedin.json    # LinkedIn raw
    ├── jobs_merged.json      # Merged + deduplicado
    ├── jobs_analyzed.json    # Con análisis LLM
    └── report.html           # Reporte final
```
 
---
 
## Output de ejemplo
 
```json
{
  "titulo": "DevOps Engineer Sr",
  "empresa": "Fintech México",
  "salario": "$30,000 - $40,000 MXN",
  "fuente": "computrabajo",
  "analisis": {
    "salario_justo": {
      "veredicto": "justo",
      "rango_mercado_mxn": "$28,000 - $45,000",
      "comentario": "Dentro del rango para DevOps Sr en México remoto"
    },
    "red_flags": {
      "tiene_flags": true,
      "lista": ["Guardias sin compensación mencionada"],
      "comentario": "Revisar condiciones de on-call antes de aplicar"
    },
    "match": {
      "porcentaje": 90,
      "tecnologias_match": ["AWS", "Docker", "Kubernetes", "Terraform"],
      "brechas": ["Jenkins"],
      "veredicto": "aplicar",
      "comentario": "Match muy alto, Jenkins reemplazable con GitHub Actions"
    }
  }
}
```
 
---
 
## Notas sobre LinkedIn
 
LinkedIn tiene anti-bot agresivo. El scraper usa el endpoint público (sin login):
 
- Máximo ~25 resultados por búsqueda
- Sin salario visible
- Puede redirigir a login wall dependiendo de la IP
Las fuentes más confiables son **Computrabajo** e **Indeed**.
 
---
 
## Personalización
 
Para adaptar el analizador a tu perfil, edita `MY_STACK` en `analyzer.py`:
 
```python
MY_STACK = """
- Tu rol y años de experiencia
- Tus tecnologías
- Tu ubicación y preferencia (remoto/híbrido/presencial)
"""
```
 
Para cambiar las búsquedas, edita `SEARCHES` en `config.py`:
 
```python
SEARCHES = ["DevOps", "AWS"]  # agrega o cambia keywords aquí
```
 
---
 
## Licencia
 
MIT
