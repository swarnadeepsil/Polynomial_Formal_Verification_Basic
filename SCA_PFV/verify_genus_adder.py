import re
import sympy as sp
import networkx as nx

# ==========================================
# 1. THE INPUT: Genus Gate-Level Netlist
# ==========================================
verilog_netlist = """
module FullAdder(a, b, cin, sum, cout);
  input a, b, cin;
  output sum, cout;
  wire a, b, cin;
  wire sum, cout;
  wire n_11, n_18, n_23, n_24, n_26, n_27, n_28, n_29;
  
  or g19 (n_18, a, b);
  nand g26 (cout, n_23, n_24);
  or g27 (n_26, wc, n_11);
  not gc (wc, cin);
  or g28 (n_27, cin, wc0);
  not gc0 (wc0, n_11);
  nand g29 (sum, n_26, n_27);
  nand g30 (n_23, n_18, cin);
  nand g31 (n_24, a, b);
  or g32 (n_28, wc1, b);
  not gc1 (wc1, a);
  or g33 (n_29, a, wc2);
  not gc2 (wc2, b);
  nand g34 (n_11, n_28, n_29);
endmodule
"""

# ==========================================
# 2. THE PRIMITIVE GATE LIBRARY
# ==========================================
def gate_to_poly(gate_type, in1, in2=None):
    """Maps structural logic gates to algebraic polynomials."""
    if gate_type == 'and':  return in1 * in2
    if gate_type == 'nand': return 1 - (in1 * in2)
    if gate_type == 'or':   return in1 + in2 - (in1 * in2)
    if gate_type == 'nor':  return 1 - (in1 + in2 - (in1 * in2))
    if gate_type == 'xor':  return in1 + in2 - 2 * in1 * in2
    if gate_type == 'xnor': return 1 - (in1 + in2 - 2 * in1 * in2)
    if gate_type == 'not':  return 1 - in1
    if gate_type == 'buf':  return in1
    raise ValueError(f"Unknown gate: {gate_type}")

def apply_boolean_constraints(expr):
    """Enforces the Boolean ring property: x^2 = x for all variables."""
    expr = sp.expand(expr)
    for var in expr.free_symbols:
        # Reduce higher powers down to x (e.g. A^2 -> A)
        expr = expr.subs(var**2, var)
        expr = expr.subs(var**3, var)
    return expr

# ==========================================
# 3. THE PARSER & GRAPH BUILDER
# ==========================================
def parse_and_sort(verilog_text):
    equations_text = {}
    G = nx.DiGraph()
    
    # Pattern for 2-input gates: nand g26 (cout, n_23, n_24);
    gate2_pattern = re.compile(r'(and|nand|or|nor|xor|xnor)\s+\w+\s*\(\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*\)\s*;') # this is search tool, if it matches, it will return a match object with groups for gate type, output net, input1, input2
    
    # Pattern for 1-input gates: not gc (wc, cin);
    gate1_pattern = re.compile(r'(not|buf)\s+\w+\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*;')
    
    for line in verilog_text.strip().split('\n'):
        # Check 2-input gates
        m2 = gate2_pattern.search(line) # creates a match object if the line matches the pattern for 2-input gates
        if m2:
            gtype, out_net, in1, in2 = m2.groups()
            equations_text[out_net] = (gtype, in1, in2)
            G.add_edge(in1, out_net)
            G.add_edge(in2, out_net)
            continue
            
        # Check 1-input gates
        m1 = gate1_pattern.search(line) # creates a match object if the line matches the pattern for 1-input gates
        if m1:
            gtype, out_net, in1 = m1.groups()
            equations_text[out_net] = (gtype, in1, None)
            G.add_edge(in1, out_net)
            
    topo_order = list(nx.topological_sort(G))
    wire_order = [node for node in topo_order if node in equations_text]
    return equations_text, wire_order

# ==========================================
# 4. THE AUTOMATED PROVER
# ==========================================
def verify_circuit():
    print("--- Starting Genus PFV Engine ---")
    
    eq_dict, topo_order = parse_and_sort(verilog_netlist)
    reverse_topo = list(reversed(topo_order))
    
    print(f"1. Ordered Circuit Depth: {len(reverse_topo)} gates to reduce.")
    
    # Collect variables and create Sympy Symbols
    all_vars = set(eq_dict.keys())
    for gtype, r1, r2 in eq_dict.values():
        all_vars.add(r1)
        if r2: all_vars.add(r2)
        
    syms = {name: sp.Symbol(name) for name in all_vars}
    
    # Define the Specification Polynomial (Z_impl - Z_spec)
    # Output ports are 'sum', 'cout'. Input ports are 'a', 'b', 'cin'
    SP = 2 * syms['cout'] + syms['sum'] - syms['a'] - syms['b'] - syms['cin']
    print(f"\n2. Initial Specification Polynomial (SP):")
    print(f"   {SP}\n")
    
    current_poly = SP
    
    for wire in reverse_topo:
        gtype, in1, in2 = eq_dict[wire]
        
        # Build algebraic equivalent
        if in2:
            gate_poly = gate_to_poly(gtype, syms[in1], syms[in2])
            print(f"   Sub {wire:4} <- {gtype:5} ({in1}, {in2})")
        else:
            gate_poly = gate_to_poly(gtype, syms[in1])
            print(f"   Sub {wire:4} <- {gtype:5} ({in1})")
            
        current_poly = current_poly.subs(syms[wire], gate_poly)
        current_poly = apply_boolean_constraints(current_poly)
        
    print("\n3. Final Verdict:")
    if current_poly == 0:
        print("   ✅ FORMAL PROOF PASSED: Remainder is 0.")
    else:
        print(f"   ❌ FORMAL PROOF FAILED: Remainder = {current_poly}")

if __name__ == "__main__":
    verify_circuit()