# RetroASM - Team Development Guidelines

## Overview

This document explains how each team member should approach their work on the modular RetroASM compiler.

---

## Member 1: Lexer & Parser Lead

**Muhammad Abdul Rehman**

### Your Module Responsibilities

You own the **frontend** of the compiler:

- `tokens.py` - Token definitions
- `ast_nodes.py` - AST node classes
- `lexer.py` - Lexical analyzer
- `parser.py` - Syntax analyzer

### What You Need to Know

Your job is to convert **text input** into a structured **Abstract Syntax Tree (AST)**.

```
"let x = 5"  →  [LEXER]  →  [PARSER]  →  AST
```

### Key Methods to Implement

**In `lexer.py`:**

```python
lexer = Lexer("let x = 5")
tokens = lexer.tokenize()  # Returns list of Token objects
```

**In `parser.py`:**

```python
parser = Parser(tokens)
ast = parser.parse()  # Returns Program object
```

### Testing Your Code

Test just the frontend:

```python
from lexer import Lexer
from parser import Parser

source = "def add(a, b): return a + b end"
lexer = Lexer(source)
tokens = lexer.tokenize()
parser = Parser(tokens)
ast = parser.parse()
print(ast)  # Should show parsed AST structure
```

### What Your Output Should Look Like

After parsing, the AST should contain:

- `Program` object with a list of statements/functions
- `FunctionDef` objects for functions
- `VarDecl` for variable declarations
- `Assign` for assignments
- `IfStmt`, `LoopWhile` for control flow
- `BinOp` for expressions
- etc.

### Don't Worry About

- ❌ How the AST gets compiled to assembly
- ❌ How the CPU executes instructions
- ❌ Symbol table management
- ❌ Type checking beyond syntax

### Interface Contract

**Input to your module:** Raw source code (string)

**Output from your module:** `Program` object (from `ast_nodes.py`)

**Who uses your output:** Member 2 (Semantic Analyzer)

### Common Errors to Handle

- Undefined keywords
- Mismatched parentheses/brackets
- Invalid operator sequences
- Unexpected end-of-file

---

## Member 2: Semantic Analysis & Code Generation

**Daniyal Faisal**

### Your Module Responsibilities

You own the **backend compiler**:

- `symbol_table.py` - Symbol tracking
- `semantic.py` - Semantic validation
- `codegen.py` - Assembly code generation

### What You Need to Know

Your job is to validate the AST and convert it to **low-level assembly**.

```
AST  →  [SEMANTIC CHECK]  →  [CODE GENERATOR]  →  Assembly
```

### Key Classes to Implement

**In `semantic.py`:**

```python
analyzer = SemanticAnalyzer()
analyzer.analyze(ast)  # Validates AST, raises SemanticError if invalid
```

**In `codegen.py`:**

```python
instructions, asm_str = compile_to_rasm(ast)
# Returns: (list of Instruction objects, formatted assembly string)
```

### Testing Your Code

Test just the backend:

```python
from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from codegen import compile_to_rasm

source = "def main: out 42 halt end"
lexer = Lexer(source)
tokens = lexer.tokenize()
parser = Parser(tokens)
ast = parser.parse()

analyzer = SemanticAnalyzer()
analyzer.analyze(ast)  # Should not raise error

instructions, asm = compile_to_rasm(ast)
print(asm)  # Should show assembly code
```

### What Your Output Should Look Like

Your assembly should contain:

- `LOAD R0, #5` - Load immediate values
- `ADD R0, R1, R2` - Arithmetic
- `JEQ label` - Conditional jumps
- `CALL main` - Function calls
- `OUT R0` - Output
- `HALT` - Stop execution

### Important: Register Allocation

You must allocate registers (R0–R7) smartly:

- Use `alloc_reg(var_name)` to get a register for a variable
- Use `free_reg(reg)` to free unused registers
- Implement **memory spilling** when all registers are full
  - Spill to memory addresses (0, 1, 2, ...)
  - Reload when needed

### Don't Worry About

- ❌ Tokenization
- ❌ Parsing
- ❌ How instructions execute
- ❌ CPU implementation

### Interface Contract

**Input to your module:** `Program` AST object (from Member 1)

**Output from your module:** `Instruction` objects + assembly string

**Who uses your output:** Member 3 (CPU Simulator)

### Semantic Checks Required

1. ✓ Undefined variable detection
2. ✓ Duplicate function definitions
3. ✓ Function call argument count validation
4. ✓ Return statement outside of function detection
5. ✓ Proper scope handling

---

## Member 3: CPU Simulator & Execution Engine

**Rafay Khan**

### Your Module Responsibilities

You own the **runtime**:

- `memory.py` - Memory management
- `cpu.py` - CPU instruction execution
- `executor.py` - Full pipeline integration

### What You Need to Know

Your job is to **execute assembly instructions** and produce output.

```
Assembly  →  [CPU SIMULATOR]  →  Execution Trace + Output
```

### Key Classes to Implement

**In `cpu.py`:**

```python
cpu = CPU(instructions, verbose=True)
output = cpu.run(input_values=[])  # Returns list of output values
```

**In `executor.py`:**

```python
executor = RetroASMExecutor(verbose=True)
output = executor.execute(source_code, input_values=[])  # Full pipeline
```

### CPU Architecture

You implement:

- **8 registers:** R0, R1, R2, R3, R4, R5, R6, R7 (each 8-bit)
- **Memory:** 256 bytes (addresses 0–255)
- **Call stack:** For function return addresses
- **Flags:** EQ (equal), LT (less than), GT (greater than)
- **Program counter:** Current instruction
- **I/O:** Standard input/output

### Instructions You Must Support (16 total)

**Data:**

- `LOAD Rd, #imm/Rs/[addr]` - Load into register
- `STORE Rs, [addr]` - Store to memory

**Arithmetic:**

- `ADD/SUB/MUL/DIV Rd, Rs1, Rs2/#imm` - Basic math

**Control:**

- `CMP Rs1, Rs2/#imm` - Compare and set flags
- `JMP label` - Unconditional jump
- `JEQ/JNE/JLT/JGT/JLE/JGE label` - Conditional jumps
- `CALL label` - Function call
- `RET` - Return from function

**I/O:**

- `OUT Rs` - Output register value
- `IN Rd` - Input value to register

**Meta:**

- `HALT` - Stop execution

### Testing Your Code

Test just the CPU:

```python
from codegen import Instruction, Label
from cpu import CPU

# Manually create instructions
instructions = [
    Instruction('LOAD', ['R0', '#5']),
    Instruction('LOAD', ['R1', '#3']),
    Instruction('ADD', ['R0', 'R0', 'R1']),
    Instruction('OUT', ['R0']),
    Instruction('HALT', []),
]

cpu = CPU(instructions, verbose=True)
output = cpu.run()
print(output)  # Should print: [8]
```

### Execution Trace

When `verbose=True`, print:

```
Step | Instruction      | Registers                 | Flags
-----|------------------|---------------------------|-------
 [1] | LOAD R0, #5     | R0=5 R1=0 ... R7=0        | EQ=0 LT=0 GT=0
 [2] | ADD R0, R0, R1  | R0=8 R1=3 ... R7=0        | EQ=0 LT=0 GT=0
 [3] | OUT R0          | R0=8 R1=3 ... R7=0        | EQ=0 LT=0 GT=0
```

### Important: Function Call Convention

When executing `CALL label`:

1. Push return address onto call stack
2. Jump to label

When executing `RET`:

1. Pop return address from call stack
2. Jump to that address

Arguments are passed in R0, R1, R2, etc.
Return value is in R0 by convention.

### Don't Worry About

- ❌ Parsing or tokenization
- ❌ Semantic validation
- ❌ Code generation
- ❌ Optimization

### Interface Contract

**Input to your module:** `Instruction` objects (from Member 2)

**Output from your module:** List of output values + execution trace

**Your role:** Make the program run!

### Error Handling

Detect and report:

1. ✓ Division by zero
2. ✓ Memory access out of bounds
3. ✓ RET with empty call stack
4. ✓ Unknown opcodes

---

## How to Work Together

### Phase 1: Independent Development (Days 1-2)

Each member works independently on their module:

- Member 1: Create lexer, parser, AST nodes
- Member 2: Create symbol table, semantic analyzer, code generator
- Member 3: Create memory, CPU, executor

**Integration happens at these points:**

- Member 1 → Member 2: AST nodes must match `ast_nodes.py`
- Member 2 → Member 3: Instructions must match `codegen.Instruction` format
- Member 3 → Main: Executor must work with pipeline

### Phase 2: Integration Testing (Day 3)

Run the full pipeline:

```python
from executor import RetroASMExecutor

executor = RetroASMExecutor(verbose=True)
output = executor.execute(source_code)
```

Test with example programs (in `main.py`).

### Phase 3: Debugging (Day 4+)

If something doesn't work:

1. **Lexer/Parser issue?** Print tokens and AST
2. **Semantic/CodeGen issue?** Check generated assembly
3. **CPU issue?** Check execution trace with verbose=True

---

## Communication & Interfaces

### Critical Interfaces (DO NOT CHANGE)

**Token class** (must match this):

```python
Token(type='NUMBER', value=42, line=1)
```

**AST node** (example):

```python
BinOp(op='+', left=Num(5), right=Num(3))
```

**Instruction** (must match this):

```python
Instruction(op='LOAD', args=['R0', '#5'], comment='imm 5')
```

### Between Members - Coordinate

If you need to change an interface, **talk to the other members first**!

---

## Testing Checklist

### Member 1 Checklist

- [ ] Lexer tokenizes keywords
- [ ] Lexer tokenizes numbers
- [ ] Lexer handles identifiers
- [ ] Parser builds Program
- [ ] Parser builds FunctionDef
- [ ] Parser builds expressions with correct precedence
- [ ] Parser handles if/else
- [ ] Parser handles loops

### Member 2 Checklist

- [ ] Semantic analyzer detects undefined variables
- [ ] Semantic analyzer detects duplicate functions
- [ ] Code generator creates valid instructions
- [ ] Arithmetic expressions compile correctly
- [ ] Function calls generate CALL/RET
- [ ] Loops generate labels and jumps
- [ ] If/else generates correct jumps
- [ ] Register allocation works

### Member 3 Checklist

- [ ] CPU executes LOAD
- [ ] CPU executes ADD/SUB/MUL/DIV
- [ ] CPU executes CMP and sets flags
- [ ] CPU executes JMP
- [ ] CPU executes conditional jumps (JEQ, JLT, etc.)
- [ ] CPU executes CALL/RET with call stack
- [ ] CPU executes OUT
- [ ] CPU execution trace is accurate

---

## Common Pitfalls

### Member 1

- ❌ Forgetting to handle all keywords
- ❌ Wrong operator precedence
- ❌ Not handling edge cases (empty program, etc.)

### Member 2

- ❌ Not handling all statement types
- ❌ Incorrect register allocation
- ❌ Missing labels for jumps

### Member 3

- ❌ Off-by-one errors in PC
- ❌ Not handling 8-bit overflow
- ❌ Incorrect condition flag logic

---

## Final Notes

- **Ask questions early** - Don't struggle alone
- **Test frequently** - Test each module independently
- **Use print statements** - Add debug output
- **Follow the examples** - Look at how main.py uses your code
- **Check README.md** - Complete documentation is there

Good luck! 🚀
