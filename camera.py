"""Eyes: one picture from your webcam when you ask ("what am I holding?").
The camera is opened only for that moment, then closed again."""
import threading

lock = threading.Lock()

def ready():
    try:
        import cv2  # noqa: F401  (opencv-python)
        return True
    except ImportError:
        return False

def snapshot(index=0):
    """A JPEG from the camera, or raises if there is no camera."""
    import cv2
    with lock:
        cam = cv2.VideoCapture(index, getattr(cv2, "CAP_DSHOW", 0))
        try:
            if not cam.isOpened():
                raise OSError("no camera found")
            frame = None
            for _ in range(8):  # the first frames are often dark while it adjusts
                ok, frame = cam.read()
            if frame is None or not ok:
                raise OSError("the camera gave no picture")
        finally:
            cam.release()
    height, width = frame.shape[:2]
    if width > 1280:
        frame = cv2.resize(frame, (1280, int(height * 1280 / width)))
    ok, data = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
    return data.tobytes()
