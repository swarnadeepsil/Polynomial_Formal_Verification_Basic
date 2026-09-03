#to run and compile verilog code with testbech and generate .vvp file
iverilog -o FullAdder.vvp RTL\FullAdder\source\FullAdder.v RTL\FullAdder\testbench\FullAdder_tb.v

#to see the output of the test bench
vvp FullAdder.vvp