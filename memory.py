"""
RetroASM - Memory Management
CS4031 Compiler Construction Project

Handles memory operations for the CPU simulator.
Provides:
  - Memory array (256 bytes)
  - Memory access operations
  - Boundary checking

Member 3 Responsibility: CPU Simulator + Execution Engine (Rafay Khan)
"""


class MemoryError(Exception):
    """Exception raised during memory operations."""
    pass


class Memory:
    """8-bit addressable memory with 256 bytes."""
    
    MEMORY_SIZE = 256
    
    def __init__(self):
        self.data = [0] * self.MEMORY_SIZE
    
    def read(self, address: int) -> int:
        """Read a byte from memory."""
        if not (0 <= address < self.MEMORY_SIZE):
            raise MemoryError(f"Memory access out of bounds: {address}")
        return self.data[address]
    
    def write(self, address: int, value: int):
        """Write a byte to memory."""
        if not (0 <= address < self.MEMORY_SIZE):
            raise MemoryError(f"Memory access out of bounds: {address}")
        self.data[address] = value & 0xFF  # 8-bit mask
    
    def clear(self):
        """Clear all memory."""
        self.data = [0] * self.MEMORY_SIZE
    
    def dump(self, start=0, end=None):
        """Dump memory contents (non-zero values only)."""
        if end is None:
            end = self.MEMORY_SIZE
        result = []
        for addr in range(start, min(end, self.MEMORY_SIZE)):
            if self.data[addr] != 0:
                result.append((addr, self.data[addr]))
        return result
    
    def __repr__(self):
        return f"Memory({self.MEMORY_SIZE} bytes, {sum(1 for x in self.data if x != 0)} non-zero)"
