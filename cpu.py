"""
RetroASM - CPU Simulator (8-bit Retro CPU)
CS4031 Compiler Construction Project

Custom 16-opcode CPU simulator with:
  - 8 general-purpose registers (R0–R7)
  - 256-byte memory
  - Call stack for function returns
  - Condition flags (EQ, LT, GT)

Instruction Set:
  LOAD Rd, #imm / Rs / [addr]
  STORE Rd, [addr]
  ADD Rd, Rs1, Rs2/#imm
  SUB Rd, Rs1, Rs2/#imm
  MUL Rd, Rs1, Rs2/#imm
  DIV Rd, Rs1, Rs2/#imm
  CMP Rs1, Rs2/#imm
  JMP label
  JEQ/JNE/JLT/JGT/JLE/JGE label
  CALL label
  RET
  OUT Rs
  IN Rd
  HALT

Member 3 Responsibility: CPU Simulator + Execution Engine (Rafay Khan)
"""

from memory import Memory, MemoryError
from codegen import Instruction, Label


class CPUError(Exception):
    """Exception raised during CPU execution."""
    pass


class CPU:
    """8-bit CPU simulator with 16 opcodes."""
    
    def __init__(self, instructions: list, verbose=True):
        self.instructions = instructions
        self.verbose = verbose
        self.regs = {f'R{i}': 0 for i in range(8)}
        self.memory = Memory()
        self.call_stack: list[int] = []
        self.flag_eq = False
        self.flag_lt = False
        self.flag_gt = False
        self.output: list[int] = []
        self.halted = False
        self.step_count = 0

        # Build label → instruction-index map
        self.label_map: dict[str, int] = {}
        self.exec_list = []  # only Instruction objects, not Labels
        self._build_exec_list()

    def _build_exec_list(self):
        """Build list of executable instructions and label map."""
        pending_labels = []
        for item in self.instructions:
            if isinstance(item, Label):
                pending_labels.append(item.name)
            else:
                idx = len(self.exec_list)
                for lbl in pending_labels:
                    self.label_map[lbl] = idx
                pending_labels.clear()
                self.exec_list.append(item)

    def _reg(self, s: str) -> int:
        """Get register value."""
        if s.startswith('R') and s[1:].isdigit():
            return self.regs[s]
        raise CPUError(f"Unknown register '{s}'")

    def _val(self, s: str) -> int:
        """Resolve a value (immediate, register, or memory)."""
        s = str(s)
        if s.startswith('#'):
            return int(s[1:]) & 0xFF
        if s.startswith('[') and s.endswith(']'):
            addr = int(s[1:-1])
            return self.memory.read(addr)
        if s.startswith('R'):
            return self._reg(s)
        try:
            return int(s) & 0xFF
        except ValueError:
            raise CPUError(f"Cannot resolve value '{s}'")

    def _set(self, reg: str, val: int):
        """Set register value (8-bit)."""
        self.regs[reg] = val & 0xFF

    def _mem_addr(self, s: str) -> int:
        """Extract memory address from [addr] notation."""
        s = str(s)
        if s.startswith('[') and s.endswith(']'):
            return int(s[1:-1])
        raise CPUError(f"Expected memory address, got '{s}'")

    def print_state(self, ins: Instruction):
        """Print current CPU state for execution trace."""
        regs_str = '  '.join(f'{k}={v:3d}' for k, v in self.regs.items())
        flags = f'EQ={int(self.flag_eq)} LT={int(self.flag_lt)} GT={int(self.flag_gt)}'
        print(f"  [{self.step_count:4d}] {str(ins).strip():<35}  | {regs_str}  | {flags}")

    def snapshot(self) -> dict:
        """Capture current CPU state."""
        return {
            'registers': dict(self.regs),
            'memory': list(self.memory.data),
            'flags': {
                'eq': self.flag_eq,
                'lt': self.flag_lt,
                'gt': self.flag_gt,
            },
            'output': list(self.output),
            'step_count': self.step_count,
            'halted': self.halted,
        }

    def run(self, input_values: list[int] = None, step_callback=None, step_delay: float = 0.0):
        """Execute the program."""
        if input_values is None:
            input_values = []
        input_iter = iter(input_values)
        pc = 0

        if self.verbose:
            print("\n" + "="*90)
            print("  CPU EXECUTION TRACE")
            print("="*90)
            header = f"  {'Step':>5}  {'Instruction':<35}  {'Registers':<50}  Flags"
            print(header)
            print("-"*90)

        while pc < len(self.exec_list) and not self.halted:
            ins = self.exec_list[pc]
            self.step_count += 1
            args = ins.args
            op = ins.op

            if self.verbose:
                self.print_state(ins)

            # Execute instruction
            if op == 'LOAD':
                rd, src = args[0], args[1]
                self._set(rd, self._val(src))
                pc += 1

            elif op == 'STORE':
                rs, addr = args[0], args[1]
                self.memory.write(self._mem_addr(addr), self._reg(rs))
                pc += 1

            elif op == 'ADD':
                rd, rs1, rs2 = args
                self._set(rd, self._val(rs1) + self._val(rs2))
                pc += 1

            elif op == 'SUB':
                rd, rs1, rs2 = args
                self._set(rd, self._val(rs1) - self._val(rs2))
                pc += 1

            elif op == 'MUL':
                rd, rs1, rs2 = args
                self._set(rd, self._val(rs1) * self._val(rs2))
                pc += 1

            elif op == 'DIV':
                rd, rs1, rs2 = args
                divisor = self._val(rs2)
                if divisor == 0:
                    raise CPUError("Division by zero")
                self._set(rd, self._val(rs1) // divisor)
                pc += 1

            elif op == 'CMP':
                a, b = self._val(args[0]), self._val(args[1])
                self.flag_eq = (a == b)
                self.flag_lt = (a < b)
                self.flag_gt = (a > b)
                pc += 1

            elif op == 'JMP':
                pc = self.label_map[args[0]]

            elif op == 'JEQ':
                pc = self.label_map[args[0]] if self.flag_eq else pc + 1

            elif op == 'JNE':
                pc = self.label_map[args[0]] if not self.flag_eq else pc + 1

            elif op == 'JLT':
                pc = self.label_map[args[0]] if self.flag_lt else pc + 1

            elif op == 'JGT':
                pc = self.label_map[args[0]] if self.flag_gt else pc + 1

            elif op == 'JLE':
                pc = self.label_map[args[0]] if (self.flag_lt or self.flag_eq) else pc + 1

            elif op == 'JGE':
                pc = self.label_map[args[0]] if (self.flag_gt or self.flag_eq) else pc + 1

            elif op == 'CALL':
                self.call_stack.append(pc + 1)
                pc = self.label_map[args[0]]

            elif op == 'RET':
                if not self.call_stack:
                    raise CPUError("RET with empty call stack")
                pc = self.call_stack.pop()

            elif op == 'OUT':
                val = self._val(args[0])
                self.output.append(val)
                if self.verbose:
                    print(f"\n  *** OUTPUT: {val} ***\n")
                pc += 1

            elif op == 'IN':
                try:
                    val = next(input_iter)
                except StopIteration:
                    val = int(input("  [CPU IN] Enter value: "))
                self._set(args[0], val)
                pc += 1

            elif op == 'HALT':
                self.halted = True

            else:
                raise CPUError(f"Unknown opcode '{op}'")

            if step_callback is not None:
                step_callback(self, ins, pc)

            if step_delay:
                import time
                time.sleep(step_delay)

        if self.verbose:
            print("-"*90)
            print(f"\n  Final Register State:")
            for k, v in self.regs.items():
                print(f"    {k} = {v}")
            print(f"\n  Memory (non-zero):")
            non_zero = self.memory.dump()
            if non_zero:
                for addr, val in non_zero:
                    print(f"    [{addr:03d}] = {val}")
            else:
                print("    (all zero)")
            print(f"\n  Output values: {self.output}")
            print(f"  Steps executed: {self.step_count}")
            print("="*90)

        return self.output
