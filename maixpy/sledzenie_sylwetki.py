# Sledzenie sylwetki: serwo na IO17 wychyla sie proporcjonalnie do polozenia
# osoby w kadrze, w zakresie +/-15 stopni (symulacja lotki).
# Model: 20 klas VOC pod 0x500000 (klasa 'person' = 14).
import sensor
import time
import KPU as kpu
from machine import Timer, PWM

DIR = 1          # zamien na -1, jesli obrot jest w przeciwna strone niz chcesz
MAX_ANGLE = 15   # maksymalne wychylenie w stopniach (w kazda strone)
SMOOTH = 0.5     # 0..0.9: wieksze = plynniej, ale wolniejsza reakcja
THRESHOLD = 0.4  # prog pewnosci detekcji
PERSON = 14

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

tim = Timer(Timer.TIMER0, Timer.CHANNEL0, mode=Timer.MODE_PWM)
servo = PWM(tim, freq=50, duty=7.5, pin=17)

task = kpu.load(0x500000)
anchor = (1.08, 1.19, 3.42, 4.41, 6.63, 11.38, 9.42, 5.11, 16.62, 10.52)
kpu.init_yolo2(task, THRESHOLD, 0.3, 5, anchor)

angle = 0.0
clock = time.clock()
while True:
    clock.tick()
    img = sensor.snapshot()
    res = kpu.run_yolo2(task, img)
    people = [r for r in res if r.classid() == PERSON] if res else []
    if people:
        p = max(people, key=lambda r: r.w() * r.h())
        img.draw_rectangle(p.rect(), thickness=2)
        cx = p.x() + p.w() // 2
        err = (cx - 160) / 160.0
        target = DIR * err * MAX_ANGLE
        angle = SMOOTH * angle + (1.0 - SMOOTH) * target
        servo.duty((angle + 90) / 180 * 10 + 2.5)
        print("cx=%d err=%+.2f kat=%+.1f fps=%.1f" % (cx, err, angle, clock.fps()))
    else:
        print("brak sylwetki, fps=%.1f" % clock.fps())
