import React, { useState, useEffect, useRef } from 'react';
import { 
  Play, 
  Code, 
  List, 
  BookOpen, 
  AlertTriangle, 
  CheckCircle, 
  RefreshCw, 
  Cpu, 
  Server,
  Terminal,
  ChefHat
} from 'lucide-react';

const EJEMPLOS_RECETAS = {
  valida: {
    nombre: "Pastel de Manzana (Válida)",
    codigo: `Receta: Pastel de Manzana

Ingredientes:
  200 g de harina
  100 g de mantequilla
  150 g de azucar
  3 unidades de manzana
  2 unidades de huevo
  1 cdta de canela

Instrucciones:
  Cortar manzana
  Mezclar mantequilla con azucar
  Agregar huevo
  Agregar harina
  Mezclar manzana con canela
  Hornear durante 45 minutos
  Servir`
  },
  errorLexico: {
    nombre: "Café Especial (Error Léxico)",
    codigo: `Receta: Cafe Especial

Ingredientes:
  50 g de cafe
  250 ml de agua @
  20 g de azucar

Instrucciones:
  Calentar agua durante 5 minutos
  Mezclar cafe con agua
  Servir`
  },
  errorSintacticoCantidad: {
    nombre: "Batido de Plátano (Error Sintáctico - Cantidad)",
    codigo: `Receta: Batido de Platano

Ingredientes:
  mucho g de platano
  200 ml de leche

Instrucciones:
  Mezclar platano con leche
  Servir`
  },
  errorSintacticoClave: {
    nombre: "Té Verde (Error Sintáctico - Falta Palabra 'de')",
    codigo: `Receta: Te Verde

Ingredientes:
  1 taza te
  200 ml de agua

Instrucciones:
  Calentar agua durante 3 minutos
  Mezclar te con agua
  Servir`
  },
  errorSemanticoNoDeclarado: {
    nombre: "Ensalada Simple (Error Semántico - No Declarado)",
    codigo: `Receta: Ensalada Simple

Ingredientes:
  2 unidades de tomate
  1 unidad de lechuga

Instrucciones:
  Cortar tomate
  Cortar lechuga
  Agregar cebolla
  Servir`
  },
  errorSemanticoCantidad: {
    nombre: "Limonada Fría (Error Semántico - Cantidad Negativa)",
    codigo: `Receta: Limonada Fria

Ingredientes:
  -3 unidades de limon
  200 ml de agua
  2 cdas de azucar

Instrucciones:
  Mezclar limon con agua
  Agregar azucar
  Servir`
  },
  errorSemanticoSinServir: {
    nombre: "Arroz con Leche (Error Semántico - Falta Servir)",
    codigo: `Receta: Arroz con Leche

Ingredientes:
  200 g de arroz
  500 ml de leche
  100 g de azucar

Instrucciones:
  Cocinar arroz durante 20 minutos
  Agregar leche
  Agregar azucar
  Mezclar arroz con leche`
  }
};

function App() {
  const [code, setCode] = useState(EJEMPLOS_RECETAS.valida.codigo);
  const [isCompiling, setIsCompiling] = useState(false);
  const [compileResult, setCompileResult] = useState(null);
  const [activeTab, setActiveTab] = useState('results');
  const [backendStatus, setBackendStatus] = useState('offline');

  const textareaRef = useRef(null);
  const gutterRef = useRef(null);

  // Sync scroll between textarea and line number gutter
  const handleScroll = (e) => {
    if (gutterRef.current) {
      gutterRef.current.scrollTop = e.target.scrollTop;
    }
  };

  // Keep track of line numbers
  const lines = code.split('\n');
  const lineCount = Math.max(lines.length, 1);

  // Identify if there is an error line to highlight
  const errorLine = compileResult?.status === 'error' && compileResult.errors?.[0]
    ? compileResult.errors[0].linea
    : null;

  // Check backend server status
  const checkBackend = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/compile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: '' })
      });
      if (response.ok) {
        setBackendStatus('online');
      } else {
        setBackendStatus('offline');
      }
    } catch {
      setBackendStatus('offline');
    }
  };

  useEffect(() => {
    checkBackend();
    // Check status every 10 seconds
    const interval = setInterval(checkBackend, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleCompile = async () => {
    setIsCompiling(true);
    setCompileResult(null);
    setActiveTab('results');

    try {
      const response = await fetch('http://localhost:8000/api/compile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code })
      });

      if (!response.ok) {
        throw new Error('Respuesta de red no válida');
      }

      const data = await response.json();
      setCompileResult(data);
      setBackendStatus('online');
    } catch (err) {
      setBackendStatus('offline');
      setCompileResult({
        status: 'error',
        stage: 'network',
        errors: [{
          linea: 1,
          columna: 1,
          tipo: 'Conexión',
          mensaje: 'No se pudo conectar con el servidor backend en http://localhost:8000.',
          explicacion: 'Verifica que el servidor backend de Python (app.py) esté corriendo en el puerto 8000.'
        }]
      });
    } finally {
      setIsCompiling(false);
    }
  };

  const handleExampleChange = (e) => {
    const key = e.target.value;
    if (EJEMPLOS_RECETAS[key]) {
      setCode(EJEMPLOS_RECETAS[key].codigo);
      setCompileResult(null);
    }
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="logo-section">
          <span className="logo-icon">🍳</span>
          <h1>Recet-OS</h1>
          <span>Compilador v1.0</span>
        </div>
        <div className="header-status">
          <div className={`server-badge ${backendStatus === 'online' ? '' : 'error'}`}>
            <span className="server-dot"></span>
            <Server size={14} />
            <span>Servidor Backend: {backendStatus === 'online' ? 'ONLINE' : 'OFFLINE'}</span>
          </div>
        </div>
      </header>

      {/* Main Grid */}
      <main className="main-content">
        
        {/* Editor Card */}
        <div className="glass-card">
          <div className="card-header">
            <div className="editor-controls">
              <ChefHat size={18} />
              <select onChange={handleExampleChange} className="example-select" defaultValue="valida">
                <option disabled value="">-- Seleccionar receta de ejemplo --</option>
                {Object.entries(EJEMPLOS_RECETAS).map(([key, item]) => (
                  <option key={key} value={key}>{item.nombre}</option>
                ))}
              </select>
              <button 
                onClick={handleCompile} 
                disabled={isCompiling} 
                className="compile-btn"
              >
                {isCompiling ? (
                  <span className="spinner"></span>
                ) : (
                  <Play size={14} fill="currentColor" />
                )}
                <span>{isCompiling ? 'Compilando...' : 'Compilar Receta'}</span>
              </button>
            </div>
          </div>

          <div className="editor-wrapper">
            {/* Gutter Line Numbers */}
            <div ref={gutterRef} className="editor-gutter">
              {Array.from({ length: lineCount }).map((_, idx) => {
                const lineNum = idx + 1;
                return (
                  <span 
                    key={lineNum} 
                    className={`gutter-number ${errorLine === lineNum ? 'error-line' : ''}`}
                  >
                    {lineNum}
                  </span>
                );
              })}
            </div>

            {/* Textarea */}
            <div className="editor-textarea-container">
              <textarea
                ref={textareaRef}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                onScroll={handleScroll}
                className="editor-textarea"
                placeholder="Escribe tu receta aquí..."
                spellCheck="false"
              />
              {/* Error highlight overlay */}
              {errorLine && (
                <div className="editor-error-overlay">
                  {lines.map((lineContent, idx) => {
                    const isError = idx + 1 === errorLine;
                    return (
                      <span 
                        key={idx} 
                        className={isError ? 'error-line-highlight' : ''}
                        style={{ display: 'block' }}
                      >
                        {lineContent || ' '}
                      </span>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Console / Output Card */}
        <div className="glass-card">
          <div className="tabs-header">
            <button 
              className={`tab-btn ${activeTab === 'results' ? 'active' : ''}`}
              onClick={() => setActiveTab('results')}
            >
              <Terminal size={14} />
              <span>Resultados</span>
            </button>
            <button 
              className={`tab-btn ${activeTab === 'tokens' ? 'active' : ''}`}
              onClick={() => setActiveTab('tokens')}
              disabled={!compileResult?.tokens}
            >
              <List size={14} />
              <span>Tokens Léxicos</span>
            </button>
            <button 
              className={`tab-btn ${activeTab === 'ast' ? 'active' : ''}`}
              onClick={() => setActiveTab('ast')}
              disabled={!compileResult?.ast}
            >
              <Code size={14} />
              <span>AST Semántico</span>
            </button>
            <button 
              className={`tab-btn ${activeTab === 'guide' ? 'active' : ''}`}
              onClick={() => setActiveTab('guide')}
            >
              <BookOpen size={14} />
              <span>Guía de Sintaxis</span>
            </button>
          </div>

          <div className="tab-content">
            
            {/* RESULTS TAB */}
            {activeTab === 'results' && (
              <>
                {!compileResult ? (
                  <div className="result-empty">
                    <ChefHat size={48} />
                    <div>
                      <h3>Listo para Compilar</h3>
                      <p>Escribe tu código en el panel izquierdo y haz clic en "Compilar Receta".</p>
                    </div>
                  </div>
                ) : (
                  <div>
                    {compileResult.status === 'success' ? (
                      <div className="status-banner success">
                        <div className="status-icon-box">
                          <CheckCircle size={20} />
                        </div>
                        <div className="status-info">
                          <h3>¡Compilación Exitosa!</h3>
                          <p>{compileResult.message}</p>
                        </div>
                      </div>
                    ) : (
                      <div className="status-banner error">
                        <div className="status-icon-box">
                          <AlertTriangle size={20} />
                        </div>
                        <div className="status-info">
                          <h3>Error detectado</h3>
                          <p>Se detuvo la compilación en la etapa: <strong>{compileResult.stage}</strong></p>
                        </div>
                      </div>
                    )}

                    {compileResult.errors && compileResult.errors.map((err, idx) => (
                      <div key={idx} className="error-card">
                        <div className="error-card-header">
                          <span className="error-badge">Error {err.tipo}</span>
                          <span className="error-line-tag">Línea {err.linea} {err.columna > 1 && `, Columna ${err.columna}`}</span>
                        </div>
                        <div className="error-card-body">
                          <p className="error-message-text">{err.mensaje}</p>
                          
                          {/* LLM Local Ollama Explanation */}
                          {err.explicacion && (
                            <div className="ai-explanation-box">
                              <div className="ai-header">
                                <Cpu size={12} />
                                <span>Explicación de IA Local (Ollama - Qwen 0.5B)</span>
                              </div>
                              <p className="ai-content">
                                "{err.explicacion}"
                              </p>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}

            {/* TOKENS TAB */}
            {activeTab === 'tokens' && compileResult?.tokens && (
              <div className="tokens-table-container">
                <table className="tokens-table">
                  <thead>
                    <tr>
                      <th>Token</th>
                      <th>Valor</th>
                      <th>Línea</th>
                      <th>Columna</th>
                    </tr>
                  </thead>
                  <tbody>
                    {compileResult.tokens.map((tok, idx) => (
                      <tr key={idx}>
                        <td>
                          <span className={`token-badge ${tok.type}`}>
                            {tok.type}
                          </span>
                        </td>
                        <td><code className="token-val">"{tok.value}"</code></td>
                        <td>{tok.line}</td>
                        <td>{tok.column}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* AST TAB */}
            {activeTab === 'ast' && compileResult?.ast && (
              <div className="ast-container">
                <pre className="ast-pre">
                  {JSON.stringify(compileResult.ast, null, 2)}
                </pre>
              </div>
            )}

            {/* GUIDE TAB */}
            {activeTab === 'guide' && (
              <div className="guide-container">
                <div className="guide-section">
                  <h4>Estructura de la Receta</h4>
                  <p>Toda receta válida de nuestro compilador debe seguir la siguiente estructura estricta:</p>
                  <div className="syntax-box">
{`Receta: [Nombre de la receta]

Ingredientes:
  [Cantidad] [Unidad] de [Nombre del Ingrediente]
  ...

Instrucciones:
  [Acción] [Parámetros]
  ...
  Servir`}
                  </div>
                </div>

                <div className="guide-section">
                  <h4>Reglas Léxicas</h4>
                  <p><strong>Unidades permitidas:</strong> g, ml, kg, l, taza, tazas, cda, cdas, cdta, cdtas, unidad, unidades</p>
                  <p><strong>Acciones válidas:</strong> Mezclar, Agregar, Hornear, Calentar, Cortar, Servir, Batir, Cocinar</p>
                </div>

                <div className="guide-section">
                  <h4>Sintaxis de Acciones</h4>
                  <div className="keyword-grid">
                    <div className="keyword-card">
                      <div className="keyword-name">Mezclar</div>
                      <div className="keyword-desc">Mezclar A con B / Mezclar A y B</div>
                    </div>
                    <div className="keyword-card">
                      <div className="keyword-name">Agregar</div>
                      <div className="keyword-desc">Agregar [Ingrediente]</div>
                    </div>
                    <div className="keyword-card">
                      <div className="keyword-name">Cortar</div>
                      <div className="keyword-desc">Cortar [Ingrediente]</div>
                    </div>
                    <div className="keyword-card">
                      <div className="keyword-name">Batir</div>
                      <div className="keyword-desc">Batir [Ingrediente]</div>
                    </div>
                    <div className="keyword-card">
                      <div className="keyword-name">Hornear</div>
                      <div className="keyword-desc">Hornear durante [X] minutos</div>
                    </div>
                    <div className="keyword-card">
                      <div className="keyword-name">Calentar</div>
                      <div className="keyword-desc">Calentar durante [X] minutos</div>
                    </div>
                    <div className="keyword-card">
                      <div className="keyword-name">Cocinar</div>
                      <div className="keyword-desc">Cocinar durante [X] minutos</div>
                    </div>
                    <div className="keyword-card">
                      <div className="keyword-name">Servir</div>
                      <div className="keyword-desc">Final obligatorio de receta</div>
                    </div>
                  </div>
                </div>

                <div className="guide-section">
                  <h4>Reglas Semánticas (Java)</h4>
                  <p>El analizador semántico en Java valida que:</p>
                  <ul>
                    <li>No declares dos veces el mismo ingrediente.</li>
                    <li>Las cantidades de los ingredientes declarados sean mayores que 0.</li>
                    <li>Todos los ingredientes utilizados en las instrucciones estén declarados en la sección de ingredientes.</li>
                    <li>Los tiempos de cocción (Hornear, Calentar, Cocinar) sean mayores que 0.</li>
                    <li>La última instrucción obligatoriamente sea <strong>Servir</strong>.</li>
                  </ul>
                </div>
              </div>
            )}

          </div>
        </div>

      </main>
    </div>
  );
}

export default App;
