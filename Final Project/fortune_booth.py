
import time
import math
import cv2
import board
import busio
import digitalio
import adafruit_pcd8544
import qwiic_button

from datetime import datetime
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageOps, ImageEnhance
from PIL import ImageDraw, ImageFont

# =====================================
# SETTINGS
# =====================================

LCD_WIDTH = 84
LCD_HEIGHT = 48

CAMERA_ID = 0
CAMERA_ROTATION = 0
LCD_ROTATION = 0

MIRROR = False
FPS = 10

BUTTON_ADDRESS = 0x6F

TOTAL_PHOTOS = 3

READY_TIME = 2.5
FIRST_POSE_TIME = 5.0
COUNTDOWN_TIME = 3
FLASH_TIME = 0.35
POSE_BREAK = 2.0
FORTUNE_TIME = 6
DONE_TIME = 3

PHOTO_DIR = Path("fortune_sessions")
PHOTO_DIR.mkdir(exist_ok=True)

# =====================================
# FONTS
# =====================================

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

SANS_FONT = str(
    FONT_DIR / "DejaVuSans-Bold.ttf"
)

SERIF_FONT = str(
    FONT_DIR / "DejaVuSerif-Bold.ttf"
)

ITALIC_FONT = str(
    FONT_DIR / "DejaVuSerif-BoldItalic.ttf"
)

# Prevent crashes if italic font is missing
if not Path(ITALIC_FONT).exists():
    ITALIC_FONT = SERIF_FONT


@lru_cache(maxsize=64)
def get_font(font_path, size):
    return ImageFont.truetype(
        font_path, size
    )


small_font = get_font(SANS_FONT, 8)
counter_font = get_font(SANS_FONT, 7)
countdown_font = get_font(SERIF_FONT, 14)

# =====================================
# LCD INITIALIZATION
# =====================================

spi = busio.SPI(
    board.SCK,
    MOSI=board.MOSI
)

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

# =====================================
# BUTTON INITIALIZATION
# =====================================

button = qwiic_button.QwiicButton(
    BUTTON_ADDRESS
)

if not button.is_connected():
    raise RuntimeError("Qwiic button not found!")

button.begin()
button.LED_on(100)

last_led = 100

print("Button ready!")

# =====================================
# CAMERA INITIALIZATION
# =====================================

camera = cv2.VideoCapture(
    CAMERA_ID,
    cv2.CAP_V4L2
)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# =====================================
# LCD UTILITIES
# =====================================

def blank_screen():

    return Image.new(
        "1",
        (LCD_WIDTH, LCD_HEIGHT),
        1
    )


def show_lcd(img):

    output = img.rotate(
        LCD_ROTATION,
        expand=True
    )

    output = ImageOps.invert(
        output.convert("L")
    ).convert("1")

    display.image(output)
    display.show()


def fitted_text(
    draw,
    text,
    y,
    size=12,
    max_width=76,
    font_path=SERIF_FONT
):

    # Automatically fit text inside LCD
    for font_size in range(size, 4, -1):

        font = get_font(
            font_path,
            font_size
        )

        box = draw.textbbox(
            (0, 0),
            text,
            font=font
        )

        width = box[2] - box[0]

        if width <= max_width:
            break

    height = box[3] - box[1]

    x = (
        (LCD_WIDTH - width) // 2
        - box[0]
    )

    top = (
        y - height // 2
        - box[1]
    )

    draw.text(
        (x, top),
        text,
        font=font,
        fill=0
    )


def sparkle(draw, x, y, size=4):

    # Four-pointed decorative star
    points = [
        (x, y - size),
        (x + 1, y - 1),
        (x + size, y),
        (x + 1, y + 1),
        (x, y + size),
        (x - 1, y + 1),
        (x - size, y),
        (x - 1, y - 1)
    ]

    draw.polygon(
        points,
        fill=0
    )


def animated_stars(draw, elapsed):

    positions = [
        (6, 6),
        (77, 7),
        (6, 40),
        (77, 40)
    ]

    for i, (x, y) in enumerate(positions):

        size = 2 + int(
            (math.sin(elapsed * 5 + i) + 1)
            * 1.5
        )

        sparkle(
            draw,
            x,
            y,
            size
        )


def set_led(brightness):

    global last_led

    brightness = max(
        0,
        min(255, int(brightness))
    )

    if brightness == last_led:
        return

    if brightness == 0:
        button.LED_off()

    else:
        button.LED_on(brightness)

    last_led = brightness

# =====================================
# CAMERA PROCESSING
# =====================================

def prepare_photo(frame):

    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    img = Image.fromarray(rgb)

    if CAMERA_ROTATION:

        img = img.rotate(
            CAMERA_ROTATION,
            expand=True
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

# =====================================
# LANDING SCREEN
# =====================================

def landing_screen(elapsed):

    img = blank_screen()
    draw = ImageDraw.Draw(img)

    # Animated decorative stars
    animated_stars(draw, elapsed)

    # Twinkling center sparkle
    star_size = 2 + int(
        math.sin(elapsed * 3) + 1
    )

    sparkle(
        draw,
        42,
        5,
        star_size
    )

    # Main title
    fitted_text(
        draw,
        "A Moment",
        17,
        size=13,
        max_width=70,
        font_path=ITALIC_FONT
    )

    fitted_text(
        draw,
        "in Time",
        30,
        size=15,
        max_width=70,
        font_path=ITALIC_FONT
    )

    # Static invitation.
    # No animated dots or resizing.
    fitted_text(
        draw,
        "PRESS TO BEGIN",
        43,
        size=7,
        max_width=66,
        font_path=SANS_FONT
    )

    return img

# =====================================
# MAKE A WISH SCREEN
# =====================================

def ready_screen(elapsed):

    img = blank_screen()
    draw = ImageDraw.Draw(img)

    animated_stars(
        draw,
        elapsed
    )

    fitted_text(
        draw,
        "MAKE A",
        15,
        size=14
    )

    fitted_text(
        draw,
        "LITTLE WISH",
        29,
        size=12
    )

    fitted_text(
        draw,
        "2026 - 2027",
        42,
        size=8,
        max_width=60,
        font_path=SANS_FONT
    )

    return img

# =====================================
# DECORATIVE PHOTO COUNTER
# =====================================

def add_photo_counter(
    img,
    photo_index,
    elapsed
):

    img = img.copy()
    draw = ImageDraw.Draw(img)

    label = (
        f"PHOTO {photo_index}/{TOTAL_PHOTOS}"
    )

    box = draw.textbbox(
        (0, 0),
        label,
        font=counter_font
    )

    text_width = box[2] - box[0]
    text_height = box[3] - box[1]

    badge_width = text_width + 13
    badge_height = 11

    # Bottom-left corner
    x0 = 1
    y0 = LCD_HEIGHT - badge_height - 1

    x1 = x0 + badge_width - 1
    y1 = y0 + badge_height - 1

    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=2,
        fill=1
    )

    # Twinkling sparkle
    star_size = (
        3 if int(elapsed * 3) % 2
        else 2
    )

    center_y = (y0 + y1) // 2

    sparkle(
        draw,
        x0 + 5,
        center_y,
        star_size
    )

    text_y = (
        center_y
        - text_height // 2
        - box[1]
    )

    draw.text(
        (x0 + 10 - box[0], text_y),
        label,
        font=counter_font,
        fill=0
    )

    return img

# =====================================
# COUNTDOWN SCREEN
# =====================================

def countdown_screen(
    preview,
    number,
    photo_index,
    elapsed
):

    img = add_photo_counter(
        preview,
        photo_index,
        elapsed
    )

    draw = ImageDraw.Draw(img)

    # Small countdown in bottom-right
    x0, y0 = 68, 32
    x1, y1 = 82, 46

    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=2,
        fill=1,
        outline=0
    )

    text = str(number)

    box = draw.textbbox(
        (0, 0),
        text,
        font=countdown_font
    )

    w = box[2] - box[0]
    h = box[3] - box[1]

    draw.text(
        (
            75 - w // 2 - box[0],
            39 - h // 2 - box[1]
        ),
        text,
        font=countdown_font,
        fill=0
    )

    return img

# =====================================
# MAGICAL SHUTTER
# =====================================

def flash_screen(elapsed):

    img = blank_screen()
    draw = ImageDraw.Draw(img)

    progress = min(
        elapsed / FLASH_TIME,
        1
    )

    size = 5 + int(
        12 * math.sin(
            progress * math.pi
        )
    )

    sparkle(draw, 42, 24, size)
    sparkle(draw, 19, 12, 4)
    sparkle(draw, 65, 35, 5)

    return img

# =====================================
# FORTUNE PREPARATION SCREEN
# =====================================

def fortune_screen(preview, elapsed):

    img = preview.copy()
    draw = ImageDraw.Draw(img)

    # Frozen photograph with message
    # only after all three photos.

    draw.rectangle(
        (0, 31, 83, 47),
        fill=1
    )

    fitted_text(
        draw,
        "THE STARS ARE",
        35,
        size=8,
        font_path=SANS_FONT
    )

    # Fixed font size and text position.
    # Only the dots animate.

    full_message = "WRITING BACK..."

    message_size = 8

    while message_size >= 5:

        message_font = get_font(
            SANS_FONT,
            message_size
        )

        box = draw.textbbox(
            (0, 0),
            full_message,
            font=message_font
        )

        width = box[2] - box[0]

        if width <= 76:
            break

        message_size -= 1

    height = box[3] - box[1]

    text_x = (
        (LCD_WIDTH - width) // 2
        - box[0]
    )

    text_y = (
        43 - height // 2
        - box[1]
    )

    dots = "." * (
        int(elapsed * 3) % 4
    )

    draw.text(
        (text_x, text_y),
        "WRITING BACK" + dots,
        font=message_font,
        fill=0
    )

    # Animated corner sparkles

    draw.rectangle(
        (0, 0, 10, 10),
        fill=1
    )

    draw.rectangle(
        (73, 0, 83, 10),
        fill=1
    )

    sparkle(
        draw,
        5,
        5,
        2 + int(elapsed * 3) % 3
    )

    sparkle(
        draw,
        78,
        5,
        2 + int(elapsed * 3 + 1) % 3
    )

    return img

# =====================================
# FAREWELL SCREEN
# =====================================

def done_screen(elapsed):

    img = blank_screen()
    draw = ImageDraw.Draw(img)

    animated_stars(
        draw,
        elapsed
    )

    fitted_text(
        draw,
        "GOOD THINGS",
        16,
        size=12,
        max_width=76
    )

    fitted_text(
        draw,
        "AHEAD!",
        30,
        size=16
    )

    fitted_text(
        draw,
        "HELLO 2027",
        42,
        size=8,
        max_width=60,
        font_path=SANS_FONT
    )

    return img

# =====================================
# SESSION VARIABLES
# =====================================

state = "IDLE"
state_start = time.monotonic()

previous_pressed = bool(
    button.is_button_pressed()
)

photo_index = 1
session_dir = None

captured_photos = []
captured_preview = None

last_count = None

# =====================================
# MAIN LOOP
# =====================================

try:

    if not camera.isOpened():
        raise RuntimeError(
            "Cannot open camera!"
        )

    print("================================")
    print("       A MOMENT IN TIME")
    print("        Next Stop, Home.")
    print("================================")
    print("The wishing station is ready!")
    print("Press the button to begin.")
    print("Printing is disabled.")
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
            pressed
            and not previous_pressed
        )

        previous_pressed = pressed

        photo = prepare_photo(frame)
        preview = prepare_preview(photo)

        # =================================
        # IDLE / LANDING SCREEN
        # =================================

        if state == "IDLE":

            # Steady red LED
            set_led(100)

            show_lcd(
                landing_screen(elapsed)
            )

            if new_press:

                session_id = (
                    datetime.now().strftime(
                        "%Y%m%d_%H%M%S_%f"
                    )
                )

                session_dir = (
                    PHOTO_DIR / session_id
                )

                session_dir.mkdir(
                    exist_ok=True
                )

                captured_photos = []
                captured_preview = None

                photo_index = 1
                last_count = None

                state = "READY"
                state_start = now

                set_led(0)

                print(
                    "\nMake a little wish..."
                )

        # =================================
        # MAKE A WISH
        # =================================

        elif state == "READY":

            # No flashing
            set_led(0)

            show_lcd(
                ready_screen(elapsed)
            )

            if elapsed >= READY_TIME:

                state = "FIRST_POSE"
                state_start = now

                print(
                    "Find your position!"
                )

        # =================================
        # FIRST PHOTO POSITIONING
        # =================================

        elif state == "FIRST_POSE":

            set_led(0)

            # Five seconds to position.
            # Photo counter at bottom-left.

            show_lcd(
                add_photo_counter(
                    preview,
                    photo_index,
                    elapsed
                )
            )

            if elapsed >= FIRST_POSE_TIME:

                state = "COUNTDOWN"
                state_start = now
                last_count = None

        # =================================
        # COUNTDOWN
        # =================================

        elif state == "COUNTDOWN":

            number = (
                COUNTDOWN_TIME
                - int(elapsed)
            )

            if number > 0:

                show_lcd(
                    countdown_screen(
                        preview,
                        number,
                        photo_index,
                        elapsed
                    )
                )

                # Red LED flashes ONLY
                # during the countdown.

                second_progress = (
                    elapsed % 1.0
                )

                set_led(
                    255
                    if second_progress < 0.30
                    else 0
                )

                if number != last_count:

                    print(
                        f"Photo {photo_index}/"
                        f"{TOTAL_PHOTOS}: "
                        f"{number}"
                    )

                    last_count = number

            else:

                set_led(0)

                filename = (
                    session_dir
                    / f"photo_{photo_index}.jpg"
                )

                # Save original clean photo.
                # No LCD overlays.

                photo.save(
                    filename,
                    quality=95
                )

                captured_photos.append(
                    filename
                )

                captured_preview = (
                    preview.copy()
                )

                print(
                    f"CLICK! Saved {filename}"
                )

                show_lcd(blank_screen())

                state = "FLASH"

                state_start = (
                    time.monotonic()
                )

        # =================================
        # MAGICAL SHUTTER
        # =================================

        elif state == "FLASH":

            set_led(0)

            show_lcd(
                flash_screen(elapsed)
            )

            if elapsed >= FLASH_TIME:

                if photo_index < TOTAL_PHOTOS:

                    photo_index += 1

                    state = "NEXT_POSE"
                    state_start = now

                    print(
                        "Change your pose!"
                    )

                else:

                    state = "FORTUNE"
                    state_start = now

                    print(
                        "The stars are "
                        "writing back..."
                    )

        # =================================
        # BETWEEN PHOTOGRAPHS
        # =================================

        elif state == "NEXT_POSE":

            set_led(0)

            # Live preview with only
            # the upcoming photo counter.

            show_lcd(
                add_photo_counter(
                    preview,
                    photo_index,
                    elapsed
                )
            )

            if elapsed >= POSE_BREAK:

                state = "COUNTDOWN"
                state_start = now
                last_count = None

        # =================================
        # FORTUNE PREPARATION
        # =================================

        elif state == "FORTUNE":

            set_led(0)

            # Freeze the final photograph.
            # Animate only stars and dots.

            show_lcd(
                fortune_screen(
                    captured_preview,
                    elapsed
                )
            )

            # SIMULATION ONLY
            # AI and printing will be
            # integrated here later.

            if elapsed >= FORTUNE_TIME:

                state = "DONE"
                state_start = now

                print(
                    "Three-photo session complete!"
                )

                for path in captured_photos:
                    print(path)

                print("No paper used.")

        # =================================
        # FAREWELL
        # =================================

        elif state == "DONE":

            set_led(0)

            show_lcd(
                done_screen(elapsed)
            )

            if elapsed >= DONE_TIME:

                state = "IDLE"
                state_start = now

                print(
                    "\nReady for the "
                    "next dreamer!"
                )

        time.sleep(1 / FPS)

except KeyboardInterrupt:

    print(
        "\nWishing station closed."
    )

finally:

    camera.release()
    button.LED_off()

    display.fill(0)
    display.show()

    dc.deinit()
    cs.deinit()
    reset.deinit()
    spi.deinit()
