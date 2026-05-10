"""
RetroASM - Main Entry Point
CS4031 Compiler Construction Project

Complete compiler + CPU simulator pipeline.

Usage (CLI):
  python main.py --cli              # Run all example programs
  python main.py --file <path>      # Run a single source file
  python main.py --gui              # Launch GUI

Instruction Set (16 opcodes):
  LOAD Rd, #imm / Rs / [addr]       - Load immediate, register, or memory
  STORE Rd, [addr]                  - Store register to memory
  ADD/SUB/MUL/DIV Rd, Rs1, Rs2/#imm - Arithmetic operations
  CMP Rs1, Rs2/#imm                 - Compare (sets flags)
  JMP label                         - Unconditional jump
  JEQ/JNE/JLT/JGT/JLE/JGE label    - Conditional jumps
  CALL label                        - Function call
  RET                               - Return from function
  OUT Rs                            - Output register value
  IN Rd                             - Input into register
  HALT                              - Halt execution

Examples included:
  1. Countdown & Sum (Proposal Example)
  2. Fibonacci Sum (8 terms)
  3. Function: square(n)
  4. If/Else: absolute difference
"""

import sys
from executor import RetroASMExecutor, ExecutionError
from gui import RetroASMGUI


# ─────────────────────────────────────────────
#  EXAMPLE PROGRAMS
# ─────────────────────────────────────────────

EXAMPLE_1 = """
// RetroASM - Count down from 5 and accumulate sum (from proposal)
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
"""

EXAMPLE_2 = """
// RetroASM - Fibonacci (first 8 terms summed)
def main:
    let a = 0
    let b = 1
    let sum = 0
    let i = 0

    loop while i < 8:
        sum = sum + a
        let tmp = a + b
        a = b
        b = tmp
        i = i + 1
    end

    out sum
    halt
end
"""

EXAMPLE_3 = """
// RetroASM - Function: square a number
def square(n):
    return n * n
end

def main:
    let x = 7
    let y = square(x)
    out y
    halt
end
"""

EXAMPLE_4 = """
// RetroASM - If/else: absolute difference
def main:
    let a = 3
    let b = 9
    let diff = 0

    if a > b:
        diff = a - b
    else:
        diff = b - a
    end

    out diff
    halt
end
"""


# ─────────────────────────────────────────────
#  MAIN INTERFACE
# ─────────────────────────────────────────────

def run_example(title: str, source: str, input_vals: list = None):
    """Run a single example program."""
    print(f"\n{'#'*90}")
    print(f"  EXAMPLE: {title}")
    print(f"{'#'*90}")
    
    executor = RetroASMExecutor(verbose=True)
    try:
        output = executor.execute(source, input_vals or [])
        print(f"\n[OK] SUCCESS - Output: {output}")
        return True
    except ExecutionError as e:
        print(f"\n[ERROR] {e}")
        return False


def run_all_examples():
    """Run all example programs."""
    examples = [
        ("Countdown & Sum (Proposal Example)", EXAMPLE_1, []),
        ("Fibonacci Sum",                      EXAMPLE_2, []),
        ("Function: square(7)",                EXAMPLE_3, []),
        ("If/Else: |3 - 9|",                   EXAMPLE_4, []),
    ]
    
    results = []
    for title, src, inp in examples:
        success = run_example(title, src, inp)
        results.append((title, success))
    
    # Summary
    print(f"\n\n{'='*90}")
    print("  SUMMARY")
    print(f"{'='*90}")
    for title, success in results:
        status = "[PASS]" if success else "[FAIL]"
        print(f"  {status}  {title}")
    total = len(results)
    passed = sum(1 for _, s in results if s)
    print(f"\n  {passed}/{total} examples passed")
    print(f"{'='*90}")


def run_file(filepath: str):
    """Run a source file."""
    try:
        with open(filepath, 'r') as f:
            source = f.read()
        
        print(f"Running {filepath}...")
        executor = RetroASMExecutor(verbose=True)
        output = executor.execute(source, [])
        
        print(f"\n[OK] Program completed successfully")
        print(f"Output: {output}")
        return True
    except FileNotFoundError:
        print(f"[ERROR] File not found: {filepath}")
        return False
    except ExecutionError as e:
        print(f"[ERROR] Execution error: {e}")
        return False


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        if sys.argv[1] == '--cli':
            run_all_examples()
        elif sys.argv[1] == '--gui':
            RetroASMGUI().run()
        elif sys.argv[1] == '--file' and len(sys.argv) > 2:
            run_file(sys.argv[2])
        else:
            print("Usage:")
            print("  python main.py --cli              Run all examples")
            print("  python main.py --gui              Launch GUI")
            print("  python main.py --file <path>      Run a single source file")
    else:
        # Default: run all examples
        run_all_examples()


if __name__ == '__main__':
    main()
