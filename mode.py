import av
import cv2
import numpy as np
import streamlit as st
import threading
import time

from deepface import DeepFace
from streamlit_webrtc import webrtc_streamer, WebRtcMode


# ==========================================
# PAGE CONFIG
# ==========================================
st.set_page_config(page_title="AI Live Mood Detection", page_icon="😊", layout="wide")


# ==========================================
# MOOD SETTINGS
# ==========================================
MOODS = {
    "happy":    ("Happy / Khush",       (0, 200, 0)),
    "angry":    ("Angry / Ghussa",      (0, 0, 255)),
    "sad":      ("Sad / Udaas",         (255, 0, 0)),
    "neutral":  ("Neutral / Normal",    (200, 200, 200)),
    "surprise": ("Surprise / Hairan",   (0, 200, 255)),
    "fear":     ("Fear / Dara Hua",     (200, 0, 200)),
    "disgust":  ("Disgust / Napasand",  (100, 100, 0)),
}


# ==========================================
# WARM-UP (loads DeepFace weights once)
# ==========================================
@st.cache_resource(show_spinner="Loading AI model (first run may take a minute)...")
def warmup():
    try:
        dummy = np.zeros((224, 224, 3), dtype=np.uint8)
        DeepFace.analyze(
            dummy,
            actions=["emotion"],
            enforce_detection=False,
            detector_backend="opencv",
            silent=True,
        )
    except Exception as e:
        print("Warmup warning:", e)
    return True

warmup()


# ==========================================
# VIDEO PROCESSOR
# ==========================================
class MoodProcessor:
    def __init__(self):
        self.lock = threading.Lock()
        self.mood = "neutral"
        self.confidence = 0.0
        self.scores = {}
        self.last_run = 0.0
        self.interval = 1.0
        self.error = None

    def process(self, frame: av.VideoFrame) -> av.VideoFrame:
        try:
            img = frame.to_ndarray(format="bgr24")
        except Exception:
            return frame

        now = time.time()
        if now - self.last_run >= self.interval:
            self.last_run = now
            try:
                h, w = img.shape[:2]
                small = cv2.resize(img, (320, max(1, int(320 * h / w)))) if w else img
                result = DeepFace.analyze(
                    small,
                    actions=["emotion"],
                    enforce_detection=False,
                    detector_backend="opencv",
                    silent=True,
                )
                if isinstance(result, list):
                    result = result[0]
                dominant = result["dominant_emotion"]
                scores = {k: float(v) for k, v in result["emotion"].items()}
                with self.lock:
                    self.mood = dominant
                    self.scores = scores
                    self.confidence = scores.get(dominant, 0.0)
                    self.error = None
            except Exception as e:
                with self.lock:
                    self.error = str(e)

        with self.lock:
            mood = self.mood
            conf = self.confidence

        label, color = MOODS.get(mood, MOODS["neutral"])
        bgr = (color[2], color[1], color[0])
        cv2.putText(
            img, f"{label}  {conf:.0f}%", (10, 35),
            cv2.FONT_HERSHEY_SIMPLEX, 0.9, bgr, 2, cv2.LINE_AA,
        )
        return av.VideoFrame.from_ndarray(img, format="bgr24")


# ==========================================
# UI
# ==========================================
st.title("😊 AI Live Mood Detection")
st.caption("Real-time facial emotion detection using DeepFace + WebRTC")

col1, col2 = st.columns([2, 1])

with col1:
    ctx = webrtc_streamer(
        key="mood",
        mode=WebRtcMode.SENDRECV,
        video_processor_factory=MoodProcessor,
        media_stream_constraints={"video": True, "audio": False},
        async_processing=True,
        rtc_configuration={
            "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
        },
    )

with col2:
    st.subheader("Current Mood")

    if ctx is None:
        st.warning("WebRTC failed to load. Refresh the page.")
    elif not ctx.state.playing:
        st.info("Click **START** above and allow camera access.")
    else:
        mood_box  = st.empty()
        conf_box  = st.empty()
        chart_box = st.empty()
        err_box   = st.empty()
        mood_box.info("Waiting for first frame...")

        try:
            while ctx.state.playing:
                proc = ctx.video_processor
                if proc is None:
                    time.sleep(0.3)
                    continue

                with proc.lock:
                    mood   = proc.mood
                    conf   = proc.confidence
                    scores = dict(proc.scores)
                    err    = proc.error

                label, color = MOODS.get(mood, MOODS["neutral"])
                mood_box.markdown(
                    f"### <span style='color: rgb{color};'>{label}</span>",
                    unsafe_allow_html=True,
                )
                conf_box.markdown(f"Confidence: **{conf:.1f}%**")
                if scores:
                    chart_box.bar_chart(scores)
                if err:
                    err_box.warning(f"DeepFace: {err}")
                time.sleep(0.5)
        except Exception as e:
            st.error(f"Display error: {e}")


st.markdown("""
---
### 💡 Tips
- Allow camera access when the browser asks.
- Good lighting + face the camera → accurate results.
- First run downloads DeepFace weights (may take 30–60s once).
- If you see a black screen, refresh the page and click **START** again.
- **File name must be `app.py`** — Streamlit will not run a `.txt` file.
""")


# ==========================================
# CLEANUP OLD STATE ON RESTART
# ==========================================
if ctx is not None and not ctx.state.playing:
    st.session_state.pop("webrtc_ctx", None)