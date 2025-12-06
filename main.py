# ============================================================================
# 1. MEMÓRIA
# ============================================================================

class Memoria:
    def __init__(self):
        self.mem = bytearray(1024 * 1024)
    
        self.RAM_START = 0x00000
        self.RAM_END = 0x7FFFF
        self.VRAM_START = 0x80000  # 524288 decimal
        self.VRAM_END = 0x8FFFF    # 589823 decimal
        self.vram_width = 80
        self.vram_height = 25
        
        self.limpar_vram()
    
    def limpar_vram(self):
        for i in range(self.VRAM_START, self.VRAM_END + 1):
            self.mem[i] = 0
    
    def ler_byte(self, endereco):
        if 0 <= endereco < len(self.mem):
            return self.mem[endereco]
        return 0
    
    def escrever_byte(self, endereco, valor):
        if 0 <= endereco < len(self.mem):
            self.mem[endereco] = valor & 0xFF
            return True
        return False
    
    def ler_palavra(self, endereco):
        if endereco % 4 == 0 and endereco + 3 < len(self.mem):
            return (self.ler_byte(endereco) |
                (self.ler_byte(endereco + 1) << 8) |
                (self.ler_byte(endereco + 2) << 16) |
                (self.ler_byte(endereco + 3) << 24))
        return 0
    
    def escrever_palavra(self, endereco, valor):
        if endereco % 4 == 0 and endereco + 3 < len(self.mem):
            self.escrever_byte(endereco, valor & 0xFF)
            self.escrever_byte(endereco + 1, (valor >> 8) & 0xFF)
            self.escrever_byte(endereco + 2, (valor >> 16) & 0xFF)
            self.escrever_byte(endereco + 3, (valor >> 24) & 0xFF)
    
    def mostrar_vram(self):
        print("\n" + "=" * 80)
        print("VRAM (E/S Programada):")
        print("=" * 80)
        
        for y in range(10):
            linha = []
            for x in range(80):
                addr = self.VRAM_START + y * 80 + x
                if addr <= self.VRAM_END:
                    char = self.mem[addr]
                    if 32 <= char <= 126:
                        linha.append(chr(char))
                    else:
                        linha.append('.')
                else:
                    linha.append(' ')
            print(''.join(linha))
        print("=" * 80)
    
    def carregar_programa(self, programa, endereco=0):
        for i, instr in enumerate(programa):
            self.escrever_palavra(endereco + i * 4, instr)

# ============================================================================
# 2. CPU
# ============================================================================

class CPU:
    def __init__(self, memoria):
        self.mem = memoria
        self.reg = [0] * 32
        self.reg[0] = 0
        self.reg[2] = 0x7FFFF
        self.pc = 0
        self.executando = True
        self.instrucoes_executadas = 0
        self.instrucoes_por_exibicao = 10
        self.nomes_reg = [
            "zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2",
            "s0/fp", "s1", "a0", "a1", "a2", "a3", "a4", "a5",
            "a6", "a7", "s2", "s3", "s4", "s5", "s6", "s7",
            "s8", "s9", "s10", "s11", "t3", "t4", "t5", "t6"
        ]
    
    def passo(self):
        if not self.executando:
            return False
        instrucao = self.mem.ler_palavra(self.pc)
        decod = self.decodificar(instrucao)
        
        pc_original = self.pc
        self.executar(decod)

        if not decod.get('alterou_pc', False):
            self.pc += 4
        
        self.instrucoes_executadas += 1
        
        if self.instrucoes_executadas % self.instrucoes_por_exibicao == 0:
            self.mem.mostrar_vram()
        
        return True
    
    def decodificar(self, instrucao):
        opcode = instrucao & 0x7F
        rd = (instrucao >> 7) & 0x1F
        rs1 = (instrucao >> 15) & 0x1F
        rs2 = (instrucao >> 20) & 0x1F
        funct3 = (instrucao >> 12) & 0x7
        funct7 = (instrucao >> 25) & 0x7F
        
        imm_i = instrucao >> 20
        if imm_i & 0x800:
            imm_i |= 0xFFFFF000
        imm_s = ((instrucao >> 7) & 0x1F) | ((instrucao >> 25) << 5)
        if imm_s & 0x800:
            imm_s |= 0xFFFFF000
        imm_u = instrucao & 0xFFFFF000
        
        return {
            'instrucao': instrucao,
            'opcode': opcode,
            'rd': rd,
            'rs1': rs1,
            'rs2': rs2,
            'funct3': funct3,
            'funct7': funct7,
            'imm_i': imm_i,
            'imm_s': imm_s,
            'imm_u': imm_u,
            'alterou_pc': False
        }
    
    def executar(self, decod):
        opcode = decod['opcode']
        
        # LUI
        if opcode == 0x37:
            self.exec_lui(decod)
        # ADDI
        elif opcode == 0x13 and decod['funct3'] == 0x0:
            self.exec_addi(decod)
        # ADD
        elif opcode == 0x33 and decod['funct3'] == 0x0 and decod['funct7'] == 0x00:
            self.exec_add(decod)
        # SW
        elif opcode == 0x23 and decod['funct3'] == 0x2:
            self.exec_sw(decod)
        # LW
        elif opcode == 0x03 and decod['funct3'] == 0x2:
            self.exec_lw(decod)
        # SB
        elif opcode == 0x23 and decod['funct3'] == 0x0:
            self.exec_sb(decod)
        # BEQ
        elif opcode == 0x63 and decod['funct3'] == 0x0:
            self.exec_beq(decod)
        # ECALL/EBREAK
        elif opcode == 0x73:
            self.executando = False
    
    def exec_lui(self, decod):
        rd = decod['rd']
        imm = decod['imm_u']
        
        if rd != 0:
            self.reg[rd] = imm & 0xFFFFFFFF
    
    def exec_addi(self, decod):
        rs1_val = self.reg[decod['rs1']]
        imm = decod['imm_i']
        rd = decod['rd']
        
        if rd != 0:
            self.reg[rd] = (rs1_val + imm) & 0xFFFFFFFF
    
    def exec_add(self, decod):
        rs1_val = self.reg[decod['rs1']]
        rs2_val = self.reg[decod['rs2']]
        rd = decod['rd']
        
        if rd != 0:
            self.reg[rd] = (rs1_val + rs2_val) & 0xFFFFFFFF
    
    def exec_sw(self, decod):
        rs1_val = self.reg[decod['rs1']]
        rs2_val = self.reg[decod['rs2']]
        imm = decod['imm_s']
        
        addr = rs1_val + imm
        self.mem.escrever_palavra(addr, rs2_val)
    
    def exec_lw(self, decod):
        rs1_val = self.reg[decod['rs1']]
        imm = decod['imm_i']
        rd = decod['rd']
        
        addr = rs1_val + imm
        valor = self.mem.ler_palavra(addr)
        
        if rd != 0:
            self.reg[rd] = valor & 0xFFFFFFFF
    
    def exec_sb(self, decod):
        rs1_val = self.reg[decod['rs1']]
        rs2_val = self.reg[decod['rs2']]
        imm = decod['imm_s']
        
        addr = rs1_val + imm
        self.mem.escrever_byte(addr, rs2_val & 0xFF)
    
    def exec_beq(self, decod):
        rs1_val = self.reg[decod['rs1']]
        rs2_val = self.reg[decod['rs2']]
        imm = decod['imm_s']
        
        if rs1_val == rs2_val:
            self.pc += imm - 4
            decod['alterou_pc'] = True
    
    def executar_n(self, n):
        for _ in range(n):
            if not self.passo():
                break
    
    def mostrar_registradores(self):
        print("\nRegistradores:")
        for i in range(0, 32, 4):
            linha = []
            for j in range(4):
                idx = i + j
                if idx < 32:
                    nome = self.nomes_reg[idx]
                    valor = self.reg[idx]
                    linha.append(f"{nome:5s}: 0x{valor:08x}")
            print("  ".join(linha))

# ============================================================================
# 3. TESTES
# ============================================================================

def programa_teste_minimal():
    return [
        # addi x1, x0, 5
        0x00500093,
        # addi x2, x0, 7
        0x00700113,
        # add x3, x1, x2
        0x002081b3,
        # ebreak
        0x00100073,
    ]

def programa_teste_vram():
    return [
        # lui a0, 0x80
        0x00080537,
        # addi a1, x0, 'A'
        0x04100593,
        # sb a1, 0(a0)
        0x00b50023,
        # addi a1, x0, 'B'
        0x04200593,
        # sb a1, 1(a0)
        0x00b500a3,
        # ebreak
        0x00100073,
    ]

def programa_teste_completo():
    return [
        # === 1. ARITMETICA ===
        # addi x1, x0, 10
        0x00a00093,
        # addi x2, x0, 20
        0x01400113,
        # add x3, x1, x2
        0x002081b3,
        
        # === 2. MEMORIA ===
        # sw x3, 0(x0)
        0x00302023,
        # lw x4, 0(x0)
        0x00002203,
        
        # === 3. VRAM ===
        # lui a0, 0x80
        0x00080537,
        # addi a1, x0, 'O' (79)
        0x04f00593,
        # sb a1, 0(a0)
        0x00b50023,
        # addi a1, x0, 'i' (105)
        0x06900593,
        # sb a1, 1(a0)
        0x00b500a3,
        # ebreak
        0x00100073,
    ]

# ============================================================================
# 4. BARRAMENTO
# ============================================================================

class Barramento:
    def __init__(self):
        self.memoria = None
        self.cpu = None
    
    def conectar(self, memoria, cpu):
        self.memoria = memoria
        self.cpu = cpu
    
    def ler_palavra(self, endereco):
        if self.memoria:
            return self.memoria.ler_palavra(endereco)
        return 0
    
    def escrever_palavra(self, endereco, valor):
        if self.memoria:
            self.memoria.escrever_palavra(endereco, valor)

# ============================================================================
# 5. DEMO
# ============================================================================

def demonstrar_simulador():
    memoria = Memoria()
    barramento = Barramento()
    cpu = CPU(memoria)
    barramento.conectar(memoria, cpu)
    programa = programa_teste_completo()
    memoria.carregar_programa(programa)
    
    print(f"   Programa carregado: {len(programa)} instruções")
    print(f"   PC inicial: 0x{cpu.pc:05x}")
    
    print("\n3. Executando (VRAM será exibida a cada 10 instruções)")
    print("-" * 80)
    
    for i in range(len(programa) + 5):
        if not cpu.executando:
            break
        cpu.passo()
    
    print("\n4. Resultados finais:")
    print("-" * 80)
    
    cpu.mostrar_registradores()
    print("\nConteudo da memória RAM (primeiros 16 bytes):")
    for i in range(0, 16, 4):
        valor = memoria.ler_palavra(i)
        print(f"  Mem[{i:05x}]: 0x{valor:08x} ({valor})")
    print("\nConteudo da VRAM:")
    memoria.mostrar_vram()
    
    print("\n5. Verificação dos resultados:")
    print("-" * 80)
    
    sucesso = True
    testes = [
        ("x1 = 10", cpu.reg[1], 10),
        ("x2 = 20", cpu.reg[2], 20),
        ("x3 = 30 (10+20)", cpu.reg[3], 30),
        ("x4 = 30 (carregado da memória)", cpu.reg[4], 30),
        ("a0 = 0x80000 (VRAM)", cpu.reg[10], 0x80000),
    ]
    
    for nome, obtido, esperado in testes:
        if obtido == esperado:
            print(f"{nome}: {obtido}")
        else:
            print(f"{nome}: {obtido} (esperado: {esperado})")
            sucesso = False
    
    print("\nVerificando VRAM:")
    vram_tests = [
        (0, 79, 'O'),
        (1, 105, 'i'),
    ]
    
    for idx, esperado, char_esperado in vram_tests:
        addr = memoria.VRAM_START + idx
        valor = memoria.ler_byte(addr)
        if valor == esperado:
            print(f"VRAM[{idx}] = '{chr(valor)}' (0x{valor:02x})")
        else:
            char = chr(valor) if 32 <= valor <= 126 else '.'
            print(f"VRAM[{idx}] = '{char}' (0x{valor:02x}) (esperado: '{char_esperado}')")
            sucesso = False
    
    print("\n" + "=" * 80)
    if sucesso:
        print("Todos os testes passaram")
    else:
        print("Alguns testes falharam")
    print("=" * 80)

def menu():
    while True:
        print("1. Executar demonstração completa")
        print("2. Executar teste minimo (5 + 7 = 12)")
        print("3. Executar teste VRAM (escreve 'AB')")
        print("4. Executar teste completo")
        print("5. Sair")
        
        opcao = input("\nEscolha uma opção: ").strip()
        
        if opcao == "1":
            demonstrar_simulador()
        elif opcao == "2":
            mem = Memoria()
            cpu = CPU(mem)
            mem.carregar_programa(programa_teste_minimal())
            cpu.executar_n(10)
            cpu.mostrar_registradores()
            print(f"\nVerificação: x1={cpu.reg[1]}, x2={cpu.reg[2]}, x3={cpu.reg[3]}")
            if cpu.reg[1] == 5 and cpu.reg[2] == 7 and cpu.reg[3] == 12:
                print("Teste minimo passou")
            else:
                print("Teste minimo falhou")
        elif opcao == "3":
            mem = Memoria()
            cpu = CPU(mem)
            mem.carregar_programa(programa_teste_vram())
            cpu.executar_n(10)
            cpu.mostrar_registradores()
            mem.mostrar_vram()
        elif opcao == "4":
            mem = Memoria()
            cpu = CPU(mem)
            mem.carregar_programa(programa_teste_completo())
            cpu.executar_n(20)
            cpu.mostrar_registradores()
            mem.mostrar_vram()
        elif opcao == "5":
            break
        else:
            print("Opção invalida")
        
        input("\nPressione Enter para continuar")

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    mem = Memoria()
    cpu = CPU(mem)
    print("Teste 1: Aritmetica basica")
    mem.carregar_programa(programa_teste_minimal())
    cpu.executar_n(4)
    if cpu.reg[1] == 5 and cpu.reg[2] == 7 and cpu.reg[3] == 12:
        print("Teste 1 passou")
    else:
        print(f"Teste 1 falhou: x1={cpu.reg[1]}, x2={cpu.reg[2]}, x3={cpu.reg[3]}")
    cpu = CPU(mem)
    mem.limpar_vram()
    
    print("Teste 2: VRAM")
    mem.carregar_programa(programa_teste_vram())
    cpu.executar_n(6)
    if mem.ler_byte(mem.VRAM_START) == 65 and mem.ler_byte(mem.VRAM_START + 1) == 66:
        print("Teste 2 passou\n")
    else:
        print("Teste 2 falhou\n")

    menu()
