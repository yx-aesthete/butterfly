// v22: przekroj zlacza kopulka-tuba z karbem/rowkiem (przod tuby)
difference() {
  union() {
    intersection() { import("tuba.stl"); translate([-60,-60,-1]) cube([120,120,26]); }
    translate([0,0,3.5]) rotate([180,0,0]) import("nos.stl");
  }
  translate([-60,-120,-70]) cube([120,120,180]);
}
