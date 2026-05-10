"""
RetroASM - Symbol Table Implementation
CS4031 Compiler Construction Project

Tracks variable and function definitions for semantic analysis.
Member 2 Responsibility: Semantic Analysis + Code Generation (Daniyal Faisal)
"""


class SymbolTable:
    """Manages symbol definitions (variables and functions) with scope support."""
    
    def __init__(self):
        self.global_scope = {}  # Global symbols
        self.scopes = [self.global_scope]  # Stack of scopes
        self.functions = {}  # Function definitions: name -> (params, body)
    
    def push_scope(self):
        """Enter a new scope (e.g., function body)."""
        self.scopes.append({})
    
    def pop_scope(self):
        """Exit current scope."""
        if len(self.scopes) > 1:
            self.scopes.pop()
    
    def define(self, name: str, info: dict):
        """Define a symbol in the current scope."""
        self.scopes[-1][name] = info
    
    def lookup(self, name: str) -> dict:
        """Look up a symbol, searching from innermost to outermost scope."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None
    
    def lookup_function(self, name: str):
        """Look up a function definition."""
        return self.functions.get(name)
    
    def define_function(self, name: str, params: list, body):
        """Register a function definition."""
        self.functions[name] = (params, body)
    
    def is_defined(self, name: str) -> bool:
        """Check if symbol is defined."""
        return self.lookup(name) is not None
    
    def is_function_defined(self, name: str) -> bool:
        """Check if function is defined."""
        return name in self.functions
    
    def get_all_symbols(self):
        """Get all symbols in current scope."""
        return self.scopes[-1]
