import json
import urllib.request

prompt = (
    "Instrucción: Explica el siguiente error de compilación de receta en una sola frase corta e impersonal (en tercera persona, sin saludar y sin referirte al lector).\n\n"
    "Error: El ingrediente 'limon' utilizado no ha sido declarado en la sección de Ingredientes. (Línea 7)\n"
    "Explicación:"
)


url = "http://localhost:11434/api/generate"
data = {
    "model": "qwen2.5:0.5b",
    "prompt": prompt,
    "stream": False
}

req_data = json.dumps(data).encode('utf-8')
req = urllib.request.Request(
    url, 
    data=req_data,
    headers={'Content-Type': 'application/json'}
)

try:
    with urllib.request.urlopen(req, timeout=40) as response:
        res = json.loads(response.read().decode('utf-8'))
        print("RESPUESTA:")
        print(res.get('response', '').strip())
except Exception as e:
    print("ERROR:", e)

