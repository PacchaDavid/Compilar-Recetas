import re

class LexicalError(Exception):
    def __init__(self, message, line, column):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

class Token:
    def __init__(self, type_, value, line, column):
        self.type = type_
        self.value = value
        self.line = line
        self.column = column

    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)}, L{self.line}:C{self.column})"

def tokenize(code_text):
    """
    Tokenizes the recipe code.
    Since this is a line-based language, we tokenize line by line, preserving line numbers.
    """
    tokens = []
    lines = code_text.splitlines()

    # Define regex patterns for lexical tokens.
    # Note: we use word boundaries (\b) to avoid partial matches (e.g., 'de' inside 'dedo')
    patterns = {
        'HEADER_RECETA': r'^Receta\s*:',
        'HEADER_INGR': r'^Ingredientes\s*:',
        'HEADER_INST': r'^Instrucciones\s*:',
        'NUMERO': r'\b\d+(\.\d+)?\b',
        'DE': r'\bde\b',
        'CON': r'\bcon\b',
        'Y': r'\by\b',
        'DURANTE': r'\bdurante\b',
        'MINUTOS': r'\bminutos\b',
        'UNIDAD': r'\b(g|ml|kg|l|taza|tazas|cda|cdas|cdta|cdtas|unidad|unidades|gramos|mililitros)\b',
        'ACCION': r'\b(Mezclar|Agregar|Hornear|Calentar|Cortar|Servir|Batir|Cocinar)\b',
        'IDENTIFICADOR': r'\b[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ]+\b',
    }

    # Order patterns so that keywords and headers are checked before general identifiers.
    ordered_keys = [
        'HEADER_RECETA', 'HEADER_INGR', 'HEADER_INST',
        'NUMERO', 'DE', 'CON', 'Y', 'DURANTE', 'MINUTOS', 'UNIDAD', 'ACCION',
        'IDENTIFICADOR'
    ]

    parts = []
    for key in ordered_keys:
        parts.append(f'(?P<{key}>{patterns[key]})')
    
    parts.append(r'(?P<SKIP>[ \t\r]+)')
    parts.append(r'(?P<MISMATCH>.)')

    master_re = re.compile('|'.join(parts))

    for idx, line in enumerate(lines, 1):
        # Ignore completely empty or whitespace-only lines (but keep line numbers correct)
        if not line.strip():
            tokens.append(Token('NEWLINE', '\n', idx, len(line) + 1))
            continue

        position = 0
        line_len = len(line)
        line_tokens = []

        while position < line_len:
            m = master_re.match(line, position)
            if not m:
                # This shouldn't normally happen as MISMATCH catches any char
                raise LexicalError(
                    f"Error léxico en la línea {idx}, columna {position + 1}: Carácter desconocido.",
                    idx, position + 1
                )
            
            token_type = m.lastgroup
            token_value = m.group(token_type)

            if token_type == 'SKIP':
                pass
            elif token_type == 'MISMATCH':
                raise LexicalError(
                    f"Error léxico en la línea {idx}, columna {position + 1}: Carácter no permitido '{token_value}'.",
                    idx, position + 1
                )
            else:
                line_tokens.append(Token(token_type, token_value, idx, position + 1))
            
            position = m.end()

        # Add all tokens from this line
        tokens.extend(line_tokens)
        # Add a NEWLINE token to represent the end of the line
        tokens.append(Token('NEWLINE', '\n', idx, line_len + 1))

    # Add EOF token
    tokens.append(Token('EOF', '', len(lines) + 1, 1))
    return tokens
