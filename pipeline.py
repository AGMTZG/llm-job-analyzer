# pipeline.py
import json
import asyncio
from langchain_ollama import OllamaLLM
from analyzer import analyze_job, model

PROMPT_JSON_TEMPLATE = """
Eres un consultor de carrera especializado en tecnología en México. Analiza esta oferta y responde ÚNICAMENTE con un objeto JSON válido, sin explicaciones, sin markdown, sin texto adicional.

## Mi perfil
- DevOps / SRE, 4 años de experiencia
- Docker, Kubernetes (CKAD), Terraform, GitHub Actions
- AWS: EC2, S3, RDS, DynamoDB, Lambda, API Gateway, Route53, VPC, IAM
- PHP, Python intermedio, Redis
- Estudiando AWS SAA-C03
- México, prefiero remoto

## Oferta
{oferta}

## Responde SOLO con este JSON (sin backticks, sin markdown):
{{
  "salario_justo": {{
    "veredicto": "justo | bajo | alto | sin_dato",
    "rango_mercado_mxn": "ej: $30,000 - $45,000",
    "comentario": "explicación breve"
  }},
  "red_flags": {{
    "tiene_flags": true,
    "lista": ["flag 1", "flag 2"],
    "comentario": "explicación breve"
  }},
  "match": {{
    "porcentaje": 85,
    "tecnologias_match": ["Docker", "AWS"],
    "brechas": ["Jenkins"],
    "veredicto": "aplicar | considerar | descartar",
    "comentario": "explicación breve"
  }}
}}
"""

def format_oferta(job: dict) -> str:
    return f"""
Título: {job.get('titulo', 'N/A')}
Empresa: {job.get('empresa', 'N/A')}
Salario: {job.get('salario', 'N/A')}
URL: {job.get('url', 'N/A')}
Descripción: {job.get('descripcion', 'No disponible')}
""".strip()

def parse_response(raw: str) -> dict:
    """Extrae el JSON de la respuesta aunque el modelo agregue texto extra."""
    try:
        # Intento directo
        return json.loads(raw)
    except json.JSONDecodeError:
        # Buscar el primer { ... } en la respuesta
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(raw[start:end])
            except json.JSONDecodeError:
                pass
        # Si falla todo, devolver estructura vacía con el raw para debug
        return {
            "parse_error": True,
            "raw": raw,
            "salario_justo": {},
            "red_flags": {},
            "match": {}
        }

def analyze_job_json(job: dict) -> dict:
    oferta_text = format_oferta(job)
    prompt = PROMPT_JSON_TEMPLATE.format(oferta=oferta_text)
    raw = model.invoke(prompt)
    return parse_response(raw)

def run_pipeline(input_file: str = "jobs.json", output_file: str = "jobs_analyzed.json"):
    # Cargar ofertas
    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    enriched = {}
    total = sum(len(jobs) for jobs in data.values())
    processed = 0

    for keyword, jobs in data.items():
        enriched[keyword] = []
        print(f"\n Procesando '{keyword}' — {len(jobs)} ofertas")

        for job in jobs:
            processed += 1
            titulo = job.get("titulo") or "Sin título"
            print(f"  [{processed}/{total}] Analizando: {titulo[:60]}...")

            analysis = analyze_job_json(job)

            enriched_job = {
                **job,
                "analisis": analysis
            }
            enriched[keyword].append(enriched_job)

            # Guardar progreso incremental por si el proceso se interrumpe
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(enriched, f, ensure_ascii=False, indent=2)

    print(f"\n Pipeline completo. {processed} ofertas analizadas.")
    print(f" Guardado en: {output_file}")
    return enriched

def print_summary(output_file: str = "jobs_analyzed.json"):
    """Imprime un resumen rápido de los resultados."""
    with open(output_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("\n" + "="*60)
    print("RESUMEN DE ANÁLISIS")
    print("="*60)

    for keyword, jobs in data.items():
        print(f"\n {keyword}:")
        for job in jobs:
            analisis = job.get("analisis", {})
            match = analisis.get("match", {})
            flags = analisis.get("red_flags", {})
            salario = analisis.get("salario_justo", {})

            veredicto = match.get("veredicto", "?")
            porcentaje = match.get("porcentaje", "?")
            tiene_flags = "Red flags" if flags.get("tiene_flags") else "No red flags"
            sal_veredicto = salario.get("veredicto", "?")

            print(f"  {tiene_flags} {job.get('titulo', 'N/A')[:50]}")
            print(f"     Match: {porcentaje}% | Salario: {sal_veredicto} | Veredicto: {veredicto}")

if __name__ == "__main__":
    run_pipeline()
    print_summary()
