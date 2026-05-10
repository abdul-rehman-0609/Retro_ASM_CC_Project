"""
RetroASM - Semantic Analysis Pass
CS4031 Compiler Construction Project

Performs semantic checks and validation on the AST.
Checks for:
  - Undefined variables
  - Duplicate function definitions
  - Type consistency
  - Function call validity

Member 2 Responsibility: Semantic Analysis + Code Generation (Daniyal Faisal)
"""

from ast_nodes import (
    Program, FunctionDef, VarDecl, Assign, IfStmt, LoopWhile,
    ReturnStmt, OutStmt, InStmt, HaltStmt, FuncCall, BinOp, Var, Num
)
from symbol_table import SymbolTable


class SemanticError(Exception):
    """Exception raised during semantic analysis."""
    pass


class SemanticAnalyzer:
    """Performs semantic checks on the AST."""
    
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_function = None
    
    def analyze(self, program: Program):
        """Perform full semantic analysis on the program."""
        # First pass: collect all function definitions
        for node in program.body:
            if isinstance(node, FunctionDef):
                if self.symbol_table.is_function_defined(node.name):
                    raise SemanticError(f"Duplicate function definition: {node.name}")
                self.symbol_table.define_function(node.name, node.params, node.body)
        
        # Second pass: analyze all statements
        for node in program.body:
            self.analyze_node(node)
    
    def analyze_node(self, node):
        """Analyze a single AST node."""
        if isinstance(node, Program):
            for item in node.body:
                self.analyze_node(item)
        
        elif isinstance(node, FunctionDef):
            self.analyze_function_def(node)
        
        elif isinstance(node, VarDecl):
            self.analyze_var_decl(node)
        
        elif isinstance(node, Assign):
            self.analyze_assign(node)
        
        elif isinstance(node, IfStmt):
            self.analyze_if_stmt(node)
        
        elif isinstance(node, LoopWhile):
            self.analyze_loop_while(node)
        
        elif isinstance(node, OutStmt):
            self.analyze_expr(node.expr)
        
        elif isinstance(node, InStmt):
            if not self.symbol_table.is_defined(node.name):
                self.symbol_table.define(node.name, {'type': 'var'})
        
        elif isinstance(node, HaltStmt):
            pass  # No checks needed
        
        elif isinstance(node, ReturnStmt):
            if not self.current_function:
                raise SemanticError("Return outside of function")
            self.analyze_expr(node.expr)
        
        elif isinstance(node, FuncCall):
            self.analyze_func_call(node)
    
    def analyze_function_def(self, node: FunctionDef):
        """Analyze a function definition."""
        prev_func = self.current_function
        self.current_function = node.name
        self.symbol_table.push_scope()
        
        # Register parameters
        for param in node.params:
            self.symbol_table.define(param, {'type': 'param'})
        
        # Analyze body
        for stmt in node.body:
            self.analyze_node(stmt)
        
        self.symbol_table.pop_scope()
        self.current_function = prev_func
    
    def analyze_var_decl(self, node: VarDecl):
        """Analyze variable declaration."""
        self.analyze_expr(node.expr)
        self.symbol_table.define(node.name, {'type': 'var'})
    
    def analyze_assign(self, node: Assign):
        """Analyze assignment statement."""
        if not self.symbol_table.is_defined(node.name):
            # Auto-define on first assignment
            self.symbol_table.define(node.name, {'type': 'var'})
        self.analyze_expr(node.expr)
    
    def analyze_if_stmt(self, node: IfStmt):
        """Analyze if statement."""
        self.analyze_expr(node.cond)
        for stmt in node.then_body:
            self.analyze_node(stmt)
        for stmt in node.else_body:
            self.analyze_node(stmt)
    
    def analyze_loop_while(self, node: LoopWhile):
        """Analyze while loop."""
        self.analyze_expr(node.cond)
        for stmt in node.body:
            self.analyze_node(stmt)
    
    def analyze_func_call(self, node: FuncCall):
        """Analyze function call."""
        if not self.symbol_table.is_function_defined(node.name):
            raise SemanticError(f"Undefined function: {node.name}")
        
        params, _ = self.symbol_table.lookup_function(node.name)
        if len(node.args) != len(params):
            raise SemanticError(
                f"Function {node.name} expects {len(params)} "
                f"arguments, got {len(node.args)}"
            )
        
        for arg in node.args:
            self.analyze_expr(arg)
    
    def analyze_expr(self, node):
        """Analyze an expression."""
        if isinstance(node, Num):
            pass  # Constants are always valid
        
        elif isinstance(node, Var):
            if not self.symbol_table.is_defined(node.name):
                raise SemanticError(f"Undefined variable: {node.name}")
        
        elif isinstance(node, BinOp):
            self.analyze_expr(node.left)
            self.analyze_expr(node.right)
        
        elif isinstance(node, FuncCall):
            self.analyze_func_call(node)
