// v22: nowa taca (palce, gesta kratka, rzepy) + przekroj tuby + kopulka
import("taca.stl");
translate([115,0,40]) difference() {
  import("tuba.stl");
  translate([-60,-120,-5]) cube([120,120,180]);
}
translate([230,0,0]) import("nos.stl");
