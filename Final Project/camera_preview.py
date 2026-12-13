
import time
import cv2
import board
import busio
import digitalio
import adafruit_pcd8544

from PIL import Image, ImageOps, ImageEnhance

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
# CAMERA INITIALIZATION
# ==========================

camera = cv2.VideoCapture(
    CAMERA_ID, cv2.CAP_V4L2
)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)

try:
    if not camera.isOpened():
        raise RuntimeError("Cannot open camera")

    print("Camera ready!")
    print("Portrait preview running. Ctrl+C to stop.")

    # ==========================
    # LIVE PREVIEW
    # ==========================

    while True:
        success, frame = camera.read()

        if not success:
            time.sleep(0.1)
            continue

        # Convert to grayscale
        gray = cv2.cvtColor(
            frame, cv2.COLOR_BGR2GRAY
        )

        img = Image.fromarray(gray)

        # Correct camera orientation
        img = img.rotate(
            CAMERA_ROTATION, expand=True
        )

        # Mirror the preview
        if MIRROR:
            img = ImageOps.mirror(img)

        # Fill the entire portrait LCD
        img = ImageOps.fit(
            img,
            (LCD_WIDTH, LCD_HEIGHT),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5)
        )

        # Improve visibility
        img = ImageOps.autocontrast(img)
        img = ImageEnhance.Brightness(img).enhance(1.1)
        img = ImageEnhance.Contrast(img).enhance(1.3)

        # Convert to monochrome
        img = img.convert(
            "1",
            dither=Image.Dither.FLOYDSTEINBERG
        )

        # Rotate for the physical LCD
        output = img.rotate(
            LCD_ROTATION, expand=True
        )

        # Invert for LCD pixel representation
        output = ImageOps.invert(
            output.convert("L")
        ).convert("1")

        # Update LCD
        display.image(output)
        display.show()

        time.sleep(1 / FPS)

except KeyboardInterrupt:
    print("\nPreview stopped.")

finally:
    camera.release()

    display.fill(0)
    display.show()

    dc.deinit()
    cs.deinit()
    reset.deinit()
    spi.deinit()
