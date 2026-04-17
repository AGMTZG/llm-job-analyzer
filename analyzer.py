from langchain_ollama import OllamaLLM

model = OllamaLLM(model="mistral:latest", temperature=0.3)

MY_STACK = """
- DevOps / SRE con 4 años de experiencia
- Docker, Kubernetes (CKAD certificado)
- AWS: EC2, S3, RDS, DynamoDB, Lambda, API Gateway, Route53, VPC, IAM, Lightsail
- Terraform, GitHub Actions
- PHP, Python intermedio
- Redis, LocalStack
- Estudiando: AWS SAA-C03
- Inglés técnico (lectura/escritura)
- Ubicación: México (remoto preferido)
"""

PROMPT_TEMPLATE = """
Eres un consultor de carrera especializado en tecnología en México. Analiza esta oferta de trabajo y responde en español de forma concisa.

## Mi perfil
{stack}

## Oferta de trabajo
{oferta}

## Análisis requerido

**1. ¿Salario justo?**
- Compara el salario ofrecido (si se menciona) con el mercado mexicano para este rol.
- Si no se menciona salario, indícalo y estima el rango típico para este puesto en México.

**2. ¿Red flags?**
- Lista cualquier señal de alerta: lenguaje vago, requisitos abusivos, empresa poco clara, modalidad engañosa, etc.
- Si no hay red flags, dilo explícitamente.

**3. ¿Match con mi stack?**
- Porcentaje estimado de match (0-100%).
- Tecnologías que coinciden.
- Brechas o tecnologías que me faltan.
- Veredicto: ¿Vale la pena aplicar?

Responde de forma directa y sin rodeos.
"""

def analyze_job(oferta: str) -> str:
    prompt = PROMPT_TEMPLATE.format(stack=MY_STACK, oferta=oferta)
    return model.invoke(prompt)


# --- Test con oferta de ejemplo ---
if __name__ == "__main__":
    oferta_ejemplo = """
    Título: DevOps Engineer Sr
    Empresa: Fintech México (confidencial)
    Salario: $25,000 - $35,000 MXN mensual
    Modalidad: Remoto
    
    Requisitos:
    - 3+ años de experiencia en DevOps
    - AWS (EC2, S3, RDS, Lambda)
    - Docker y Kubernetes
    - CI/CD con Jenkins o GitHub Actions
    - Terraform deseable
    - Disponibilidad para guardias los fines de semana
    - Inglés intermedio
    
    Ofrecemos:
    - Sueldo competitivo
    - Prestaciones de ley
    - Buen ambiente de trabajo
    """

    print("Analizando oferta...\n")
    result = analyze_job(oferta_ejemplo)
    print(result)
