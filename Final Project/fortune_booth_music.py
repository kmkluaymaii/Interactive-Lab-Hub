import argparse
import array
import shutil
import sys
import tempfile
import wave
import math
import random
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import cv2
import board
import busio
import digitalio
import adafruit_pcd8544
import qwiic_button
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
from ticket_generator_ai import generate_ticket
from face_detector import FaceReadiness
from background_music import music

face_readiness = FaceReadiness()

BASE = Path(__file__).resolve().parent
PHOTO_DIR = BASE / 'fortune_sessions'
COUNTER = BASE / 'next_fortune_number.txt'
PRINTER_MAC = '48:0F:57:55:02:83'
FUNPRINT = Path.home() / 'printer_test/.venv/bin/funprint'
PRINT_TIMEOUT = 120
PRINT_SETTLE_TIME = 8  # Extra time for paper feed; tune after physical test.
START_NUMBER = 1
SOUND_VOLUME = 0.25  # 0.0 to 1.0; start gently
SHUTTER_FILE = BASE / "camera_shutter.wav"
SOUND_RATE = 44100
WIDTH, HEIGHT = 84, 48
CAMERA_ROTATION = 0
LCD_ROTATION = 0
MIRROR = False
FPS = 10
READY_TIME = 2.5
FACE_SETTLE_TIME = 2.0
FACE_WAIT_TIMEOUT = 45.0
POSE_BREAK = 2.0
COUNTDOWN_TIME = 3
FLASH_TIME = 0.35
DONE_TIME = 4
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')
SANS = 'DejaVuSans-Bold.ttf'
SERIF = 'DejaVuSerif-Bold.ttf'
ITALIC = 'DejaVuSerif-BoldItalic.ttf'

@lru_cache(maxsize=64)
def font(name, size):
    for candidate in (name, SERIF, SANS):
        try:
            return ImageFont.truetype(str(FONT_DIR / candidate), size)
        except OSError:
            pass
    return ImageFont.load_default()


def blank():
    return Image.new('1', (WIDTH, HEIGHT), 1)


def text(draw, value, y, size=12, max_width=76, face=SERIF):
    for n in range(size, 4, -1):
        f = font(face, n)
        b = draw.textbbox((0, 0), value, font=f)
        w, h = b[2]-b[0], b[3]-b[1]
        if w <= max_width:
            break
    draw.text(((WIDTH-w)//2-b[0], y-h//2-b[1]), value, font=f, fill=0)


def sparkle(draw, x, y, s):
    draw.polygon([(x,y-s),(x+1,y-1),(x+s,y),(x+1,y+1),
                  (x,y+s),(x-1,y+1),(x-s,y),(x-1,y-1)], fill=0)


def stars(draw, elapsed):
    for i, (x,y) in enumerate([(6,6),(77,7),(6,40),(77,40)]):
        sparkle(draw,x,y,2+int((math.sin(elapsed*5+i)+1)*1.5))


def message_screen(kind, elapsed):
    img = blank()
    d = ImageDraw.Draw(img)
    stars(d, elapsed)
    if kind == 'IDLE':
        sparkle(d,42,5,2+int(math.sin(elapsed*3)+1))
        text(d,'A Moment',17,13,70,ITALIC)
        text(d,'in Time',30,15,70,ITALIC)
        text(d,'PRESS TO BEGIN',43,7,66,SANS)
    elif kind == 'READY':
        text(d,'MAKE A',15,14)
        text(d,'LITTLE WISH',29,12)
        text(d,'2026 - 2027',42,8,60,SANS)
    elif kind == 'ERROR':
        text(d,'OH, DEAR!',14,13)
        text(d,'PLEASE ASK',29,10)
        text(d,'FOR HELP',41,9,65,SANS)
    elif kind == 'DONE_PRINT':
        text(d,'YOUR FUTURE',15,11)
        text(d,'HAS ARRIVED!',29,11)
        text(d,'TAKE YOUR TICKET',42,7,66,SANS)
    elif kind == 'DONE_PREVIEW':
        text(d,'GOOD THINGS',16,12)
        text(d,'AHEAD!',30,16)
        text(d,'HELLO 2027',42,8,60,SANS)
    return img


def photo_from_frame(frame):
    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    if CAMERA_ROTATION:
        img = img.rotate(CAMERA_ROTATION, expand=True)
    if MIRROR:
        img = ImageOps.mirror(img)
    return img


def preview_from_photo(photo):
    img = ImageOps.fit(photo,(WIDTH,HEIGHT),method=Image.Resampling.LANCZOS)
    img = ImageOps.autocontrast(ImageOps.grayscale(img))
    img = ImageEnhance.Brightness(img).enhance(1.1)
    img = ImageEnhance.Contrast(img).enhance(1.3)
    return img.convert('1', dither=Image.Dither.FLOYDSTEINBERG)


def pose_screen(preview, index, elapsed, count=None):
    img = preview.copy()
    d = ImageDraw.Draw(img)
    label = f'PHOTO {index}/3'
    f = font(SANS,7)
    b = d.textbbox((0,0),label,font=f)
    w,h = b[2]-b[0],b[3]-b[1]
    d.rounded_rectangle((1,36,w+13,46),radius=2,fill=1)
    sparkle(d,6,41,2+int(elapsed*3)%2)
    d.text((11-b[0],41-h//2-b[1]),label,font=f,fill=0)
    if count is not None:
        d.rounded_rectangle((68,32,82,46),radius=2,fill=1,outline=0)
        f = font(SERIF,14)
        s = str(count)
        b = d.textbbox((0,0),s,font=f)
        d.text((75-(b[2]-b[0])//2-b[0],39-(b[3]-b[1])//2-b[1]),s,font=f,fill=0)
    return img


def flash_screen(elapsed):
    img = blank()
    d = ImageDraw.Draw(img)
    sparkle(d,42,24,5+int(12*math.sin(min(elapsed/FLASH_TIME,1)*math.pi)))
    sparkle(d,19,12,4)
    sparkle(d,65,35,5)
    return img


def fortune_screen(preview, elapsed):
    img = preview.copy()
    d = ImageDraw.Draw(img)
    d.rectangle((0,31,83,47),fill=1)
    text(d,'THE STARS ARE',35,8,76,SANS)
    full = 'WRITING BACK...'
    for n in range(8,4,-1):
        f = font(SANS,n)
        b = d.textbbox((0,0),full,font=f)
        if b[2]-b[0] <= 76:
            break
    d.text(((WIDTH-(b[2]-b[0]))//2-b[0],43-(b[3]-b[1])//2-b[1]),
           'WRITING BACK'+'.'*(int(elapsed*3)%4),font=f,fill=0)
    for i,x in enumerate((5,78)):
        d.rectangle((x-5,0,x+5,10),fill=1)
        sparkle(d,x,5,2+int(elapsed*3+i)%3)
    return img


def next_number():
    if not COUNTER.exists():
        return START_NUMBER
    n = int(COUNTER.read_text().strip())
    if n < 1:
        raise ValueError('Invalid ticket counter')
    return n


def reserve_number(n):
    # Reserve before sending: a failed or uncertain print must never reuse a number.
    tmp = COUNTER.with_suffix('.tmp')
    with tmp.open('w') as f:
        f.write(str(n+1)+'\n')
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, COUNTER)


def finish_ticket(session, do_print):
    number = next_number()
    output = Path(generate_ticket(session, number=number))
    with Image.open(output) as im:
        if im.size != (384,1185) or im.mode != '1':
            raise ValueError('Unexpected printable PNG format')
    print(f'Ticket #{number:03d}: {output}', flush=True)
    if not do_print:
        print('Preview only: nothing printed, counter unchanged.', flush=True)
        return output
    if not FUNPRINT.is_file():
        raise FileNotFoundError(FUNPRINT)
    reserve_number(number)
    # Do not retry automatically: the printer could already have received the job.
    print('Sending ticket to printer...', flush=True)
    # Rotate the ticket so the bottom prints first.
    print_output = output.with_name('fortune_ticket_print.png')

    with Image.open(output) as im:
        im.rotate(180).save(print_output)

    subprocess.run([str(FUNPRINT),'--mac',PRINTER_MAC,'image',str(print_output.resolve())],
                   check=True, timeout=PRINT_TIMEOUT)
    time.sleep(PRINT_SETTLE_TIME)
    print('Print command finished. Check physical output.', flush=True)
    return output


class BoothSounds:
    """Short synthesized cues played asynchronously through ALSA."""
    def __init__(self, device=None, enabled=True):
        self.device = device
        self.player = shutil.which('aplay') if enabled else None
        self.process = None
        self.tmp = tempfile.TemporaryDirectory(prefix='fortune_audio_')
        self.paths = {}
        if enabled and not self.player:
            print('Audio unavailable: install alsa-utils. Continuing silently.')
        if self.player:
            self.make('count', [(660, .14)])
            self.make_shutter()

    def make(self, name, notes):
        samples = array.array('h')
        for hz, duration in notes:
            total = int(SOUND_RATE * duration)
            for i in range(total):
                t = i / SOUND_RATE
                env = min(1.0, i / 250, (total - 1 - i) / 500)
                v = (math.sin(2 * math.pi * hz * t) + .18 * math.sin(4 * math.pi * hz * t)) / 1.18
                samples.append(int(32767 * SOUND_VOLUME * env * v))
        self.write_wave(name, samples)

    def make_shutter(self):
        if not SHUTTER_FILE.is_file():
            print(f'Missing shutter recording: {SHUTTER_FILE}')
            print('Countdown audio remains enabled; install the shutter WAV.')
            return
        self.paths['shutter'] = SHUTTER_FILE

    def write_wave(self, name, samples):
        if sys.byteorder != 'little':
            samples.byteswap()
        path = Path(self.tmp.name) / (name + '.wav')
        with wave.open(str(path), 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(SOUND_RATE)
            f.writeframes(samples.tobytes())
        self.paths[name] = path

    def play(self, name):
        if not self.player or name not in self.paths:
            return
        self.stop()
        command = [self.player, '-q']
        if self.device:
            command += ['-D', self.device]
        try:
            self.process = subprocess.Popen(command + [str(self.paths[name])],
                                            stdout=subprocess.DEVNULL)
        except OSError as exc:
            print(f'Audio unavailable: {exc}. Continuing silently.')
            self.player = None

    def stop(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=.2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
            self.process = None

    def close(self):
        self.stop()
        self.tmp.cleanup()


def main():
    parser = argparse.ArgumentParser(description='Three-photo wishing station')
    parser.add_argument('--print',action='store_true',help='Enable physical printing; default is PNG only')
    parser.add_argument('--audio-device', default=os.getenv('BOOTH_AUDIO_DEVICE'), help='ALSA output, e.g. plughw:CARD=Device,DEV=0')
    parser.add_argument('--silent', action='store_true', help='Disable sound cues')
    parser.add_argument('--sound-test', action='store_true', help='Play cues without camera or printing')
    args = parser.parse_args()
    # Avoid startup failure in Latin-1 terminals.
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if args.sound_test:
        sounds = BoothSounds(args.audio_device, not args.silent)
        try:
            if not sounds.player:
                print('Sound test unavailable or disabled.')
                return
            for cue in ('count', 'count', 'count', 'shutter'):
                sounds.play(cue)
                if sounds.process is not None:
                    if sounds.process.wait(timeout=5) != 0:
                        print('Audio playback failed; check ALSA output.')
                        return
                if cue == 'count':
                    time.sleep(.86)
        finally:
            sounds.close()
        return
    PHOTO_DIR.mkdir(exist_ok=True)
    if args.print and not FUNPRINT.is_file():
        raise FileNotFoundError(FUNPRINT)
    if not (BASE/'ticket_frame.png').is_file():
        raise FileNotFoundError(BASE/'ticket_frame.png')
    spi = busio.SPI(board.SCK,MOSI=board.MOSI)
    dc = digitalio.DigitalInOut(board.D25)
    cs = digitalio.DigitalInOut(board.D22)
    reset = digitalio.DigitalInOut(board.D24)
    display = adafruit_pcd8544.PCD8544(spi,dc,cs,reset)
    display.bias = 4
    display.contrast = 60
    button = qwiic_button.QwiicButton(0x6F)
    camera = None
    pool = ThreadPoolExecutor(max_workers=1)
    future = None
    last_led = None
    def led(value):
        nonlocal last_led
        if value != last_led:
            if value:
                button.LED_on(value)
            else:
                button.LED_off()
            last_led = value
    def show(img):
        display.image(ImageOps.invert(img.rotate(LCD_ROTATION,expand=True).convert('L')).convert('1'))
        display.show()
    sounds = BoothSounds(args.audio_device, not args.silent)
    try:
        if not button.is_connected():
            raise RuntimeError('Qwiic button not found')
        button.begin()
        camera = cv2.VideoCapture(0,cv2.CAP_V4L2)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT,720)
        if not camera.isOpened():
            raise RuntimeError('Cannot open camera')
        state = 'IDLE'
        started = time.monotonic()
        previous = bool(button.is_button_pressed())
        index = 1
        session = None
        frozen = None
        last_count = None
        last_frame_time = started
        print('A Moment in Time — '+('PRINT ENABLED' if args.print else 'PREVIEW ONLY'))
        while True:
            # Read continuously to keep live preview fresh, but processing/error
            # screens do not depend on successful camera reads.
            ok, frame = camera.read()
            now = time.monotonic()
            elapsed = now-started
            pressed = bool(button.is_button_pressed())
            new_press = pressed and not previous
            previous = pressed
            if ok:
                last_frame_time = now
            def transition(target):
                nonlocal state,started
                state = target
                started = time.monotonic()
            music.update(
                enabled=(
                    sounds.player is not None
                    and state not in (
                        'FIRST_POSE',
                        'COUNTDOWN',
                        'NEXT_POSE',
                        'FLASH',
                        'ERROR'
                    )
                ),
                device=sounds.device
            )

            if state == 'IDLE':
                led(100)
                show(message_screen('IDLE',elapsed))
                if new_press:
                    session = PHOTO_DIR/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                    session.mkdir()
                    index = 1
                    last_count = None
                    led(0)
                    transition('READY')
            elif state == 'READY':
                led(0)
                show(message_screen('READY',elapsed))
                if elapsed >= READY_TIME:
                    face_readiness.reset()
                    print('Waiting for a face...', flush=True)
                    transition('FIRST_POSE')
            elif state in ('FIRST_POSE','NEXT_POSE','COUNTDOWN'):
                if not ok:
                    face_readiness.reset()
                    led(0)
                    if now-last_frame_time > 3:
                        print('Camera stopped delivering frames. Session aborted.')
                        transition('ERROR')
                    time.sleep(0.1)
                    continue
                photo = photo_from_frame(frame)
                preview = preview_from_photo(photo)
                if state != 'COUNTDOWN':
                    led(0)
                    show(pose_screen(preview,index,elapsed))
                    if state == 'FIRST_POSE':

                        if elapsed >= FACE_WAIT_TIMEOUT:
                            print('Face wait timed out.', flush=True)
                            face_readiness.reset()
                            transition('IDLE')

                        elif elapsed >= FACE_SETTLE_TIME:

                            if face_readiness.update(frame):
                                face_readiness.reset()
                                last_count = None
                                transition('COUNTDOWN')

                    elif elapsed >= POSE_BREAK:
                        last_count = None
                        transition('COUNTDOWN')
                else:
                    count = COUNTDOWN_TIME-int(elapsed)
                    if count > 0:
                        show(pose_screen(preview,index,elapsed,count))
                        led(255 if elapsed%1 < .30 else 0)
                        if count != last_count:
                            sounds.play('count')
                            print(f'Photo {index}/3: {count}')
                            last_count = count
                    else:
                        led(0)
                        path = session/f'photo_{index}.jpg'
                        sounds.play('shutter')
                        photo.save(path,quality=95)
                        frozen = preview.copy()
                        print(f'CLICK! {path}')
                        show(blank())
                        transition('FLASH')
            elif state == 'FLASH':
                led(0)
                show(flash_screen(elapsed))
                if elapsed >= FLASH_TIME:
                    if index < 3:
                        index += 1
                        transition('NEXT_POSE')
                    else:
                        future = pool.submit(finish_ticket,session,args.print)
                        transition('FORTUNE')
            elif state == 'FORTUNE':
                led(0)
                show(fortune_screen(frozen,elapsed))
                if future.done() and elapsed >= 1.0:
                    try:
                        future.result()
                    except Exception as exc:
                        print(f'Ticket failed: {type(exc).__name__}: {exc}')
                        print('Check the session PNG and printer. No automatic retry.')
                        transition('ERROR')
                    else:
                        transition('DONE_PRINT' if args.print else 'DONE_PREVIEW')
            elif state.startswith('DONE_'):
                led(0)
                show(message_screen(state,elapsed))
                if elapsed >= DONE_TIME:
                    transition('IDLE')
            elif state == 'ERROR':
                led(0)
                show(message_screen('ERROR',elapsed))
                # Operator presses after checking printer/camera; never retry old job.
                if new_press and elapsed >= 1:
                    transition('IDLE')
            time.sleep(1/FPS)
    except KeyboardInterrupt:
        print('\nStopping booth. Any active print operation may finish.')
    finally:
        sounds.close()
        if camera is not None:
            camera.release()
        try:
            button.LED_off()
            display.fill(0)
            display.show()
        finally:
            dc.deinit(); cs.deinit(); reset.deinit(); spi.deinit()
            pool.shutdown(wait=True,cancel_futures=True)

if __name__ == '__main__':
    main()
