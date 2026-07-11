import java.io.*;
import java.util.*;

public class SemanticAnalyzer {

    // Simple class to represent semantic errors
    public static class SemanticError {
        public int linea;
        public String mensaje;

        public SemanticError(int linea, String mensaje) {
            this.linea = linea;
            this.mensaje = mensaje;
        }
    }

    public static void main(String[] args) {
        try {
            // Read JSON AST from standard input
            BufferedReader reader = new BufferedReader(new InputStreamReader(System.in));
            StringBuilder jsonBuilder = new StringBuilder();
            String line;
            while ((line = reader.readLine()) != null) {
                jsonBuilder.append(line).append("\n");
            }
            String jsonStr = jsonBuilder.toString().trim();

            if (jsonStr.isEmpty()) {
                System.out.println("{\"status\": \"error\", \"errors\": [{\"linea\": 1, \"tipo\": \"Semántico\", \"mensaje\": \"AST vacío recibido.\"}]}");
                return;
            }

            // Parse the JSON
            JSONParser parser = new JSONParser(jsonStr);
            @SuppressWarnings("unchecked")
            Map<String, Object> ast = (Map<String, Object>) parser.parse();

            // Run Semantic Checks
            List<SemanticError> errors = runSemanticChecks(ast);

            // Output JSON result
            if (errors.isEmpty()) {
                System.out.println("{\"status\": \"success\", \"message\": \"Análisis semántico completado con éxito.\"}");
            } else {
                System.out.println(buildErrorJson(errors));
            }

        } catch (Exception e) {
            // Handle unexpected parser or validation exceptions
            StringWriter sw = new StringWriter();
            PrintWriter pw = new PrintWriter(sw);
            e.printStackTrace(pw);
            String stackTrace = sw.toString();
            System.out.println("{\"status\": \"error\", \"errors\": [{\"linea\": 1, \"tipo\": \"Semántico\", \"mensaje\": \"Error de ejecución en analizador semántico Java: " + escapeJson(e.getMessage()) + "\"}]}");
        }
    }

    private static List<SemanticError> runSemanticChecks(Map<String, Object> ast) {
        List<SemanticError> errors = new ArrayList<>();

        @SuppressWarnings("unchecked")
        List<Object> ingredientesJson = (List<Object>) ast.get("ingredientes");
        @SuppressWarnings("unchecked")
        List<Object> instruccionesJson = (List<Object>) ast.get("instrucciones");

        // Set to track declared ingredients (case-insensitive)
        Set<String> declaredIngredients = new HashSet<>();
        // Map to track ingredient quantities and declaration line for duplicate checks
        Map<String, Integer> ingredientDeclarationLine = new HashMap<>();

        // Check 1: Validate Ingredients
        if (ingredientesJson != null) {
            for (Object obj : ingredientesJson) {
                @SuppressWarnings("unchecked")
                Map<String, Object> ing = (Map<String, Object>) obj;
                String nombre = ((String) ing.get("nombre")).trim().toLowerCase();
                double cantidad = ((Number) ing.get("cantidad")).doubleValue();
                int linea = ((Number) ing.get("linea")).intValue();

                // Check for duplicates
                if (ingredientDeclarationLine.containsKey(nombre)) {
                    errors.add(new SemanticError(linea, 
                        "El ingrediente '" + ing.get("nombre") + "' ya ha sido declarado anteriormente en la línea " + ingredientDeclarationLine.get(nombre) + "."));
                } else {
                    ingredientDeclarationLine.put(nombre, linea);
                    declaredIngredients.add(nombre);
                }

                // Check for non-positive quantities
                if (cantidad <= 0) {
                    errors.add(new SemanticError(linea, 
                        "La cantidad declarada para '" + ing.get("nombre") + "' (" + cantidad + ") debe ser mayor que cero."));
                }
            }
        }

        // Check 2: Validate Instructions
        if (instruccionesJson == null || instruccionesJson.isEmpty()) {
            errors.add(new SemanticError(1, "La receta debe tener al menos una instrucción en la sección 'Instrucciones:'."));
        } else {
            // Check each instruction
            for (int i = 0; i < instruccionesJson.size(); i++) {
                @SuppressWarnings("unchecked")
                Map<String, Object> inst = (Map<String, Object>) instruccionesJson.get(i);
                String accion = (String) inst.get("accion");
                @SuppressWarnings("unchecked")
                List<Object> instIngredientes = (List<Object>) inst.get("ingredientes");
                Number tiempoNum = (Number) inst.get("tiempo");
                int linea = ((Number) inst.get("linea")).intValue();

                // Check 2.1: Hornear/Calentar/Cocinar with non-positive times
                if (tiempoNum != null) {
                    double tiempo = tiempoNum.doubleValue();
                    if (tiempo <= 0) {
                        errors.add(new SemanticError(linea, 
                            "El tiempo especificado para la acción '" + accion + "' (" + tiempo + " minutos) debe ser mayor que cero."));
                    }
                }

                // Check 2.2: Verify ingredients used are declared
                if (instIngredientes != null) {
                    for (Object ingObj : instIngredientes) {
                        String ingUsado = ((String) ingObj).trim().toLowerCase();
                        // Let's do a substring check or full match
                        // To make it flexible: the ingredient used must be declared, or match a declared one.
                        // For example, if "harina de trigo" is declared, using "harina de trigo" works.
                        // What if they use "harina"? Let's verify if the declaredIngredients contains the used ingredient
                        // or if the used ingredient matches any declared one.
                        boolean found = false;
                        for (String decl : declaredIngredients) {
                            if (decl.equals(ingUsado) || decl.contains(ingUsado) || ingUsado.contains(decl)) {
                                found = true;
                                break;
                            }
                        }
                        if (!found) {
                            errors.add(new SemanticError(linea, 
                                "El ingrediente '" + ingObj + "' utilizado no ha sido declarado en la sección de Ingredientes."));
                        }
                    }
                }
            }

            // Check 3: Must end with "Servir"
            @SuppressWarnings("unchecked")
            Map<String, Object> ultimaInst = (Map<String, Object>) instruccionesJson.get(instruccionesJson.size() - 1);
            String ultimaAccion = (String) ultimaInst.get("accion");
            int ultimaLinea = ((Number) ultimaInst.get("linea")).intValue();
            if (!"Servir".equals(ultimaAccion)) {
                errors.add(new SemanticError(ultimaLinea, 
                    "La última instrucción de la receta debe ser 'Servir' (encontrada: '" + ultimaAccion + "')."));
            }
        }

        return errors;
    }

    private static String buildErrorJson(List<SemanticError> errors) {
        StringBuilder sb = new StringBuilder();
        sb.append("{\n  \"status\": \"error\",\n  \"errors\": [\n");
        for (int i = 0; i < errors.size(); i++) {
            SemanticError err = errors.get(i);
            sb.append("    {\n");
            sb.append("      \"linea\": ").append(err.linea).append(",\n");
            sb.append("      \"tipo\": \"Semántico\",\n");
            sb.append("      \"mensaje\": \"").append(escapeJson(err.mensaje)).append("\"\n");
            sb.append("    }");
            if (i < errors.size() - 1) {
                sb.append(",");
            }
            sb.append("\n");
        }
        sb.append("  ]\n}");
        return sb.toString();
    }

    private static String escapeJson(String s) {
        if (s == null) return "";
        return s.replace("\\", "\\\\")
                .replace("\"", "\\\"")
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                .replace("\t", "\\t");
    }

    // A simple, dependency-free JSON Parser
    public static class JSONParser {
        private String src;
        private int pos = 0;

        public JSONParser(String src) {
            this.src = src;
        }

        private char peek() {
            while (pos < src.length() && Character.isWhitespace(src.charAt(pos))) {
                pos++;
            }
            return pos < src.length() ? src.charAt(pos) : '\0';
        }

        private char next() {
            char c = peek();
            if (pos < src.length()) pos++;
            return c;
        }

        public Object parse() {
            char c = peek();
            if (c == '{') return parseObject();
            if (c == '[') return parseArray();
            if (c == '"') return parseString();
            if (Character.isDigit(c) || c == '-') return parseNumber();
            if (c == 't' || c == 'f') return parseBoolean();
            if (c == 'n') {
                next(); next(); next(); next(); // null
                return null;
            }
            throw new RuntimeException("Unexpected character: " + c);
        }

        private Map<String, Object> parseObject() {
            next(); // consume '{'
            Map<String, Object> map = new LinkedHashMap<>();
            if (peek() == '}') {
                next();
                return map;
            }
            while (true) {
                String key = parseString();
                if (next() != ':') throw new RuntimeException("Expected ':'");
                Object val = parse();
                map.put(key, val);
                char c = peek();
                if (c == ',') {
                    next();
                } else if (c == '}') {
                    next();
                    break;
                } else {
                    throw new RuntimeException("Expected ',' or '}'");
                }
            }
            return map;
        }

        private List<Object> parseArray() {
            next(); // consume '['
            List<Object> list = new ArrayList<>();
            if (peek() == ']') {
                next();
                return list;
            }
            while (true) {
                list.add(parse());
                char c = peek();
                if (c == ',') {
                    next();
                } else if (c == ']') {
                    next();
                    break;
                } else {
                    throw new RuntimeException("Expected ',' or ']'");
                }
            }
            return list;
        }

        private String parseString() {
            next(); // consume '"'
            StringBuilder sb = new StringBuilder();
            while (pos < src.length()) {
                char c = src.charAt(pos++);
                if (c == '"') break;
                if (c == '\\') {
                    if (pos < src.length()) {
                        char esc = src.charAt(pos++);
                        if (esc == 'n') sb.append('\n');
                        else if (esc == 't') sb.append('\t');
                        else sb.append(esc);
                    }
                } else {
                    sb.append(c);
                }
            }
            return sb.toString();
        }

        private Number parseNumber() {
            int start = pos;
            if (src.charAt(pos) == '-') pos++;
            while (pos < src.length() && (Character.isDigit(src.charAt(pos)) || src.charAt(pos) == '.' || src.charAt(pos) == 'e' || src.charAt(pos) == 'E' || src.charAt(pos) == '+' || src.charAt(pos) == '-')) {
                pos++;
            }
            String numStr = src.substring(start, pos);
            if (numStr.contains(".")) {
                return Double.parseDouble(numStr);
            }
            return Long.parseLong(numStr);
        }

        private Boolean parseBoolean() {
            if (src.substring(pos).startsWith("true")) {
                pos += 4;
                return true;
            }
            if (src.substring(pos).startsWith("false")) {
                pos += 5;
                return false;
            }
            throw new RuntimeException("Expected boolean");
        }
    }
}
