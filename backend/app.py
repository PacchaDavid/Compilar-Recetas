import json
import subprocess
import urllib.request
import traceback
import sys
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

# Add current directory to path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from lexer import tokenize, LexicalError
from parser import Parser, SyntacticError

def explain_error_with_ollama(error_message, line_number=None):
    """
    Sends the error message to a local Ollama instance (model: qwen2.5:0.5b)
    to get an explanation. It instructs the LLM not to address the user directly
    and to explain the error in a few lines.
    """
    # Prompt matching the user's specific guidelines simplified for ultra-light models
    prompt = (
        "Instrucción: Explica el siguiente error de compilación de receta en una sola frase corta e impersonal (en tercera persona, sin saludar y sin referirte al lector).\n\n"
        f"Error: {error_message}"
    )
    if line_number is not None:
        prompt += f" (Línea {line_number})"
    prompt += "\nExplicación:"

        
    try:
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
        # 25 second timeout to keep compiler responsive during local model cold-starts
        with urllib.request.urlopen(req, timeout=25) as response:
            res = json.loads(response.read().decode('utf-8'))
            return res.get('response', '').strip()
    except Exception as e:
        return f"Explicación local no disponible (Ollama no responde: {str(e)})."


def compile_recipe(code):
    """
    Runs lexical, syntactic, and semantic validation.
    Enriches any errors with a local LLM explanation from Ollama.
    """
    # Step 1: Lexical Analysis (Python)
    try:
        tokens = tokenize(code)
    except LexicalError as le:
        explanation = explain_error_with_ollama(le.message, le.line)
        return {
            "status": "error",
            "stage": "lexical",
            "errors": [{
                "linea": le.line,
                "columna": le.column,
                "tipo": "Léxico",
                "mensaje": le.message,
                "explicacion": explanation
            }]
        }

    # Step 2: Syntactic Analysis (Python)
    try:
        parser = Parser(tokens)
        ast = parser.parse()
    except SyntacticError as se:
        explanation = explain_error_with_ollama(se.message, se.line)
        # Map tokens to dict to return to frontend
        token_dicts = []
        for t in tokens:
            if t.type != 'EOF':
                token_dicts.append({
                    "type": t.type,
                    "value": t.value,
                    "line": t.line,
                    "column": t.column
                })
        return {
            "status": "error",
            "stage": "syntactic",
            "errors": [{
                "linea": se.line,
                "columna": se.column,
                "tipo": "Sintáctico",
                "mensaje": se.message,
                "explicacion": explanation
            }],
            "tokens": token_dicts
        }

    # Step 3: Semantic Analysis (Java)
    # Convert token objects to serializable list
    token_dicts = []
    for t in tokens:
        if t.type != 'EOF':
            token_dicts.append({
                "type": t.type,
                "value": t.value,
                "line": t.line,
                "column": t.column
            })

    try:
        # Convert AST to JSON string for Java SemanticAnalyzer
        ast_json_str = json.dumps(ast)
        
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Execute Java SemanticAnalyzer via subprocess
        # Passing AST JSON on standard input
        proc = subprocess.run(
            ["java", "-cp", backend_dir, "SemanticAnalyzer"],
            input=ast_json_str,
            text=True,
            capture_output=True,
            check=True
        )
        
        java_output = proc.stdout.strip()
        semantic_res = json.loads(java_output)
        
        if semantic_res.get("status") == "error":
            # For each semantic error, get Ollama explanation
            errors = semantic_res.get("errors", [])
            for err in errors:
                err["columna"] = 1  # Java reports line level
                err["explicacion"] = explain_error_with_ollama(err["mensaje"], err["linea"])
            
            return {
                "status": "error",
                "stage": "semantic",
                "errors": errors,
                "ast": ast,
                "tokens": token_dicts
            }
            
        return {
            "status": "success",
            "stage": "complete",
            "ast": ast,
            "tokens": token_dicts,
            "message": "¡Receta compilada exitosamente sin errores semánticos!"
        }
        
    except subprocess.CalledProcessError as cpe:
        err_msg = f"Error al ejecutar el analizador semántico en Java: {cpe.stderr or cpe.stdout or str(cpe)}"
        explanation = explain_error_with_ollama(err_msg)
        return {
            "status": "error",
            "stage": "semantic_exec",
            "errors": [{
                "linea": 1,
                "columna": 1,
                "tipo": "Semántico (Ejecución)",
                "mensaje": err_msg,
                "explicacion": explanation
            }]
        }
    except Exception as e:
        err_msg = f"Error inesperado en análisis semántico: {str(e)}"
        explanation = explain_error_with_ollama(err_msg)
        return {
            "status": "error",
            "stage": "semantic_exec",
            "errors": [{
                "linea": 1,
                "columna": 1,
                "tipo": "Semántico (Ejecución)",
                "mensaje": err_msg,
                "explicacion": explanation
            }]
        }

class CompilerHandler(BaseHTTPRequestHandler):
    def end_headers(self):
        # Enable CORS
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        if self.path == '/api/compile':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                req_body = json.loads(post_data.decode('utf-8'))
                code = req_body.get('code', '')
                
                result = compile_recipe(code)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "error",
                    "errors": [{
                        "linea": 1,
                        "columna": 1,
                        "tipo": "Backend",
                        "mensaje": f"Error interno en el backend: {str(e)}",
                        "explicacion": "Error en el servidor de compilación al procesar la solicitud."
                    }]
                }).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

def run(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, CompilerHandler)
    print(f"Servidor de Compilación de Recetas corriendo en http://localhost:{port} ...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nDeteniendo servidor...")
        httpd.server_close()

if __name__ == '__main__':
    run()
