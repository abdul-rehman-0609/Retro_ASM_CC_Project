"""
RetroASM - Code Generator (AST → .rasm Assembly)
CS4031 Compiler Construction Project

Converts AST into low-level .rasm assembly instructions.
Handles:
  - Register allocation (R0–R7)
  - Memory spilling
  - Label generation
  - Control flow code generation
  - Function call conventions

Member 2 Responsibility: Semantic Analysis + Code Generation (Daniyal Faisal)
"""

from dataclasses import dataclass, field
from ast_nodes import (
    Program, FunctionDef, VarDecl, Assign, IfStmt, LoopWhile,
    ReturnStmt, OutStmt, InStmt, HaltStmt, FuncCall, BinOp, Var, Num
)


class CompileError(Exception):
    """Exception raised during code generation."""
    pass


NUM_REGS = 8   # R0–R7
MEM_BASE = 0   # spill starts at address 0


@dataclass
class Instruction:
    """Represents a single assembly instruction."""
    op: str
    args: list = field(default_factory=list)
    comment: str = ''

    def __str__(self):
        parts = [self.op]
        if self.args:
            parts.append(', '.join(str(a) for a in self.args))
        s = '    ' + '  '.join(parts)
        if self.comment:
            s = s.ljust(30) + f'; {self.comment}'
        return s


@dataclass
class Label:
    """Represents a label in the assembly code."""
    name: str
    
    def __str__(self):
        return f'{self.name}:'


class Compiler:
    """Compiles AST into .rasm assembly instructions."""
    
    def __init__(self):
        self.instructions: list = []
        self.reg_map: dict[str, str] = {}      # var → register
        self.mem_map: dict[str, int] = {}      # var → memory address (spilled)
        self.free_regs: list[str] = [f'R{i}' for i in range(NUM_REGS)]
        self.next_mem = 0
        self.label_count = 0
        self.temp_count = 0
        self.func_params: dict[str, list] = {}  # func → [param names]

    # ── Label helpers ──

    def new_label(self, prefix='L') -> str:
        """Generate a unique label."""
        self.label_count += 1
        return f'{prefix}_{self.label_count}'

    def emit(self, op, *args, comment=''):
        """Emit an instruction."""
        self.instructions.append(Instruction(op, list(args), comment))

    def emit_label(self, name):
        """Emit a label."""
        self.instructions.append(Label(name))

    # ── Register allocation ──

    def alloc_reg(self, var=None) -> str:
        """Allocate a register. Spills to memory if necessary."""
        if self.free_regs:
            r = self.free_regs.pop(0)
            if var:
                self.reg_map[var] = r
            return r
        # Spill oldest register
        if not self.reg_map:
            raise CompileError("No registers available to spill")
        oldest_var, oldest_reg = next(iter(self.reg_map.items()))
        addr = self.next_mem
        self.next_mem += 1
        self.emit('STORE', oldest_reg, f'[{addr}]', comment=f'spill {oldest_var}')
        self.mem_map[oldest_var] = addr
        del self.reg_map[oldest_var]
        if var:
            self.reg_map[var] = oldest_reg
        return oldest_reg

    def free_reg(self, reg):
        """Free a register for reallocation."""
        if reg not in self.free_regs:
            self.free_regs.insert(0, reg)
            # Remove from reg_map
            self.reg_map = {k: v for k, v in self.reg_map.items() if v != reg}

    def var_reg(self, name) -> str:
        """Get or allocate register for a variable; reload from memory if spilled."""
        if name in self.reg_map:
            return self.reg_map[name]
        if name in self.mem_map:
            r = self.alloc_reg(name)
            self.emit('LOAD', r, f'[{self.mem_map[name]}]', comment=f'reload {name}')
            return r
        raise CompileError(f"Undefined variable '{name}'")

    def new_temp(self) -> tuple[str, str]:
        """Allocate a temporary register and return (register, temp_name)."""
        self.temp_count += 1
        tname = f'__tmp{self.temp_count}'
        return self.alloc_reg(tname), tname

    # ── Expression code gen → returns (register, is_temp) ──

    def compile_expr(self, node) -> tuple[str, bool]:
        """Compile an expression. Returns (register_holding_result, is_temporary)."""
        if isinstance(node, Num):
            r, tname = self.new_temp()
            self.emit('LOAD', r, f'#{node.value}', comment=f'imm {node.value}')
            return r, True

        if isinstance(node, Var):
            return self.var_reg(node.name), False

        if isinstance(node, FuncCall):
            # Push args into R0..Rn convention
            arg_regs = []
            for i, arg in enumerate(node.args):
                ar, at = self.compile_expr(arg)
                dest = f'R{i}'
                if ar != dest:
                    self.emit('LOAD', dest, ar, comment=f'arg{i}')
                if at:
                    self.free_reg(ar)
                arg_regs.append(dest)
            self.emit('CALL', node.name, comment=f'call {node.name}')
            # Return value in R0 by convention; move to temp
            r, tname = self.new_temp()
            self.emit('LOAD', r, 'R0', comment='return value')
            return r, True

        if isinstance(node, BinOp):
            op = node.op
            lr, lt = self.compile_expr(node.left)
            rr, rt = self.compile_expr(node.right)
            r, tname = self.new_temp()
            op_map = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV'}
            if op not in op_map:
                raise CompileError(f"Unknown op '{op}' in expression")
            self.emit(op_map[op], r, lr, rr, comment=f'{op}')
            if lt: self.free_reg(lr)
            if rt: self.free_reg(rr)
            return r, True

        raise CompileError(f"Unknown expression node: {type(node).__name__}")

    # ── Condition code gen → emits CMP + conditional jump ──

    def compile_cond_jump(self, cond: BinOp, true_label: str, false_label: str):
        """Compile a condition and emit appropriate jump instructions."""
        lr, lt = self.compile_expr(cond.left)
        rr, rt = self.compile_expr(cond.right)
        self.emit('CMP', lr, rr)
        if lt: self.free_reg(lr)
        if rt: self.free_reg(rr)
        jump_map = {
            '==': 'JEQ', '!=': 'JNE',
            '<':  'JLT', '>':  'JGT',
            '<=': 'JLE', '>=': 'JGE',
        }
        jop = jump_map.get(cond.op)
        if not jop:
            raise CompileError(f"Unknown comparison op '{cond.op}'")
        self.emit(jop, true_label)
        self.emit('JMP', false_label)

    # ── Statement code gen ──

    def compile_stmt(self, node):
        """Compile a statement."""
        if isinstance(node, VarDecl):
            r = self.alloc_reg(node.name)
            vr, vt = self.compile_expr(node.expr)
            if vr != r:
                self.emit('LOAD', r, vr, comment=f'{node.name} = ...')
            if vt:
                self.free_reg(vr)

        elif isinstance(node, Assign):
            vr, vt = self.compile_expr(node.expr)
            if node.name in self.reg_map:
                r = self.reg_map[node.name]
            elif node.name in self.mem_map:
                r = self.alloc_reg(node.name)
            else:
                r = self.alloc_reg(node.name)
            if vr != r:
                self.emit('LOAD', r, vr, comment=f'{node.name} = ...')
            if vt:
                self.free_reg(vr)

        elif isinstance(node, IfStmt):
            true_lbl = self.new_label('IF_TRUE')
            false_lbl = self.new_label('IF_FALSE')
            end_lbl = self.new_label('IF_END')
            self.compile_cond_jump(node.cond, true_lbl, false_lbl)
            self.emit_label(true_lbl)
            for s in node.then_body:
                self.compile_stmt(s)
            if node.else_body:
                self.emit('JMP', end_lbl)
            self.emit_label(false_lbl)
            for s in node.else_body:
                self.compile_stmt(s)
            if node.else_body:
                self.emit_label(end_lbl)

        elif isinstance(node, LoopWhile):
            start_lbl = self.new_label('LOOP_START')
            end_lbl = self.new_label('LOOP_END')
            self.emit_label(start_lbl)
            # Invert condition: jump to end if condition is FALSE
            body_lbl = self.new_label('LOOP_BODY')
            self.compile_cond_jump(node.cond, body_lbl, end_lbl)
            self.emit_label(body_lbl)
            for s in node.body:
                self.compile_stmt(s)
            self.emit('JMP', start_lbl)
            self.emit_label(end_lbl)

        elif isinstance(node, OutStmt):
            r, rt = self.compile_expr(node.expr)
            self.emit('OUT', r, comment='output')
            if rt:
                self.free_reg(r)

        elif isinstance(node, InStmt):
            r = self.alloc_reg(node.name)
            self.emit('IN', r, comment=f'input → {node.name}')

        elif isinstance(node, HaltStmt):
            self.emit('HALT')

        elif isinstance(node, ReturnStmt):
            r, rt = self.compile_expr(node.expr)
            if r != 'R0':
                self.emit('LOAD', 'R0', r, comment='return value')
            if rt:
                self.free_reg(r)
            self.emit('RET')

        elif isinstance(node, FuncCall):
            arg_regs = []
            for i, arg in enumerate(node.args):
                ar, at = self.compile_expr(arg)
                dest = f'R{i}'
                if ar != dest:
                    self.emit('LOAD', dest, ar, comment=f'arg{i}')
                if at:
                    self.free_reg(ar)
            self.emit('CALL', node.name, comment=f'call {node.name}')

        else:
            raise CompileError(f"Unknown statement: {type(node).__name__}")

    # ── Top-level compile ──

    def compile(self, program: Program) -> list:
        """Compile the entire program."""
        # Gather function names/params first
        for node in program.body:
            if isinstance(node, FunctionDef):
                self.func_params[node.name] = node.params

        # If there's a main function, emit CALL main + HALT at top
        has_main = any(isinstance(n, FunctionDef) and n.name == 'main' for n in program.body)
        if has_main:
            self.emit('CALL', 'main', comment='entry point')
            self.emit('HALT')

        for node in program.body:
            if isinstance(node, FunctionDef):
                self.compile_funcdef(node)
            else:
                self.compile_stmt(node)

        return self.instructions

    def compile_funcdef(self, node: FunctionDef):
        """Compile a function definition."""
        self.emit_label(node.name)
        # Save/restore reg state per function (simple approach: fresh scope)
        saved_reg_map = dict(self.reg_map)
        saved_mem_map = dict(self.mem_map)
        saved_free = list(self.free_regs)
        self.reg_map = {}
        self.mem_map = {}
        self.free_regs = [f'R{i}' for i in range(NUM_REGS)]

        # Bind params from R0, R1, ...
        for i, p in enumerate(node.params):
            self.reg_map[p] = f'R{i}'
            if f'R{i}' in self.free_regs:
                self.free_regs.remove(f'R{i}')

        for stmt in node.body:
            self.compile_stmt(stmt)

        # Implicit RET if no explicit return
        if not node.body or not isinstance(node.body[-1], ReturnStmt):
            self.emit('RET', comment=f'end {node.name}')

        self.reg_map = saved_reg_map
        self.mem_map = saved_mem_map
        self.free_regs = saved_free


def compile_to_rasm(program: Program) -> tuple[list, str]:
    """Compile AST to .rasm instructions and formatted string."""
    c = Compiler()
    instructions = c.compile(program)
    lines = [";; Compiled Output - Custom 8-bit Assembly (.rasm)", ""]
    for ins in instructions:
        lines.append(str(ins))
    return instructions, '\n'.join(lines)
