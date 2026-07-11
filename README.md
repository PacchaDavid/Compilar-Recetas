# Compilar Recetas

Proyecto full stack para compilar un lenguaje de recetas en tres etapas:

1. Análisis léxico en Python.
2. Análisis sintáctico en Python.
3. Análisis semántico en Java.

El frontend está hecho con React + Vite y consume la API del backend en `http://localhost:8000`.

## Estructura

- `backend/`: servidor HTTP y analizadores de la compilación.
- `frontend/`: interfaz en React para escribir recetas, ejecutar la compilación y ver resultados.

## Requisitos

- Python 3.
- Node.js y npm.
- Java JDK para compilar y ejecutar `SemanticAnalyzer.java`.
- Ollama en `http://localhost:11434` si se desea la explicación automática de errores.

## Ejecutar el backend

Desde la carpeta raíz del proyecto:

```bash
cd backend
python app.py
```

Si necesitas recompilar el analizador semántico en Java, ejecuta:

```bash
cd backend
javac SemanticAnalyzer.java
```

El backend expone `POST /api/compile` en `http://localhost:8000`.

## Ejecutar el frontend

Desde la carpeta raíz del proyecto:

```bash
cd frontend
npm install
npm run dev
```

Luego abre la URL que indique Vite en el navegador.

## Uso

1. Abre el frontend.
2. Escribe una receta o selecciona uno de los ejemplos.
3. Pulsa `Compilar Receta`.
4. Revisa los errores léxicos, sintácticos o semánticos, o el mensaje de compilación exitosa.

## Notas

- El frontend verifica el estado del backend contra `http://localhost:8000/api/compile`.
- Si Ollama no está disponible, el backend devuelve una explicación alternativa del error.