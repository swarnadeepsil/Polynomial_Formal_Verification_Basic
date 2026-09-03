import re
import networkx as nx
from dd.autoref import BDD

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
# 2. THE PARSER & GRAPH BUILDER
# ==========================================
def parse_and_sort(verilog_text):
    equations_text = {}
    G = nx.DiGraph()
    
    gate2_pattern = re.compile(r'(and|nand|or|nor|xor|xnor)\s+\w+\s*\(\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*\)\s*;')
    gate1_pattern = re.compile(r'(not|buf)\s+\w+\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*;')
    
    for line in verilog_text.strip().split('\n'):
        m2 = gate2_pattern.search(line)
        if m2:
            gtype, out_net, in1, in2 = m2.groups()
            equations_text[out_net] = (gtype, in1, in2)
            G.add_edge(in1, out_net)
            G.add_edge(in2, out_net)
            continue
            
        m1 = gate1_pattern.search(line)
        if m1:
            gtype, out_net, in1 = m1.groups()
            equations_text[out_net] = (gtype, in1, None)
            G.add_edge(in1, out_net)
            
    topo_order = list(nx.topological_sort(G))
    wire_order = [node for node in topo_order if node in equations_text]
    return equations_text, wire_order

# ==========================================
# 3. THE ROBDD BUILDER & EQUIVALENCE CHECKER
# ==========================================
def verify_with_robdd():
    print("--- Starting ROBDD Verification Engine ---")
    
    eq_dict, topo_order = parse_and_sort(verilog_netlist)
    
    # Initialize BDD Manager and declare primary variables
    bdd = BDD()
    bdd.declare('a', 'b', 'cin')
    
    # Map wire names to their BDD nodes. Primary inputs map directly to BDD variables.
    wire_bdds = {
        'a': bdd.add_expr('a'),
        'b': bdd.add_expr('b'),
        'cin': bdd.add_expr('cin')
    }
    
    # Evaluate gates in forward topological order (Inputs -> Outputs)
    print("1. Building BDD nodes bottom-up through topological order:")
    for wire in topo_order:
        if wire not in eq_dict:
            continue # Skip primary inputs already mapped
            
        gtype, in1, in2 = eq_dict[wire]
        
        # Retrieve input BDD nodes
        b1 = wire_bdds[in1]
        b2 = wire_bdds[in2] if in2 else None
        
        # Compute gate logic using BDD operators (&, |, ~, ^)
        if gtype == 'and':   wire_bdds[wire] = b1 & b2
        elif gtype == 'nand':  wire_bdds[wire] = ~(b1 & b2)
        elif gtype == 'or':    wire_bdds[wire] = b1 | b2
        elif gtype == 'nor':   wire_bdds[wire] = ~(b1 | b2)
        elif gtype == 'xor':   wire_bdds[wire] = b1 ^ b2
        elif gtype == 'xnor':  wire_bdds[wire] = ~(b1 ^ b2)
        elif gtype == 'not':   wire_bdds[wire] = ~b1
        elif gtype == 'buf':   wire_bdds[wire] = b1
        
        print(f"   Evaluated {wire:5} via {gtype}")
        
    # Extract implementation BDDs for outputs
    impl_sum = wire_bdds['sum']
    impl_cout = wire_bdds['cout']
    
    # 2. Define Golden Specification BDDs
    spec_sum = bdd.add_expr('a ^ b ^ cin')
    spec_cout = bdd.add_expr('(a & b) | (cin & (a ^ b))')
    
    # 3. Canonical Equivalence Check
    # Because ROBDDs are canonical, '==' performs an O(1) pointer/hash comparison 
    # of the roots in the Unique Table.
    sum_match = (impl_sum == spec_sum)
    cout_match = (impl_cout == spec_cout)
    
    print("\n2. Final Verdict:")
    if sum_match and cout_match:
        print("   ✅ ROBDD EQUIVALENCE PASSED: Implementation matches Specification canonically.")
    else:
        print(f"   ❌ ROBDD EQUIVALENCE FAILED (Sum Match: {sum_match}, Cout Match: {cout_match})")

if __name__ == "__main__":
    verify_with_robdd()