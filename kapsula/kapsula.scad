// ============================================================
// KAPSULA RATUNKOWA — parametryczny model do druku 3D (PLA)
// Generowane czescia: dziob / korpus / ogon / lotka / wszystko
// Render CLI:  OpenSCAD -o dziob.stl -D 'CZESC="dziob"' kapsula.scad
// Os Z = os kadluba. Z=0 to czubek dziobu (w locie skierowany w dol).
// ============================================================

CZESC = "wszystko";     // dziob | korpus | ogon | lotka | wszystko

// ---- glowne wymiary (z symulatora; podmien po optymalizacji) ----
srednica    = 85;       // srednica zewnetrzna kadluba
dlugosc     = 244;      // dlugosc calkowita
dziob_dl    = 51;       // dlugosc czesci dziobowej (tepy, zaokraglony)
scianka     = 0.8;      // 2 obwody x 0.4 (wg optymalizatora; 1.2 = bezpieczniej)
scianka_dziob = 1.6;    // dziob grubszy (strefa uderzenia)

// ---- lotki ----
lotka_nasada = 39;      // cieciwa u nasady
lotka_koniec = 33;      // cieciwa na koncu
lotka_rozp   = 75;      // rozpietosc (wysokosc)
lotka_skos   = 9;      // skos krawedzi natarcia
lotka_poz    = 179;     // krawedz natarcia lotki, mm od dziobu
lotka_grub   = 2.4;

// ---- komponenty (wymiary zweryfikowane + luzy) ----
plytka   = [54.3, 26.4, 14.0];   // Maix Bit 53.3x25.4x13 + luz
bateria  = [53.5, 13.0, 14.8];   // GNB 2S 300: 52.5x12x13.8 + luz
kamera_otw = 11;                 // kwadratowy otwor na glowice OV2640 (~9-10)
serwo    = [18.6, 8.5, 17.2];    // ES9251II 18.02x7.91x16.8 + luz
serwo_wal_od_krawedzi = 4.6;     // os orczyka od krawedzi korpusu serwa

// ---- podzial na sekcje ----
dziob_koniec  = dziob_dl + 42;        // dziob + komora elektroniki (jedna czesc)
ogon_poczatek = lotka_poz - 12;
mufa_dl       = 12;                   // zakladka laczenia sekcji
wkret_otw     = 1.8;                  // pilot pod wkret M2

$fn = 64;
R = srednica/2;

// ============================================================
// PROFIL KADLUBA
function r_dziob(z) = z <= 0 ? 0.01 :
  z >= dziob_dl ? R :
  R * pow(1 - pow((dziob_dl - z)/dziob_dl, 3.2), 1/3.2);  // tepy superelipsoid

module powloka_zewn(z1, z2, krok=3){
  // fragment powloki kadluba [z1,z2] jako rotate_extrude probkowanego profilu
  pts = [for(z=[z1:krok:z2]) [r_dziob(z), z]];
  pts2 = concat(pts, [[r_dziob(z2), z2]]);
  gr = z2 <= dziob_dl + 5 ? scianka_dziob : scianka;
  rotate_extrude()
    polygon(concat(
      pts2,
      [for(i=[len(pts2)-1:-1:0]) [max(0.01, pts2[i][0]-gr), pts2[i][1]]]
    ));
}

module mufa(z, zewn=false){
  // pierscien laczacy: wchodzi w sekcje wyzej; 2 otwory na wkrety
  difference(){
    translate([0,0,z]) cylinder(h=mufa_dl, r=R-scianka-0.15);
    translate([0,0,z-1]) cylinder(h=mufa_dl+2, r=R-scianka-0.15-1.4);
    for(a=[0,180]) rotate([0,0,a])
      translate([R-6, 0, z+mufa_dl/2]) rotate([0,90,0]) cylinder(h=8, r=wkret_otw);
  }
}
module otwory_mufy(z){
  for(a=[0,180]) rotate([0,0,a])
    translate([R-8, 0, z+mufa_dl/2]) rotate([0,90,0]) cylinder(h=12, r=wkret_otw);
}

// ============================================================
// DZIOB: czubek + komora elektroniki (plytka nad bateria, kamera w osi)
module dziob(){
  difference(){
    union(){
      powloka_zewn(0, dziob_koniec, 1.5);
      // rama pod plytke: dwie polki
      for(y=[-plytka[1]/2-2, plytka[1]/2])
        translate([-plytka[0]/2, y, dziob_dl+2]) cube([plytka[0], 2, 3]);
      // przegroda miedzy plytka a bateria
      translate([-plytka[0]/2, -bateria[1]/2-1.6, dziob_dl+5+plytka[2]])
        cube([plytka[0], bateria[1]+3.2, 1.6]);
      mufa(dziob_koniec - 0.1);
    }
    // otwor kamery w osi dziobu (kwadrat + kanal na tasme)
    translate([-kamera_otw/2, -kamera_otw/2, -1]) cube([kamera_otw, kamera_otw, dziob_dl]);
    translate([-3, -kamera_otw/2, dziob_dl-8]) cube([6, kamera_otw, 20]);
    // wnenka plytki (nad przegroda) i baterii (pod nia)
    translate([-plytka[0]/2, -plytka[1]/2, dziob_dl+5]) cube(plytka);
    translate([-bateria[0]/2, -bateria[1]/2, dziob_dl+7+plytka[2]]) cube(bateria);
    // okno serwisowe USB-C (bok, przy plytce)
    translate([plytka[0]/2-2, -7, dziob_dl+6]) cube([R, 14, 9]);
  }
}

// ============================================================
// KORPUS: komora poduszki — 4 kolumny, duze okna, petla zrzutni
module korpus(){
  z1 = dziob_koniec; z2 = ogon_poczatek;
  difference(){
    union(){
      powloka_zewn(z1, z2);
      mufa(z2 - 0.1);
      // petla do zrzutni na grzbiecie
      translate([0, -R+2, (z1+z2)/2]) rotate([90,0,0])
        difference(){
          cylinder(h=4, r=7, center=true);
          cylinder(h=6, r=4, center=true);
        }
    }
    // 4 duze okna (zostaja kolumny co 90 stopni)
    for(a=[45:90:359]) rotate([0,0,a])
      translate([0, 0, z1+8]){
        okno_h = z2 - z1 - 16;
        rotate([0,0,-14]) translate([R-scianka*3, -R*0.5, 0])
          cube([scianka*6, R, okno_h]);
        // szersze wyciecie lukowe
        translate([0,0,okno_h/2]) rotate([0,90,0])
          scale([okno_h/2/(R*0.42), 1, 1]) cylinder(h=2*R+2, r=R*0.42, center=false);
      }
    otwory_mufy(z1 - mufa_dl);
  }
}

// ============================================================
// OGON: fin can — kieszenie serw w sciance, otwory osi lotek, tuba anteny
module ogon(){
  z1 = ogon_poczatek; z2 = dlugosc;
  os_lotki_z = lotka_poz + 0.25*(lotka_nasada + lotka_koniec)/1.3; // ~25% MAC od LE
  difference(){
    union(){
      powloka_zewn(z1, z2);
      // pogrubienia pod kieszenie serw
      for(a=[0:90:359]) rotate([0,0,a])
        translate([R-serwo[1]-scianka-1, -serwo[0]/2-2, os_lotki_z - serwo_wal_od_krawedzi - 2])
          cube([serwo[1]+2, serwo[0]+4, serwo[2]+4]);
      // tuba anteny w osi ogona
      translate([0,0,z2-24]) cylinder(h=24, r=4.5);
    }
    // kieszenie serw: cialo serwa lezy stycznie do scianki, walek wychodzi na zewnatrz
    for(a=[0:90:359]) rotate([0,0,a]){
      translate([R-serwo[1]-scianka-0.01, -serwo[0]/2, os_lotki_z - serwo_wal_od_krawedzi])
        cube([serwo[1], serwo[0], serwo[2]+1]);
      // otwor walka orczyka przez scianke
      translate([R-scianka-2, 0, os_lotki_z]) rotate([0,90,0]) cylinder(h=scianka+6, r=3.2);
      // kanal na przewod serwa do wnetrza
      translate([R-serwo[1]-scianka-4, -2, os_lotki_z-serwo_wal_od_krawedzi-8]) cube([6, 4, 10]);
      // otwory pod wkrety uszu serwa
      for(dz=[-serwo_wal_od_krawedzi-3.5, serwo[2]-serwo_wal_od_krawedzi+3.5])
        translate([R-serwo[1]-scianka-1.5, 0, os_lotki_z+dz]) rotate([0,90,0]) cylinder(h=10, r=wkret_otw);
    }
    // przewiert anteny
    translate([0,0,z2-26]) cylinder(h=28, r=3.1);
    otwory_mufy(z1 - mufa_dl);
  }
}

// ============================================================
// LOTKA: trapez + piasta z gniazdem orczyka (direct drive)
module lotka(){
  difference(){
    union(){
      // trapez w plaszczyznie XZ: X = rozpietosc, Z = cieciwa
      translate([0, -lotka_grub/2, 0])
        rotate([-90, 0, 0]) linear_extrude(height=lotka_grub)
          polygon([[0,0], [lotka_rozp, -lotka_skos],
                   [lotka_rozp, -(lotka_skos+lotka_koniec)], [0, -lotka_nasada]]);
      // piasta na osi obrotu (25% MAC)
      translate([0, 0, -0.25*(lotka_nasada+lotka_koniec)/1.3])
        rotate([0,90,0]) cylinder(h=6, r=6);
    }
    // gniazdo ramienia orczyka (krzyzak/pojedyncze ramie micro): slot + otwor splajnu
    translate([0, 0, -0.25*(lotka_nasada+lotka_koniec)/1.3]){
      rotate([0,90,0]) cylinder(h=3.4, r=2.5);              // splajn/srodek orczyka
      translate([1.4, -1.15, -8]) cube([2.4, 2.3, 16]);     // ramie orczyka
      rotate([0,90,0]) cylinder(h=8, r=1.1);                // wkret orczyka M1.4
    }
  }
}

// ============================================================
module zloz_lotki(){
  os_lotki_z = lotka_poz + 0.25*(lotka_nasada + lotka_koniec)/1.3;
  for(a=[0:90:359]) rotate([0,0,a])
    translate([R-1, 0, os_lotki_z + 0.25*(lotka_nasada+lotka_koniec)/1.3])
      lotka();
}

if(CZESC == "dziob") dziob();
else if(CZESC == "korpus") korpus();
else if(CZESC == "ogon") ogon();
else if(CZESC == "lotka") rotate([90,0,0]) lotka();   // plasko do druku
else {
  dziob();
  korpus();
  ogon();
  zloz_lotki();
}
