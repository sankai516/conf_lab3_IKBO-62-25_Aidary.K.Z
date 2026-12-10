; Compare each of three values with the value at address 1003.
LOAD 12, 1000
LOAD 9, 1001
LOAD 4, 1002
LOAD 9, 1003
LOAD 1003, 900

GE 1000, 1100, 900
GE 1001, 1101, 900
GE 1002, 1102, 900
