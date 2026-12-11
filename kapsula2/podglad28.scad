// v21: tuba w przekroju (zeberka Starship) + koszyk + kopulka
difference() {
  import("tuba.stl");
  translate([-60,-120,-5]) cube([120,120,180]);
}
translate([115,0,0]) import("koszyk.stl");
translate([230,0,0]) import("nos.stl");
