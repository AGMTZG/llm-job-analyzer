# test_ollama.py
from langchain_ollama import OllamaLLM

model = OllamaLLM(model="mistral:latest")

response = model.invoke("Di 'hola mundo' y nada más.")
print(response)
