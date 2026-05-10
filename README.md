# RetroASM - Compiler Construction Project

**FAST Karachi | CS4031 Compiler Construction**

A complete **compiler + CPU simulator** for a custom 8-bit retro assembly language.

---

## 📋 Team Structure & Responsibilities

### **Member 1: Lexer/Parser Lead**

**Muhammad Abdul Rehman**

**Owns:**

- `tokens.py` - Token definitions (TokenType, KEYWORDS, Token class)
- `ast_nodes.py` - AST node classes (Program, FunctionDef, VarDecl, etc.)
- `lexer.py` - Lexical analyzer (source → tokens)
- `parser.py` - Recursive descent parser (tokens → AST)

**Responsibilities:**

- Tokenize RetroASM source code
- Build Abstract Syntax Tree (AST)
- Handle syntax errors and recovery
- Support all language constructs:
  - Variable declarations (`let x = 5`)
  - Arithmetic expressions (`a + b * c`)
  - Function definitions (`def foo(x, y): ... end`)
  - Control flow (`if`, `loop while`)
  - I/O statements (`out`, `in`)

**Key Methods:**

```python
lexer = Lexer(source_code)
tokens = lexer.tokenize()

parser = Parser(tokens)
ast = parser.parse()  # → Program object
```

---

### **Member 2: Semantic Analysis & Code Generation**

**Daniyal Faisal**

**Owns:**

- `symbol_table.py` - Symbol table for variable/function tracking
- `semantic.py` - Semantic analysis (validate AST)
- `codegen.py` - Code generator (AST → .rasm assembly)

**Responsibilities:**

- Validate AST (undeclared variables, duplicate definitions)
- Manage symbol scopes and definitions
- Generate low-level assembly:
  - Register allocation (R0–R7)
  - Memory spilling to addresses
  - Label generation for jumps
  - Function call conventions
- Compile all statement types:
  - Loops → label + conditional jumps
  - If/else → jumps
  - Function calls → CALL/RET with args in R0..Rn
  - Arithmetic → ADD/SUB/MUL/DIV

**Key Methods:**

```python
analyzer = SemanticAnalyzer()
analyzer.analyze(ast)  # Validates AST

instructions, assembly_str = compile_to_rasm(ast)
```

**Example Compilation:**

```retroasm
// Input: let x = 5 + 3
// Output:
    LOAD R0, #5
    LOAD R1, #3
    ADD R0, R0, R1
    ; R0 holds result
```

---

### **Member 3: CPU Simulator & Execution Engine**

**Rafay Khan**

**Owns:**

- `memory.py` - Memory management (256-byte array)
- `cpu.py` - CPU simulator (instruction execution)
- `executor.py` - Execution engine (full pipeline integration)

**Responsibilities:**

- Implement CPU with:
  - 8 general-purpose registers (R0–R7)
  - 256-byte addressable memory
  - Program counter and call stack
  - Condition flags (EQ, LT, GT)
- Execute all 16 opcodes:
  - Data: `LOAD`, `STORE`
  - Arithmetic: `ADD`, `SUB`, `MUL`, `DIV`
  - Control: `CMP`, `JMP`, `JEQ`, `JNE`, `JLT`, `JGT`, `JLE`, `JGE`
  - Functions: `CALL`, `RET`
  - I/O: `OUT`, `IN`
  - Meta: `HALT`
- Provide execution interface with optional tracing
- Handle input/output from user

**Key Methods:**

```python
executor = RetroASMExecutor(verbose=True)
output = executor.execute(source_code, input_values=[])

# Or lower-level:
cpu = CPU(instructions, verbose=False)
output = cpu.run(input_values=[])
```

---

## 📁 File Organization

```
RetroASM_Project/
├── tokens.py              # ← Member 1: Token types
├── ast_nodes.py           # ← Member 1: AST definitions
├── lexer.py               # ← Member 1: Lexer implementation
├── parser.py              # ← Member 1: Parser implementation
│
├── symbol_table.py        # ← Member 2: Symbol tracking
├── semantic.py            # ← Member 2: Semantic checks
├── codegen.py             # ← Member 2: Code generator
│
├── memory.py              # ← Member 3: Memory manager
├── cpu.py                 # ← Member 3: CPU simulator
├── executor.py            # ← Member 3: Execution engine
│
├── main.py                # ← Shared: Entry point + examples
├── requirements.txt       # Python dependencies
├── README.md              # This file
└── docs/
    └── ISA.md            # Instruction Set Architecture
```

---

## 🔄 Compilation Pipeline

```
RetroASM Source Code
        ↓
    [LEXER] (Member 1)
    Tokens (Token stream)
        ↓
    [PARSER] (Member 1)
    AST (Abstract Syntax Tree)
        ↓
    [SEMANTIC ANALYZER] (Member 2)
    Validated AST (symbol table populated)
        ↓
    [CODE GENERATOR] (Member 2)
    .rasm Instructions (assembly code)
        ↓
    [CPU SIMULATOR] (Member 3)
    Execution Trace
        ↓
    Output & Register State
```

---

## 🎯 Quick Start

### Run All Examples

```bash
python main.py --cli
```

### Run Specific File

```bash
python main.py --file program.retro
```

### Example Program

```retroasm
// RetroASM - Count down from 5, sum, and output
def main:
    let counter = 5
    let result  = 0

    loop while counter > 0:
        result  = result + counter
        counter = counter - 1
    end

    out result
    halt
end
```

**Output:** `15` (5+4+3+2+1)

---

## 📚 Language Syntax

### Variables

```retroasm
let x = 10           // Declaration with initialization
x = x + 5            // Assignment
```

### Functions

```retroasm
def add(a, b):
    return a + b
end

def main:
    let result = add(3, 4)
    out result
    halt
end
```

### Control Flow

```retroasm
// If/Else
if x > 5:
    out 1
else:
    out 0
end

// Loops
loop while x > 0:
    x = x - 1
end
```

### I/O

```retroasm
in x          // Read input into x
out x         // Output value of x
```

### Arithmetic

```retroasm
let a = 2 + 3 * 4    // Precedence: * before +
let b = (2 + 3) * 4
```

---

## 🔧 Instruction Set (16 Opcodes)

| Opcode | Syntax                    | Description              |
| ------ | ------------------------- | ------------------------ |
| LOAD   | `LOAD Rd, #imm/Rs/[addr]` | Load value into register |
| STORE  | `STORE Rs, [addr]`        | Store register to memory |
| ADD    | `ADD Rd, Rs1, Rs2/#imm`   | Addition                 |
| SUB    | `SUB Rd, Rs1, Rs2/#imm`   | Subtraction              |
| MUL    | `MUL Rd, Rs1, Rs2/#imm`   | Multiplication           |
| DIV    | `DIV Rd, Rs1, Rs2/#imm`   | Integer division         |
| CMP    | `CMP Rs1, Rs2/#imm`       | Compare (sets flags)     |
| JMP    | `JMP label`               | Unconditional jump       |
| JEQ    | `JEQ label`               | Jump if equal            |
| JNE    | `JNE label`               | Jump if not equal        |
| JLT    | `JLT label`               | Jump if less than        |
| JGT    | `JGT label`               | Jump if greater than     |
| JLE    | `JLE label`               | Jump if less or equal    |
| JGE    | `JGE label`               | Jump if greater or equal |
| CALL   | `CALL label`              | Function call            |
| RET    | `RET`                     | Return from function     |
| OUT    | `OUT Rs`                  | Output register          |
| IN     | `IN Rd`                   | Input to register        |
| HALT   | `HALT`                    | Stop execution           |

---

## 🧠 Architecture

- **Registers:** 8 × 8-bit (R0–R7)
- **Memory:** 256 bytes (addresses 0–255)
- **Stack:** Call stack for function returns
- **Flags:** EQ (equal), LT (less than), GT (greater than)
- **I/O:** Console input/output

---

## ✅ Testing

Example programs included:

1. **Countdown & Sum** - Loops and arithmetic
2. **Fibonacci** - Complex loops and variable tracking
3. **Function: square(n)** - Function definitions and calls
4. **If/Else** - Conditional branches

Run with:

```bash
python main.py --cli
```

---

## 🎓 Learning Outcomes

This project covers all phases of compiler design:

✅ **Lexical Analysis** - Tokenization and lexeme classification  
✅ **Syntax Analysis** - Grammar and AST construction  
✅ **Semantic Analysis** - Symbol table and validation  
✅ **Code Generation** - Intermediate code (assembly) generation  
✅ **Execution** - Runtime environment and instruction execution

---

## 📝 Notes for Team Members

### For Member 1 (Lexer/Parser)

- Focus on **correct parsing** of all language constructs
- Generate clean, well-structured AST
- Handle error cases gracefully
- Your output (AST) must match the classes in `ast_nodes.py`

### For Member 2 (Semantic/CodeGen)

- Use Member 1's AST as input
- Build a robust **symbol table** for scoping
- Generate **correct assembly** that Member 3 can execute
- Test with simple expressions before loops/functions
- Use `print()` to debug instruction generation

### For Member 3 (CPU/Executor)

- Implement each **opcode correctly**
- Support function calls with proper register conventions (args in R0..Rn, return in R0)
- Provide **useful execution traces** for debugging
- Test each instruction type independently first

### Integration Checkpoints

1. **Lexer ↔ Parser:** AST structure matches `ast_nodes.py`
2. **Parser ↔ CodeGen:** AST input format is understood
3. **CodeGen ↔ CPU:** Instruction format matches `codegen.Instruction`
4. **Full Pipeline:** `main.py` runs all examples successfully

---

## 🚀 Future Enhancements

- [ ] GUI editor with live compilation
- [ ] Optimization passes (constant folding, dead code elimination)
- [ ] More complex data structures (arrays)
- [ ] Recursion with proper stack frame handling
- [ ] Debug breakpoints and stepping

---

**Team:** Muhammad Abdul Rehman, Daniyal Faisal, Rafay Khan  
**Course:** CS4031 Compiler Construction  
**Institution:** FAST Karachi  
**Date:** 2024
