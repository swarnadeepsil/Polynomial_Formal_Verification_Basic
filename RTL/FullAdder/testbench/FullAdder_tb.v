module FullAdder_tb;

    reg a, b, cin;
    wire sum, cout;

    FullAdder dut (
        .a(a),
        .b(b),
        .cin(cin),
        .sum(sum),
        .cout(cout)
    );

    initial begin
        $dumpfile("FullAdder.vcd");  // for waveform viewing
        $dumpvars(0, FullAdder_tb); // dump all variables in the testbench
                                    // 0 means all levels of hierarchy, 
                                    // 1 means only the top level, 
                                    // 2 means top level and one level down, etc.
        $monitor("a=%b b=%b cin=%b | sum=%b cout=%b", // monitor outputs in the console
                  a, b, cin, sum, cout);
        // Test all possible input combinations
        a=0; b=0; cin=0;
        #10 a=0; b=0; cin=1;
        #10 a=0; b=1; cin=0;
        #10 a=0; b=1; cin=1;
        #10 a=1; b=0; cin=0;
        #10 a=1; b=0; cin=1;
        #10 a=1; b=1; cin=0;
        #10 a=1; b=1; cin=1;

        #10 $finish; // finish the simulation after all test cases
    end

endmodule