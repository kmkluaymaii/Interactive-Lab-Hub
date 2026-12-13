
import time
import cv2
import board
import busio
import digitalio
import adafruit_pcd8544
import qwiic_button

from datetime import datetime
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance
from PIL import ImageDraw, ImageFont

# ==========================
# SETTINGS
# ==========================

LCD_WIDTH = 48
LCD_HEIGHT = 84

CAMERA_ID = 0
CAMERA_ROTATION = 90
LCD_ROTATION = 90

MIRROR = False
FPS = 10

BUTTON_ADDRESS = 0x6F

READY_TIME = 1.5
COUNTDOWN_TIME = 3
REVIEW_TIME = 3

PHOTO_DIR = Path("captured_photos")
PHOTO_DIR.mkdir(exist_ok=True)

# ==========================
# FONTS
# ==========================

FONT_PATH = (
    "/usr/share/fonts/truetype/dejavu/"
    "DejaVuSans-Bold.ttf"
)

small_font = ImageFont.truetype(FONT_PATH, 8)
medium_font = ImageFont.truetype(FONT_PATH, 11)
countdown_font = ImageFont.truetype(FONT_PATH, 14)

# ==========================
# LCD INITIALIZATION
# ==========================

spi = busio.SPI(board.SCK, MOSI=board.MOSI)

dc = digitalio.DigitalInOut(board.D25)
cs = digitalio.DigitalInOut(board.D22)
reset = digitalio.DigitalInOut(board.D24)

display = adafruit_pcd8544.PCD8544(
    spi, dc, cs, reset
)

display.bias = 4
display.contrast = 60

display.fill(0)
display.show()

print("LCD ready!")

# ==========================
# BUTTON INITIALIZATION
# ==========================

button = qwiic_button.QwiicButton(
    BUTTON_ADDRESS
)

if not button.is_connected():
    raise RuntimeError("Qwiic button not found!")

button.begin()
button.LED_on(100)

print("Button ready!")

# ==========================
# CAMERA INITIALIZATION
# ==========================

camera = cv2.VideoCapture(
    CAMERA_ID, cv2.CAP_V4L2
)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# ==========================
# LCD FUNCTIONS
# ==========================

def show_lcd(img):
    output = img.rotate(
        LCD_ROTATION, expand=True
    )

    output = ImageOps.invert(
        output.convert("L")
    ).convert("1")

    display.image(output)
    display.show()


def blank_screen():
    return Image.new(
        "1", (LCD_WIDTH, LCD_HEIGHT), 1
    )


def centered_text(draw, text, y, font):
    draw.text(
        (LCD_WIDTH // 2, y),
        text,
        font=font,
        fill=0,
        anchor="mm"
    )


def message_screen(line1, line2=""):
    img = blank_screen()
    draw = ImageDraw.Draw(img)

    centered_text(
        draw, line1, 33, medium_font
    )

    centered_text(
        draw, line2, 49, medium_font
    )

    show_lcd(img)

# ==========================
# CAMERA FUNCTIONS
# ==========================

def prepare_photo(frame):
    rgb = cv2.cvtColor(
        frame, cv2.COLOR_BGR2RGB
    )

    img = Image.fromarray(rgb)

    img = img.rotate(
        CAMERA_ROTATION, expand=True
    )

    if MIRROR:
        img = ImageOps.mirror(img)

    return img


def prepare_preview(photo):
    img = ImageOps.fit(
        photo,
        (LCD_WIDTH, LCD_HEIGHT),
        method=Image.Resampling.LANCZOS
    )

    img = ImageOps.grayscale(img)
    img = ImageOps.autocontrast(img)

    img = ImageEnhance.Brightness(
        img
    ).enhance(1.1)

    img = ImageEnhance.Contrast(
        img
    ).enhance(1.3)

    return img.convert(
        "1",
        dither=Image.Dither.FLOYDSTEINBERG
    )


def add_countdown(img, number):
    img = img.copy()
    draw = ImageDraw.Draw(img)

    # Small bottom-right countdown badge
    badge_w = 16
    badge_h = 16
    margin = 2

    x0 = LCD_WIDTH - badge_w - margin
    y0 = LCD_HEIGHT - badge_h - margin

    x1 = x0 + badge_w - 1
    y1 = y0 + badge_h - 1

    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=3,
        fill=1,
        outline=0,
        width=1
    )

    # Center number inside badge
    draw.text(
        (
            (x0 + x1) // 2,
            (y0 + y1) // 2
        ),
        str(number),
        font=countdown_font,
        fill=0,
        anchor="mm"
    )

    return img


def captured_screen(img):
    img = img.copy()
    draw = ImageDraw.Draw(img)

    draw.rectangle(
        (0, 0, LCD_WIDTH - 1, 10),
        fill=1
    )

    centered_text(
        draw, "CAPTURED", 5, small_font
    )

    return img

# ==========================
# INTERACTION STATES
# ==========================

state = "LIVE"
state_start = time.monotonic()

previous_pressed = bool(
    button.is_button_pressed()
)

captured_preview = None
last_led = 100
last_count = None


def set_led(brightness):
    global last_led

    if brightness == last_led:
        return

    if brightness == 0:
        button.LED_off()
    else:
        button.LED_on(brightness)

    last_led = brightness

# ==========================
# MAIN LOOP
# ==========================

try:
    if not camera.isOpened():
        raise RuntimeError("Cannot open camera!")

    print("Photobooth ready!")
    print("Press Qwiic button to take a photo.")
    print("Ctrl+C to stop.")

    while True:
        success, frame = camera.read()

        if not success:
            time.sleep(0.1)
            continue

        now = time.monotonic()
        elapsed = now - state_start

        pressed = bool(
            button.is_button_pressed()
        )

        new_press = (
            pressed and not previous_pressed
        )

        previous_pressed = pressed

        photo = prepare_photo(frame)
        preview = prepare_preview(photo)

        # --------------------------
        # LIVE PREVIEW
        # --------------------------

        if state == "LIVE":
            set_led(100)
            show_lcd(preview)

            if new_press:
                state = "READY"
                state_start = now

                print("Get ready!")

        # --------------------------
        # GET READY
        # --------------------------

        elif state == "READY":
            message_screen("GET", "READY!")

            blink = int(elapsed * 4) % 2
            set_led(255 if blink else 0)

            if elapsed >= READY_TIME:
                state = "COUNTDOWN"
                state_start = now
                last_count = None

        # --------------------------
        # COUNTDOWN
        # --------------------------

        elif state == "COUNTDOWN":
            number = (
                COUNTDOWN_TIME - int(elapsed)
            )

            if number > 0:

                # Live preview with small badge
                show_lcd(
                    add_countdown(preview, number)
                )

                if number != last_count:
                    print(number)
                    last_count = number

                # Blink faster before capture
                speed = 8 if number == 1 else 4
                blink = int(elapsed * speed) % 2

                set_led(255 if blink else 0)

            else:
                timestamp = datetime.now().strftime(
                    "%Y%m%d_%H%M%S_%f"
                )

                filename = (
                    PHOTO_DIR /
                    f"photo_{timestamp}.jpg"
                )

                # Save original color photo
                photo.save(filename, quality=95)

                captured_preview = preview.copy()

                print("CLICK!")
                print(f"Photo saved: {filename}")

                state = "FLASH"
                state_start = time.monotonic()

                set_led(255)
                show_lcd(blank_screen())

        # --------------------------
        # SHUTTER FLASH
        # --------------------------

        elif state == "FLASH":
            show_lcd(blank_screen())

            if elapsed >= 0.25:
                state = "REVIEW"
                state_start = now

        # --------------------------
        # REVIEW CAPTURED PHOTO
        # --------------------------

        elif state == "REVIEW":
            set_led(0)

            show_lcd(
                captured_screen(captured_preview)
            )

            if elapsed >= REVIEW_TIME:
                state = "LIVE"
                state_start = now

                print("Ready for another photo!")

        time.sleep(1 / FPS)

except KeyboardInterrupt:
    print("\nPhotobooth stopped.")

finally:
    camera.release()
    button.LED_off()

    display.fill(0)
    display.show()

    dc.deinit()
    cs.deinit()
    reset.deinit()
    spi.deinit()
