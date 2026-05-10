"""
RetroASM - Execution Engine (Integration)
CS4031 Compiler Construction Project

High-level interface to execute RetroASM programs.
Coordinates the full pipeline:
  1. Lexer (source → tokens)
  2. Parser (tokens → AST)
  3. Semantic Analysis (validate AST)
  4. Code Generator (AST → .rasm assembly)
  5. CPU Simulator (execute .rasm)

Member 3 Responsibility: CPU Simulator + Execution Engine (Rafay Khan)
"""

from lexer import Lexer, LexerError
from parser import Parser, ParseError
from semantic import SemanticAnalyzer, SemanticError
from codegen import compile_to_rasm, CompileError
from cpu import CPU, CPUError


class ExecutionError(Exception):
    """Exception raised during execution."""
    pass


class RetroASMExecutor:
    """Complete execution pipeline for RetroASM programs."""
    
    def __init__(self, verbose=True):
        self.verbose = verbose
        self.source = None
        self.tokens = None
        self.ast = None
        self.instructions = None
        self.assembly_text = None
        self.cpu = None
        self.output = None
    
    def execute(self, source: str, input_values: list[int] = None) -> list[int]:
        """Execute a RetroASM program from source code."""
        try:
            self.source = source
            
            # Phase 1: Lexical Analysis
            if self.verbose:
                print("Phase 1: Lexical Analysis...")
            lexer = Lexer(source)
            self.tokens = lexer.tokenize()
            
            # Phase 2: Syntax Analysis
            if self.verbose:
                print("Phase 2: Syntax Analysis...")
            parser = Parser(self.tokens)
            self.ast = parser.parse()
            
            # Phase 3: Semantic Analysis
            if self.verbose:
                print("Phase 3: Semantic Analysis...")
            analyzer = SemanticAnalyzer()
            analyzer.analyze(self.ast)
            
            # Phase 4: Code Generation
            if self.verbose:
                print("Phase 4: Code Generation...")
            self.instructions, self.assembly_text = compile_to_rasm(self.ast)
            
            # Phase 5: Execution
            if self.verbose:
                print("Phase 5: Execution...")
            self.cpu = CPU(self.instructions, verbose=self.verbose)
            self.output = self.cpu.run(input_values or [])
            
            return self.output
        
        except LexerError as e:
            raise ExecutionError(f"Lexer error: {e}")
        except ParseError as e:
            raise ExecutionError(f"Parser error: {e}")
        except SemanticError as e:
            raise ExecutionError(f"Semantic error: {e}")
        except CompileError as e:
            raise ExecutionError(f"Code generation error: {e}")
        except CPUError as e:
            raise ExecutionError(f"CPU error: {e}")
    
    def get_assembly(self) -> str:
        """Get the compiled assembly code."""
        return self.assembly_text or ""
    
    def get_cpu_state(self) -> dict:
        """Get final CPU state."""
        return self.cpu.snapshot() if self.cpu else None
