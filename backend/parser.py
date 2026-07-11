import json

class SyntacticError(Exception):
    def __init__(self, message, line, column):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.current_idx = 0

    def current_token(self):
        if self.current_idx < len(self.tokens):
            return self.tokens[self.current_idx]
        return None

    def peek_token(self, offset=1):
        idx = self.current_idx + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return None

    def consume(self, expected_type=None):
        tok = self.current_token()
        if not tok:
            raise SyntacticError(
                "Error sintáctico: Se alcanzó el fin de archivo inesperadamente.",
                self.tokens[-1].line if self.tokens else 1,
                self.tokens[-1].column if self.tokens else 1
            )
        
        if expected_type and tok.type != expected_type:
            # Generate a nice error message
            line = tok.line
            col = tok.column
            readable_expected = expected_type.lower().replace("header_", "encabezado de ")
            raise SyntacticError(
                f"Error sintáctico en la línea {line}, columna {col}: Se esperaba '{readable_expected}', pero se encontró '{tok.value}'.",
                line, col
            )
        
        self.current_idx += 1
        return tok

    def skip_newlines(self):
        while self.current_token() and self.current_token().type == 'NEWLINE':
            self.current_idx += 1

    def parse(self):
        self.skip_newlines()

        # 1. Parse Recipe Header: "Receta: <Nombre>"
        recipe_name = self.parse_recipe_header()
        self.skip_newlines()

        # 2. Parse Ingredients Header: "Ingredientes:"
        self.consume('HEADER_INGR')
        self.consume('NEWLINE')
        self.skip_newlines()

        # 3. Parse Ingredients list
        ingredients = []
        while self.current_token() and self.current_token().type not in ('HEADER_INST', 'EOF'):
            # It could be blank lines
            if self.current_token().type == 'NEWLINE':
                self.skip_newlines()
                continue
            
            # If we see a token that isn't a number and isn't instructions header, it's a syntax error
            tok = self.current_token()
            if tok.type != 'NUMERO':
                raise SyntacticError(
                    f"Error sintáctico en la línea {tok.line}, columna {tok.column}: Se esperaba una cantidad numérica para el ingrediente, pero se encontró '{tok.value}'.",
                    tok.line, tok.column
                )
            
            ingredients.append(self.parse_ingredient())
            self.skip_newlines()

        # 4. Parse Instructions Header: "Instrucciones:"
        self.consume('HEADER_INST')
        self.consume('NEWLINE')
        self.skip_newlines()

        # 5. Parse Instructions list
        instructions = []
        while self.current_token() and self.current_token().type != 'EOF':
            if self.current_token().type == 'NEWLINE':
                self.skip_newlines()
                continue
            
            tok = self.current_token()
            if tok.type != 'ACCION':
                raise SyntacticError(
                    f"Error sintáctico en la línea {tok.line}, columna {tok.column}: Se esperaba un verbo de acción (ej. Mezclar, Hornear, Servir), pero se encontró '{tok.value}'.",
                    tok.line, tok.column
                )
            
            instructions.append(self.parse_instruction())
            self.skip_newlines()

        # Check if we finished
        if self.current_token() and self.current_token().type != 'EOF':
            tok = self.current_token()
            raise SyntacticError(
                f"Error sintáctico en la línea {tok.line}, columna {tok.column}: Contenido inesperado después del final de las instrucciones.",
                tok.line, tok.column
            )

        return {
            "receta": recipe_name,
            "ingredientes": ingredients,
            "instrucciones": instructions
        }

    def parse_recipe_header(self):
        tok = self.current_token()
        if not tok or tok.type != 'HEADER_RECETA':
            line = tok.line if tok else 1
            col = tok.column if tok else 1
            raise SyntacticError(
                f"Error sintáctico en la línea {line}, columna {col}: La receta debe comenzar con 'Receta: [Nombre]'.",
                line, col
            )
        self.consume('HEADER_RECETA')
        
        # Read the rest of the line as the name
        name_parts = []
        start_line = tok.line
        start_col = tok.column

        while self.current_token() and self.current_token().type != 'NEWLINE':
            name_parts.append(self.consume().value)
        
        if not name_parts:
            raise SyntacticError(
                f"Error sintáctico en la línea {start_line}, columna {start_col}: Debe especificar un nombre para la receta después de 'Receta:'.",
                start_line, start_col
            )
        
        self.consume('NEWLINE')
        return " ".join(name_parts)

    def parse_ingredient(self):
        # Format: <Cantidad: NUMERO> <Unidad: UNIDAD> de <Nombre: tokens...>
        qty_tok = self.consume('NUMERO')
        try:
            qty = float(qty_tok.value)
        except ValueError:
            raise SyntacticError(
                f"Error sintáctico en la línea {qty_tok.line}, columna {qty_tok.column}: Cantidad numérica no válida '{qty_tok.value}'.",
                qty_tok.line, qty_tok.column
            )
        
        unit_tok = self.consume('UNIDAD')
        unit = unit_tok.value

        de_tok = self.consume('DE')

        # Read the name of the ingredient (all tokens until NEWLINE)
        name_parts = []
        start_line = de_tok.line
        start_col = de_tok.column

        while self.current_token() and self.current_token().type != 'NEWLINE':
            name_parts.append(self.consume().value)

        if not name_parts:
            raise SyntacticError(
                f"Error sintáctico en la línea {start_line}, columna {start_col}: Se esperaba el nombre del ingrediente después de la palabra 'de'.",
                start_line, start_col
            )

        self.consume('NEWLINE')
        return {
            "cantidad": qty,
            "unidad": unit,
            "nombre": " ".join(name_parts),
            "linea": qty_tok.line
        }

    def parse_instruction(self):
        # Format: <ACCION> <parameters...>
        action_tok = self.consume('ACCION')
        action = action_tok.value.capitalize()  # Normalize to TitleCase (e.g. Mezclar, Hornear)
        
        linea = action_tok.line
        
        if action in ('Hornear', 'Calentar', 'Cocinar'):
            # Can be followed by: durante <NUMERO> minutos
            # Or just NEWLINE
            if self.current_token() and self.current_token().type == 'DURANTE':
                self.consume('DURANTE')
                num_tok = self.consume('NUMERO')
                try:
                    tiempo = float(num_tok.value)
                except ValueError:
                    raise SyntacticError(
                        f"Error sintáctico en la línea {num_tok.line}, columna {num_tok.column}: Tiempo no válido '{num_tok.value}'.",
                        num_tok.line, num_tok.column
                    )
                self.consume('MINUTOS')
                self.consume('NEWLINE')
                return {
                    "accion": action,
                    "ingredientes": [],
                    "tiempo": tiempo,
                    "linea": linea
                }
            else:
                self.consume('NEWLINE')
                return {
                    "accion": action,
                    "ingredientes": [],
                    "tiempo": None,
                    "linea": linea
                }

        elif action == 'Servir':
            # Must be directly followed by NEWLINE
            self.consume('NEWLINE')
            return {
                "accion": action,
                "ingredientes": [],
                "tiempo": None,
                "linea": linea
            }

        elif action in ('Mezclar', 'Agregar', 'Cortar', 'Batir'):
            # Read arguments until NEWLINE
            # For Mezclar: it can be A con B, or A y B, or just A.
            # For others: just a single ingredient name.
            tokens_in_args = []
            while self.current_token() and self.current_token().type != 'NEWLINE':
                tokens_in_args.append(self.current_token())
                self.consume()

            self.consume('NEWLINE')

            if not tokens_in_args:
                raise SyntacticError(
                    f"Error sintáctico en la línea {linea}: El verbo '{action}' requiere especificar al menos un ingrediente.",
                    linea, action_tok.column
                )

            # Analyze the arguments
            # Let's see if we have 'con' or 'y' separator (only applicable for Mezclar)
            sep_idx = -1
            sep_type = None
            if action == 'Mezclar':
                for idx, t in enumerate(tokens_in_args):
                    if t.type in ('CON', 'Y'):
                        sep_idx = idx
                        sep_type = t.type
                        break

            if sep_idx != -1:
                # We have a separator
                left_parts = tokens_in_args[:sep_idx]
                right_parts = tokens_in_args[sep_idx + 1:]

                if not left_parts:
                    raise SyntacticError(
                        f"Error sintáctico en la línea {linea}: Falta el primer ingrediente antes de '{tokens_in_args[sep_idx].value}'.",
                        linea, tokens_in_args[sep_idx].column
                    )
                if not right_parts:
                    raise SyntacticError(
                        f"Error sintáctico en la línea {linea}: Falta el segundo ingrediente después de '{tokens_in_args[sep_idx].value}'.",
                        linea, tokens_in_args[sep_idx].column
                    )

                ingrediente1 = " ".join([t.value for t in left_parts])
                ingrediente2 = " ".join([t.value for t in right_parts])

                return {
                    "accion": action,
                    "ingredientes": [ingrediente1, ingrediente2],
                    "tiempo": None,
                    "linea": linea
                }
            else:
                # Single ingredient name (could be multiple tokens)
                ingrediente = " ".join([t.value for t in tokens_in_args])
                return {
                    "accion": action,
                    "ingredientes": [ingrediente],
                    "tiempo": None,
                    "linea": linea
                }
        else:
            raise SyntacticError(
                f"Error sintáctico en la línea {linea}: Acción no soportada '{action}'.",
                linea, action_tok.column
            )
