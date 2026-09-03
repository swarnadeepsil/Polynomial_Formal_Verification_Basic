# 0. Load ANY available technology library to satisfy the engine
# Replace the path below with any .lib file on your server
read_libs /home/user02/Desktop/EE25M113_genus/tsl18fs120_scl_ss.lib

# 1. Read the behavioral Verilog
read_hdl FullAdder.v

# 2. Elaborate the design
elaborate

# 3. Perform Generic Synthesis ONLY
syn_generic

# 4. Flatten the hierarchy
ungroup -all -flatten

# 5. Export a structural Verilog netlist
write_hdl -generic > structural_netlist.v